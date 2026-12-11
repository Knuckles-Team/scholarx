#!/usr/bin/python
"""ScholarX Unified API Client.

The single entry point for all paper operations. Users interact with
ScholarXClient — never with providers directly. The client handles
fan-out to configured providers, cross-source deduplication, and
result aggregation.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import UTC, datetime

from scion_sdk.exceptions import RefusalError

from .deduplication import (
    _first_author_last_name,
    _get_doi,
    _title_similarity,
    deduplicate_papers,
)
from .models import (
    DEFAULT_SOURCE_CONFIGS,
    CitationVerification,
    Paper,
    PaperSource,
    SearchQuery,
    SearchResult,
    SourceConfig,
    SourceStatus,
    VerificationStatus,
    normalize_title,
)
from .paper_storage import PaperStorage, normalize_arxiv_id
from .providers.base import PaperProvider

logger = logging.getLogger(__name__)

# Default bounded concurrency for parallel arXiv PDF downloads. Sized to
# overlap I/O without overwhelming the arXiv mirrors; politeness for the
# background queue is enforced separately in queue.py.
ARXIV_DOWNLOAD_CONCURRENCY = 5
_MAX_DOWNLOAD_CONCURRENCY = 16
_MAX_PAPER_DOWNLOAD_BATCH = 100
_MAX_DIRECT_DOWNLOAD_BATCH = 20
_MAX_DOWNLOAD_BATCH_SECONDS = 300.0

# Citation verification (CONN-SCHOLARX-LITERATURE-VERIFICATION-R001/.2): the
# consuming library verifies lists of about 40 citations per video, so the cap
# sits at 50; items verify under a semaphore of 5 concurrent items, mirroring
# ScholarXClient.download_papers.
_MAX_VERIFICATION_BATCH = 50
_VERIFICATION_CONCURRENCY = 5

#: The title-match bar the confirmation reuses from deduplicate_papers.
_VERIFICATION_TITLE_BAR = 0.90


class VerificationRefusal(ValueError):
    """A typed verification refusal; ``code`` is the closed code a caller branches on."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _split_doi(value: str) -> str | None:
    """Return the bare DOI of a DOI-shaped input, else ``None``."""
    text = value.strip()
    low = text.lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if low.startswith(prefix):
            text = text[len(prefix) :].strip()
            return text or None
    return text if text.startswith("10.") else None


def _citation_confirms(citation: str, paper: Paper) -> bool:
    """A candidate confirms when its normalized title reaches the 0.90
    Levenshtein bar of ``deduplicate_papers`` against a citation chunk and
    its first author agrees with the citation."""
    if not paper.normalized_title:
        return False
    best = 0.0
    for chunk in re.split(r"[.;]", citation):
        segment = normalize_title(chunk)
        if segment:
            best = max(best, _title_similarity(paper.normalized_title, segment))
    if best < _VERIFICATION_TITLE_BAR:
        return False
    first_author = _first_author_last_name(paper)
    if not first_author:
        return False
    return first_author in normalize_title(citation).split()


