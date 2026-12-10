"""The SDK paper tools, wired to ScholarX's own providers (connector-owned bindings).

CONN-SCHOLARX-CONNECTOR-CONTENT-R003 and CONN-SCHOLARX-API-COVERAGE-R002:
process start registers the SDK's served paper tools — ``paper_search``,
``paper_download``, one provider stream per supported provider, and the
destructive ``paper_maintenance_apply`` order tool. The connector owns the
provider API bindings, the cursors and the document offers; the SDK owns the
served surface. Every registration is a plain call into the SDK adapters;
nothing here re-implements a search, a quota slot or a withdrawal.

The engine-facing inputs resolve lazily and refuse closed: the shared quota
and the maintenance sink both need the engine, and a connector without one
serves the tools but never commits a record.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from scion_sdk.adapters.paper_download import (
    DocumentAdmission,
    PaperDocumentService,
)
from scion_sdk.adapters.paper_ingest_tool import register_paper_provider_stream
from scion_sdk.adapters.paper_models import (
    DocumentOffer,
    PaperQuery,
    ProviderReference,
)
from scion_sdk.adapters.paper_provider import ProviderPage, ProviderPaper
from scion_sdk.adapters.paper_quota import PaperQuotaPolicy, SharedPaperQuota
from scion_sdk.adapters.paper_search import PaperSearchService, ProviderBinding
from scion_sdk.adapters.paper_tool import (
    register_paper_download_tool,
    register_paper_maintenance_tool,
    register_paper_search_tool,
)
from scion_sdk.http.options import HttpClientOptions
from scion_sdk.http.retry import RetryPolicy

from scholarx.kg_ingest import _BINDING

#: The served maintenance order stream: the connector's own ingest stream.
MAINTENANCE_STREAM = _BINDING.stream

#: One provider page per stream search; the providers' own caps still apply.
_STREAM_PAGE_SIZE = 50

#: The default provider spacing when a provider declares no rate limit.
_DEFAULT_SPACING_NS = 1_000_000_000

#: The document-transfer spacing (conservative: one transfer per 10 s).
_DOCUMENT_SPACING_NS = 10_000_000_000

#: The query the host fixes for a provider stream: a plain research term every
#: configured provider searches with; the stream is the provider's delta feed.
_STREAM_QUERY = "multi-agent systems"

#: The connector's declared document egress allow-list, by provider: the
#: origins the providers themselves publish full text from, plus the API
#: origins the providers are configured against. An offer outside this
#: list is refused closed — the connector never transfers to an origin it
#: cannot vouch for.
_DOCUMENT_ORIGIN_HOSTS = {
    "arxiv": {"arxiv.org", "export.arxiv.org"},
    "pmc": {"ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov", "eutils.ncbi.nlm.nih.gov"},
    "biorxiv": {"biorxiv.org", "www.biorxiv.org", "api.biorxiv.org"},
    "medrxiv": {"medrxiv.org", "www.medrxiv.org", "api.medrxiv.org"},
    "psyarxiv": {"psyarxiv.org", "www.psyarxiv.org", "api.psyarxiv.org"},
    "osf": {"osf.io", "www.osf.io", "api.osf.io"},
    "semantic_scholar": {
        "semanticscholar.org",
        "www.semanticscholar.org",
        "api.semanticscholar.org",
        "pdfs.semanticscholar.org",
    },
}


class _ScholarXProviderAdapter:
    """One ScholarX provider as the SDK's ``PaperProvider``.

    The adapter owns the query mapping and the record mapping (including the
    document offers); the provider keeps its own API binding and rate limit.
    """

    def __init__(self, name: str, provider: Any) -> None:
        self.name = name
        self._provider = provider

    async def search(self, query: PaperQuery, cursor: str | None) -> ProviderPage:
        from scholarx.models import SearchQuery

        page = min(getattr(query, "page_bound", None) or _STREAM_PAGE_SIZE, 200)
        papers = await self._provider.search(SearchQuery(query=query.query, max_results=page))
        return ProviderPage(
            records=tuple(self._record(paper) for paper in papers or ()),
            cursor=None,
        )

    def _record(self, paper: Any) -> ProviderPaper:
        from scion_sdk.adapters.paper_models import FieldEvidence

        offers: tuple[DocumentOffer, ...] = ()
        if paper.pdf_url:
            offers = (
                DocumentOffer(
                    provider_id=self.name,
                    url=paper.pdf_url,
                    media_type="application/pdf",
                ),
            )
        # Every populated metadata field carries its provider evidence: the
        # value's origin is this provider's own record for this paper.
        evidence: dict[str, tuple[FieldEvidence, ...]] = {}
        values = {
            "title": paper.title,
            "authors": list(paper.authors or ()),
            "abstract": paper.abstract or "",
            "publication_date": paper.published_date,
        }
        for field, value in values.items():
            if value:
                evidence[field] = (
                    FieldEvidence(
                        provider_id=self.name,
                        source_id=paper.id,
                        location=field,
                    ),
                )
        return ProviderPaper(
            reference=ProviderReference(
                provider_id=self.name,
                record_id=paper.id,
                original_id=paper.id,
            ),
            doi=paper.doi,
            title=paper.title,
            authors=tuple(paper.authors or ()),
            abstract=paper.abstract or None,
            publication_date=paper.published_date,
            document_offers=offers,
            field_provenance=evidence,
        )


class _LazyQuotaClient:
    """The engine client for the shared quota, resolved on first use.

    :class:`~scion_sdk.adapters.paper_quota.SharedPaperQuota` needs a verified
    engine client for its KV CAS; the connector reaches it through the same
    ingest service ``scholarx.kg_ingest`` already uses. Without an engine the
    first quota acquisition fails closed — no request is ever served unthrottled.
    """

    async def _send(
        self,
        method: str,
        params: Any = None,
        graph: str | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> Any:
        client = _engine_client()
        return await client._send(method, params, graph, idempotency_key=idempotency_key)


class _LazySink:
    """The connector's engine sink, resolved on first use.

    The sink is the transport the ``scholarx.kg_ingest`` ingest facade already
    commits through (CONN-SCHOLARX-API-COVERAGE-R002: the maintenance order
    binds exactly that sink). Without an engine the first call fails closed.
    """

    async def source_status(self, connector: str, stream: str) -> Any:
        return await _engine_sink().source_status(connector, stream)

    async def submit(self, request: Any) -> Any:
        return await _engine_sink().submit(request)


def _engine_service() -> Any:
    from scion_sdk.ingest import current_ingest

    return current_ingest()


def _engine_client() -> Any:
    """The engine client the ingest facade already holds (quota KV CAS)."""
    transport = getattr(_engine_service(), "_transport", None)
    client = getattr(transport, "_client", None)
    if client is None:
        from scion_sdk.ingest import IngestUnavailableError

        raise IngestUnavailableError("no engine client is reachable for the paper quota")
    return client


def _engine_sink() -> Any:
    """The engine sink the ingest facade already commits through."""
    transport = getattr(_engine_service(), "_transport", None)
    if transport is None:
        from scion_sdk.ingest import IngestUnavailableError

        raise IngestUnavailableError("no engine sink is reachable")
    return transport


def _spacing_ns(provider: Any) -> int:
    rate = getattr(getattr(provider, "config", None), "requests_per_second", 0)
    if not rate or rate <= 0:
        return _DEFAULT_SPACING_NS
    return max(1, int(1_000_000_000 / rate))


def _bindings(
    providers: Mapping[str, Any],
) -> dict[str, ProviderBinding]:
    return {
        name: ProviderBinding(
            provider=_ScholarXProviderAdapter(name, provider),
            quota=PaperQuotaPolicy(
                provider_id=name,
                credential_group=f"{name}-public",
                policy_revision="v1",
                minimum_spacing_ns=_spacing_ns(provider),
            ),
        )
        for name, provider in providers.items()
    }


def _document_origins(provider_id: str) -> set[str]:
    hosts = _DOCUMENT_ORIGIN_HOSTS.get(provider_id, set())
    return {f"https://{host}" for host in hosts}


def _download_service(quota: SharedPaperQuota, storage_root: Path | None) -> PaperDocumentService:
    """The governed transfer: host admission, pinned egress, one attempt."""

    async def _admit(request: Any, context: Any) -> DocumentAdmission | None:
        if context is None or not str(request.tenant or "").strip():
            return None
        offer = request.offer
        parts = urlsplit(offer.url)
        if parts.scheme != "https" or not parts.netloc:
            return None
        if parts.netloc not in _DOCUMENT_ORIGIN_HOSTS.get(offer.provider_id, set()):
            return None
        root = storage_root or _default_storage_root()
        return DocumentAdmission(
            root=Path(root),
            http=HttpClientOptions(
                base_url=f"{parts.scheme}://{parts.netloc}",
                pin_egress=True,
                retry=RetryPolicy(max_attempts=1),
            ),
            quota=PaperQuotaPolicy(
                provider_id=offer.provider_id,
                credential_group=f"{offer.provider_id}-documents",
                policy_revision="v1",
                minimum_spacing_ns=_DOCUMENT_SPACING_NS,
            ),
        )

    return PaperDocumentService(quota, _admit)


def _default_storage_root() -> Path:
    from scholarx.paper_storage import PaperStorage

    return Path(PaperStorage().storage_dir)


def _configured_providers() -> dict[str, Any]:
    """The enabled ScholarX providers, by source name (the connector's bindings)."""
    from scholarx.mcp_server import _get_client

    client = _get_client()
    return {source.value: provider for source, provider in client._providers.items()}


def register(
    mcp: Any,
    *,
    providers: Mapping[str, Any] | None = None,
    quota_client: Any | None = None,
    sink: Any | None = None,
    storage_root: Path | None = None,
    stream_query: str = _STREAM_QUERY,
) -> None:
    """Register the SDK paper tools on the served surface.

    ``providers``, ``quota_client``, ``sink``, ``storage_root`` and
    ``stream_query`` are the injectable inputs (tests bind controlled
    providers and a recording sink); in production they resolve from the
    connector's own configuration and the engine the ingest facade already
    uses.
    """
    selected = (
        dict(providers)
        if providers is not None
        else {name: provider for name, provider in _configured_providers().items()}
    )
    quota = SharedPaperQuota(quota_client if quota_client is not None else _LazyQuotaClient())

    async def _authorize(query: PaperQuery, context: Any) -> bool:
        # The host authenticates each request context: a served call carries
        # an MCP context and a tenant; nothing else authorizes a search.
        return context is not None and bool(str(query.tenant or "").strip())

    service = PaperSearchService(_bindings(selected), quota=quota, authorize=_authorize)
    register_paper_search_tool(mcp, service)
    register_paper_download_tool(mcp, _download_service(quota, storage_root))
    for name in selected:
        register_paper_provider_stream(
            mcp,
            service,
            PaperQuery(
                tenant="scholarx",
                query=stream_query,
                provider_ids=(name,),
                schema_revision="v1",
            ),
            name=f"paper_stream_{name}",
            connector=_BINDING.server,
        )
    register_paper_maintenance_tool(
        mcp,
        sink if sink is not None else _LazySink(),
        connector=_BINDING.connector,
        stream=MAINTENANCE_STREAM,
    )