def _download_concurrency(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Download concurrency must be an integer")
    if value < 0 or value > _MAX_DOWNLOAD_CONCURRENCY:
        raise ValueError("Download concurrency exceeds its limit")
    return value or ARXIV_DOWNLOAD_CONCURRENCY


async def _wait_for_download_tasks(tasks: list[asyncio.Task]) -> None:
    """Apply one wall budget and never orphan work when the caller is cancelled."""
    try:
        _, pending = await asyncio.wait(tasks, timeout=_MAX_DOWNLOAD_BATCH_SECONDS)
    except BaseException:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    for task in pending:
        task.cancel()
    if pending:
        await asyncio.gather(*pending, return_exceptions=True)


def _is_usable_raw_id(raw_id: str) -> bool:
    return bool(raw_id and raw_id.strip())


def _filter_download_ids(raw_ids: list[str]) -> list[str]:
    return [r.strip() for r in raw_ids if _is_usable_raw_id(r)]


def _present(items: list) -> list:
    """Drop the None entries from a list, preserving order."""
    return [item for item in items if item is not None]


def _schedule_download_tasks(normalized: list[str | None], one_fn) -> list[asyncio.Task | None]:
    """One asyncio.Task per non-None normalized id (None stays a placeholder,
    keeping positional alignment with `normalized`)."""
    return [asyncio.create_task(one_fn(pid)) if pid is not None else None for pid in normalized]


def _normalize_download_ids(ids: list[str]) -> list[str | None]:
    """Normalize each raw id, keeping position; an unparsable id becomes None."""
    normalized: list[str | None] = []
    for raw_id in ids:
        try:
            normalized.append(normalize_arxiv_id(raw_id))
        except ValueError:
            normalized.append(None)
    return normalized


def _build_download_result(pid: str | None, task: asyncio.Task | None) -> dict:
    """Turn one normalized id + its (possibly None/cancelled/failed) task into
    a `download_urls()` result dict."""
    if pid is None or task is None:
        return {
            "paper_id": "invalid",
            "status": "rejected",
            "error": "Invalid arXiv identifier",
        }
    if task.cancelled():
        return {
            "paper_id": pid,
            "status": "failed",
            "error": "Download batch time limit exceeded",
        }
    try:
        return task.result()
    except Exception:
        return {
            "paper_id": pid,
            "status": "failed",
            "error": "Download failed",
        }


def _create_provider(source: PaperSource, config: SourceConfig) -> PaperProvider:
    """Factory to create a provider instance for a given source."""
    from .providers.arxiv import ArxivProvider
    from .providers.biorxiv import BiorxivProvider, MedrxivProvider
    from .providers.osf import OSFProvider, PsyarxivProvider
    from .providers.pmc import PMCProvider
    from .providers.semantic_scholar import SemanticScholarProvider

    _PROVIDER_MAP: dict[PaperSource, type[PaperProvider]] = {
        PaperSource.ARXIV: ArxivProvider,
        PaperSource.PMC: PMCProvider,
        PaperSource.BIORXIV: BiorxivProvider,
        PaperSource.MEDRXIV: MedrxivProvider,
        PaperSource.PSYARXIV: PsyarxivProvider,
        PaperSource.OSF: OSFProvider,
        PaperSource.SEMANTIC_SCHOLAR: SemanticScholarProvider,
    }

    provider_cls = _PROVIDER_MAP.get(source)
    if not provider_cls:
        raise ValueError(f"Unknown paper source: {source}")
    return provider_cls(config)


class ScholarXClient:
    """Universal research paper client.

    Fan-out queries to all configured sources, deduplicate results,
    and present a unified view. Users never need to know about
    individual provider implementations.

    Usage::

        client = ScholarXClient()
        result = await client.search(SearchQuery(query="multi-agent systems"))
        for paper in result.papers:
            print(f"{paper.title} ({paper.source})")
    """

    def __init__(
        self,
        sources: list[PaperSource] | None = None,
        configs: dict[PaperSource, SourceConfig] | None = None,
        storage_dir: str | None = None,
    ):
        """Initialize the client.

        Args:
            sources: List of sources to enable (default: all).
            configs: Optional per-source configuration overrides.
            storage_dir: Optional custom paper storage directory.
        """
        self._configs = configs or dict(DEFAULT_SOURCE_CONFIGS)
        enabled_sources = sources or list(PaperSource)

        self._providers: dict[PaperSource, PaperProvider] = {}
        for source in enabled_sources:
            config = self._configs.get(source, DEFAULT_SOURCE_CONFIGS.get(source))
            if config and config.enabled:
                try:
                    self._providers[source] = _create_provider(source, config)
                except Exception as e:
                    logger.warning("Operation failed: error_type=%s", type(e).__name__)

        self.storage = PaperStorage(storage_dir)
        logger.info(
            f"ScholarX initialized with {len(self._providers)} sources: {', '.join(s.value for s in self._providers)}"
        )

    @property
    def enabled_sources(self) -> list[PaperSource]:
        """List of currently enabled sources."""
        return list(self._providers.keys())

    async def search(self, query: SearchQuery) -> SearchResult:
        """Search across all configured sources with deduplication.

        Args:
            query: Unified search query.

        Returns:
            Aggregated, deduplicated SearchResult.
        """
        # Filter to requested sources
        target_sources = [s for s in query.sources if s in self._providers]
        if not target_sources:
            target_sources = list(self._providers.keys())

        # Fan out to all providers concurrently
        all_papers: list[Paper] = []
        sources_failed: list[str] = []

        async def _query_source(source: PaperSource) -> list[Paper]:
            try:
                return await self._providers[source].search(query)
            except Exception as e:
                logger.error("Provider search failed: error_type=%s", type(e).__name__)
                sources_failed.append(f"{source.value}: {type(e).__name__}")
                return []

        results = await asyncio.gather(
            *[_query_source(s) for s in target_sources],
            return_exceptions=True,
        )

        for i, result in enumerate(results):
            if isinstance(result, list):
                all_papers.extend(result)
            elif isinstance(result, Exception):
                sources_failed.append(f"{target_sources[i].value}: {result}")

        # Deduplicate
        deduped, dup_count = deduplicate_papers(all_papers)

        # Sort
        if query.sort_by == "date":
            deduped.sort(key=lambda p: p.published_date or "", reverse=True)

        return SearchResult(
            papers=deduped[: query.max_results],
            total_count=len(deduped),
            sources_queried=[s for s in target_sources],
            sources_failed=sources_failed,
            deduplicated_count=dup_count,
            query=query.query,
        )

    async def get_paper(self, source: PaperSource, paper_id: str) -> Paper | None:
        """Retrieve a single paper from a specific source.

        Args:
            source: The paper source to query.
            paper_id: Source-specific paper identifier.

        Returns:
            Paper or None if not found.
        """
        provider = self._providers.get(source)
        if not provider:
            logger.error(f"Source not configured: {source}")
            return None
        return await provider.get_paper(paper_id)

    async def get_citing_papers(self, source: PaperSource, paper_id: str, limit: int = 20) -> list[Paper]:
        """Papers that cite ``paper_id`` according to ``source``.

        Raises:
            RefusalError: INVALID_SOURCE — the source is not configured or has no citation graph.
        """
        provider = self._providers.get(source)
        if not provider:
            raise RefusalError("INVALID_SOURCE", f"Source not configured: {source.value}")
        try:
            return await provider.get_citations(paper_id, limit)
        except NotImplementedError as exc:
            raise RefusalError("INVALID_SOURCE", str(exc)) from exc

    async def get_recent_papers(
        self,
        categories: list[str] | None = None,
        days: int = 1,
        sources: list[PaperSource] | None = None,
    ) -> SearchResult:
        """Retrieve recently published papers.

        Args:
            categories: Optional category filters.
            days: Number of days to look back.
            sources: Optional source filter (default: all).

        Returns:
            Aggregated, deduplicated SearchResult.
        """
        target_sources = [s for s in (sources or list(self._providers.keys())) if s in self._providers]

        all_papers: list[Paper] = []
        sources_failed: list[str] = []

        async def _fetch(source: PaperSource) -> list[Paper]:
            try:
                return await self._providers[source].get_recent(categories, days)
            except Exception as e:
                logger.error("Operation failed: error_type=%s", type(e).__name__)
                sources_failed.append(f"{source.value}: {type(e).__name__}")
                return []

        results = await asyncio.gather(
            *[_fetch(s) for s in target_sources],
            return_exceptions=True,
        )

        for i, result in enumerate(results):
            if isinstance(result, list):
                all_papers.extend(result)
            elif isinstance(result, Exception):
                sources_failed.append(f"{target_sources[i].value}: {result}")

        deduped, dup_count = deduplicate_papers(all_papers)
        deduped.sort(key=lambda p: p.published_date or "", reverse=True)

        return SearchResult(
            papers=deduped,
            total_count=len(deduped),
            sources_queried=target_sources,
            sources_failed=sources_failed,
            deduplicated_count=dup_count,
            query="recent papers",
        )

    async def download_paper(self, paper: Paper) -> str | None:
        """Download a paper's full PDF synchronously.

        Args:
            paper: Paper to download.

        Returns:
            Local file path string, or None on failure.
        """
        path = await self.storage.download_paper(paper)
        if path:
            # Best-effort native blob ingestion: store the raw PDF as a :AssetOccurrence in
            # the knowledge graph. No-ops instantly when no engine is reachable.
            try:
                from .kg_media import ingest_pdf

                await ingest_pdf(str(path), paper=paper)
            except Exception as e:  # noqa: BLE001 — KG ingestion is never fatal to a download
                logger.debug("Operation failed: error_type=%s", type(e).__name__)
        return str(path) if path else None

    async def download_papers(
        self,
        papers: list[Paper],
        *,
        concurrency: int = 0,
    ) -> list[dict]:
        """Download many papers in parallel with bounded concurrency.

        Mirrors the ``asyncio.gather`` fan-out used by ``search``/``get_recent``.
        Each ``PaperStorage.download_paper`` call opens its own httpx client and
        writes to a distinct destination path, so concurrent calls are safe.

        Args:
            papers: Papers to download.
            concurrency: Max simultaneous downloads. ``0`` auto-sizes to
                :data:`ARXIV_DOWNLOAD_CONCURRENCY`.

        Returns:
            One result dict per paper, preserving input order, with keys
            ``paper_id``, ``status`` ('downloaded' | 'cached' | 'failed') and
            either ``local_path`` or ``error``.
        """
        if len(papers) > _MAX_PAPER_DOWNLOAD_BATCH:
            raise ValueError("Paper download batch exceeds its limit")
        if not papers:
            return []
        limit = _download_concurrency(concurrency)
        semaphore = asyncio.Semaphore(limit)

        async def _one(paper: Paper) -> dict:
            async with semaphore:
                # Detect a pre-existing local copy so we can report 'cached'
                # rather than 'downloaded' without re-fetching.
                cached = self.storage.get_local_path(paper.id)
                if cached and cached.exists():
                    return {
                        "paper_id": paper.id,
                        "status": "cached",
                        "local_path": str(cached),
                    }
                path = await self.storage.download_paper(paper)
                if path:
                    return {
                        "paper_id": paper.id,
                        "status": "downloaded",
                        "local_path": str(path),
                    }
                return {
                    "paper_id": paper.id,
                    "status": "failed",
                    "error": "Download failed or returned None",
                }

        tasks = [asyncio.create_task(_one(p)) for p in papers]
        await _wait_for_download_tasks(tasks)

        results: list[dict] = []
        for paper, task in zip(papers, tasks, strict=True):
            if task.cancelled():
                results.append(
                    {
                        "paper_id": paper.id,
                        "status": "failed",
                        "error": "Download batch time limit exceeded",
                    }
                )
                continue
            try:
                results.append(task.result())
            except Exception:
                results.append(
                    {
                        "paper_id": paper.id,
                        "status": "failed",
                        "error": "Download failed",
                    }
                )
        return results

    async def download_urls(
        self,
        raw_ids: list[str],
        *,
        concurrency: int = 0,
    ) -> list[dict]:
        """Download arXiv PDFs directly by id/URL with bounded concurrency.

        Bypasses the arXiv metadata API while retaining the same validated,
        streamed, atomic storage path as metadata-backed paper downloads.

        Args:
            raw_ids: arXiv ids (``2603.09022``), versioned ids or full
                abs/pdf URLs.
            concurrency: Max simultaneous downloads. ``0`` auto-sizes to
                :data:`ARXIV_DOWNLOAD_CONCURRENCY`.

        Returns:
            One result dict per id, preserving input order, with keys
            ``paper_id``, ``status`` ('downloaded' | 'cached' | 'failed') and
            either ``local_path`` (+ ``size_bytes``) or ``error``.
        """
        ids = _filter_download_ids(raw_ids)
        if len(ids) > _MAX_DIRECT_DOWNLOAD_BATCH:
            raise ValueError("Direct download batch exceeds its limit")
        if not ids:
            return []
        limit = _download_concurrency(concurrency)
        semaphore = asyncio.Semaphore(limit)

        normalized = _normalize_download_ids(ids)

        async def _one(pid: str) -> dict:
            async with semaphore:
                path, size_bytes, created = await self.storage.download_arxiv_id(pid)
            return {
                "paper_id": pid,
                "status": "downloaded" if created else "cached",
                "local_path": str(path),
                "size_bytes": size_bytes,
            }

        tasks = _schedule_download_tasks(normalized, _one)
        valid_tasks = _present(tasks)
        if valid_tasks:
            await _wait_for_download_tasks(valid_tasks)

        return [_build_download_result(pid, task) for pid, task in zip(normalized, tasks, strict=True)]

    def queue_download(self, paper: Paper) -> str:
        """Queue a paper for background downloading.

        Args:
            paper: Paper to download.

        Returns:
            job_id string.
        """
        import datetime
        import uuid

        from .queue import BACKGROUND_DOWNLOADS, JOB_QUEUE

        job_id = f"job-{uuid.uuid4().hex[:8]}"
        BACKGROUND_DOWNLOADS[job_id] = {
            "status": "pending",
            "paper_id": paper.id,
            "title": paper.title,
            "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
        }

        JOB_QUEUE.put(
            {
                "job_id": job_id,
                "paper": paper,
                "client": self,
            }
        )

        return job_id

    def get_download_status(self, job_id: str) -> dict | None:
        """Get the status of a queued download job."""
        from .queue import BACKGROUND_DOWNLOADS

        return BACKGROUND_DOWNLOADS.get(job_id)

    def get_queue_status(self) -> dict:
        """Get the status of all queued downloads."""
        from .queue import BACKGROUND_DOWNLOADS

        return dict(BACKGROUND_DOWNLOADS)

    async def get_source_status(self) -> list[SourceStatus]:
        """Get the status of all configured sources."""
        return [SourceStatus(source=source, available=True) for source in self._providers]

    async def list_categories(self, source: PaperSource | None = None) -> dict[str, list[dict]]:
        """List available categories for each source."""
        result: dict[str, list[dict]] = {}
        targets = [source] if source and source in self._providers else list(self._providers.keys())
        for s in targets:
            try:
                cats = await self._providers[s].get_categories()
                result[s.value] = cats
            except Exception as e:
                logger.warning(
                    "Failed to get provider categories: error_type=%s",
                    type(e).__name__,
                )
                result[s.value] = []
        return result

    # ── Citation Verification (CONN-SCHOLARX-LITERATURE-VERIFICATION-R001/.2/.3)

    async def verify_citation(self, citation: str) -> CitationVerification:
        """Resolve one citation string or DOI against the configured providers.

        The connector never guesses: a citation no provider confirms returns
        ``not_found`` naming the providers searched. A DOI input resolves
        through the providers that accept a DOI lookup; a citation-string
        input fans out through :meth:`search` across the configured sources.
        A provider error never raises; the record names the failed provider
        under ``providers_failed``.

        Raises:
            VerificationRefusal: ``CITATION_REQUIRED`` for a blank input.
        """
        text = (citation or "").strip()
        if not text:
            raise VerificationRefusal("CITATION_REQUIRED")
        doi = _split_doi(text)
        if doi is not None:
            return await self._verify_doi(text, doi)
        return await self._verify_by_search(text)

    async def _verify_doi(self, original: str, doi: str) -> CitationVerification:
        searched: list[str] = []
        failed: list[str] = []
        confirmed: Paper | None = None
        for source in (PaperSource.SEMANTIC_SCHOLAR, PaperSource.BIORXIV):
            provider = self._providers.get(source)
            if provider is None:
                continue
            searched.append(source.value)
            try:
                paper = await provider.get_paper(doi)
            except Exception as e:
                logger.error("DOI verification failed: error_type=%s", type(e).__name__)
                failed.append(source.value)
                continue
            if paper is not None and confirmed is None:
                confirmed = paper
        return self._verification_record(original, confirmed, searched, failed)

    async def _verify_by_search(self, citation: str) -> CitationVerification:
        searched: list[str] = []
        failed: list[str] = []
        confirmed: Paper | None = None
        try:
            result = await self.search(SearchQuery(query=citation, max_results=50))
            searched = [s.value for s in result.sources_queried]
            for entry in result.sources_failed:
                name = entry.split(":", 1)[0].strip()
                if name and name not in failed:
                    failed.append(name)
            for paper in result.papers:
                if confirmed is None and _citation_confirms(citation, paper):
                    confirmed = paper
        except Exception as e:
            # A provider error never raises; the record names the failure.
            logger.error("Citation search failed: error_type=%s", type(e).__name__)
            if not searched:
                searched = [source.value for source in self._providers]
            failed.append(type(e).__name__)
        return self._verification_record(citation, confirmed, searched, failed)

    @staticmethod
    def _verification_record(
        original: str,
        paper: Paper | None,
        searched: list[str],
        failed: list[str],
    ) -> CitationVerification:
        if paper is None:
            return CitationVerification(
                input=original,
                status=VerificationStatus.NOT_FOUND,
                providers_searched=searched,
                providers_failed=failed,
            )
        open_access = [paper.pdf_url] if paper.pdf_url else []
        return CitationVerification(
            input=original,
            status=(VerificationStatus.VERIFIED if open_access else VerificationStatus.PAYWALLED),
            paper=paper,
            doi=paper.doi,
            open_access_urls=open_access,
            providers_searched=searched,
            providers_failed=failed,
        )

    async def verify_citations(self, citations: list[str]) -> list[CitationVerification]:
        """Verify a citation list in one call, one record per input in input order.

        A list over the cap of :data:`_MAX_VERIFICATION_BATCH` items refuses
        with ``LIMIT_EXCEEDED`` and causes no provider call. Items verify under
        a semaphore of :data:`_VERIFICATION_CONCURRENCY` concurrent items; one
        item's provider failure never fails the batch. Confirmed papers merge
        through ``deduplicate_papers``; a duplicate item's record carries
        ``duplicate_of`` naming the canonical confirmed paper id.

        Raises:
            VerificationRefusal: ``LIMIT_EXCEEDED`` for an over-cap list.
        """
        items = [line.strip() for line in citations or [] if line and line.strip()]
        if len(items) > _MAX_VERIFICATION_BATCH:
            raise VerificationRefusal("LIMIT_EXCEEDED")
        if not items:
            return []
        semaphore = asyncio.Semaphore(_VERIFICATION_CONCURRENCY)

        async def _one(text: str) -> CitationVerification:
            async with semaphore:
                try:
                    return await self.verify_citation(text)
                except VerificationRefusal:
                    raise
                except Exception as e:
                    logger.error("Verification item failed: error_type=%s", type(e).__name__)
                    return CitationVerification(
                        input=text,
                        status=VerificationStatus.NOT_FOUND,
                        providers_failed=[type(e).__name__],
                    )

        records = list(await asyncio.gather(*[_one(text) for text in items]))
        self._link_duplicates(records)
        return records

    @staticmethod
    def _link_duplicates(records: list[CitationVerification]) -> None:
        """Merge the confirmed papers once; name the canonical on duplicates.

        The merge runs through ``deduplicate_papers``; each record whose
        paper merged into an already-named canonical paper carries
        ``duplicate_of`` naming that canonical confirmed paper id. The first
        record naming a canonical paper is the canonical itself.
        """
        confirmed = [r for r in records if r.paper is not None]
        if len(confirmed) < 2:
            return
        kept, _ = deduplicate_papers([r.paper for r in confirmed])
        by_doi: dict[str, Paper] = {}
        for canonical in kept:
            doi = _get_doi(canonical)
            if doi:
                by_doi.setdefault(doi, canonical)
        claimed: set[str] = set()
        for record in confirmed:
            paper = record.paper
            doi = _get_doi(paper)
            canonical = by_doi.get(doi) if doi else None
            if canonical is None:
                canonical = next(
                    (
                        k
                        for k in kept
                        if _title_similarity(paper.normalized_title, k.normalized_title) >= _VERIFICATION_TITLE_BAR
                        and (
                            not _first_author_last_name(paper)
                            or not _first_author_last_name(k)
                            or _first_author_last_name(paper) == _first_author_last_name(k)
                        )
                    ),
                    None,
                )
            if canonical is None:
                continue
            if canonical.id in claimed:
                record.duplicate_of = canonical.id
            else:
                claimed.add(canonical.id)

    async def ingest_verified_citations(self, citations: list[str]) -> dict:
        """Verify a citation list, ingest only the confirmed papers.

        Returns the per-item records plus an ``ingested`` receipt. A
        ``not_found`` item never ingests. When no engine is reachable,
        ``ingested`` is ``null`` and the records still return: ingestion is
        best-effort and never fatal.

        Raises:
            VerificationRefusal: ``LIMIT_EXCEEDED`` for an over-cap list.
        """
        records = await self.verify_citations(citations)
        confirmed = [r for r in records if r.paper is not None]
        ingested: dict[str, int] | None = None
        if confirmed:
            from .kg_ingest import ingest_papers

            verified_at = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            papers = []
            for record in confirmed:
                paper = record.paper.model_dump()
                paper["verificationStatus"] = record.status.value
                paper["verifiedAt"] = verified_at
                source = paper.get("source")
                paper["verificationProviders"] = [str(source) if source is not None else ""]
                papers.append(paper)
            try:
                ingested = await ingest_papers(papers)
            except Exception as e:
                logger.error("Verified-paper ingestion failed: error_type=%s", type(e).__name__)
                ingested = None
        return {
            "records": [r.model_dump(mode="json") for r in records],
            "ingested": ingested,
        }
