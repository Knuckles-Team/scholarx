"""CONN-SCHOLARX-LITERATURE-VERIFICATION: citation verification against controlled providers.

Served tests call the ``sx_verify_citation`` / ``sx_verify_citations`` /
``sx_ingest_verified_citations`` tools through the registered surface with a
controlled provider set, so every assertion crosses the real MCP tool wrapper
and the real ``ScholarXClient`` verification path.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from scholarx.api_client import ScholarXClient
from scholarx.mcp_server import register_verification_tools
from scholarx.models import Paper, PaperSource

pytestmark = pytest.mark.spec("CONN-SCHOLARX-LITERATURE-VERIFICATION-R001")

CITATION = "Smith et al. 2020. A Study of Multi-Agent Systems. Nature"


class _FakeProvider:
    """A controlled provider: returns fixed papers, records its calls."""

    def __init__(self, source: PaperSource, papers=None, doi_paper=None):
        self.source = source
        self._papers = list(papers or [])
        self._doi_paper = doi_paper
        self.search_calls = 0
        self.doi_calls = 0

    async def search(self, query):
        self.search_calls += 1
        return list(self._papers)

    async def get_paper(self, paper_id):
        self.doi_calls += 1
        return self._doi_paper


class _MCP:
    def __init__(self):
        self.tools = {}

    def tool(self, *args, **kwargs):
        def decorator(func):
            self.tools[func.__name__] = func
            return func

        return decorator


def _client_with(providers: dict) -> ScholarXClient:
    client = ScholarXClient()
    client._providers = dict(providers)
    return client


def _paper(**overrides) -> Paper:
    base = dict(
        id="arxiv:2020.00001",
        source=PaperSource.ARXIV,
        title="A Study of Multi-Agent Systems",
        authors=["Ada Smith"],
        abstract="We study multi-agent systems.",
        doi="10.1234/mas",
        url="https://arxiv.org/abs/2020.00001",
        pdf_url="https://arxiv.org/pdf/2020.00001",
    )
    base.update(overrides)
    return Paper(**base)


def _served(client):
    mcp = _MCP()
    register_verification_tools(mcp)
    return mcp, patch("scholarx.mcp_server._get_client", return_value=client)


async def test_verify_citation_returns_verified_paywalled_and_not_found():
    # 1. A confirmed paper with an open-access URL is `verified`.
    provider = _FakeProvider(PaperSource.ARXIV, papers=[_paper()])
    mcp, patcher = _served(_client_with({PaperSource.ARXIV: provider}))
    with patcher:
        out = await mcp.tools["sx_verify_citation"](citation=CITATION)
    assert out["status"] == "verified"
    assert out["doi"] == "10.1234/mas"
    assert out["open_access_urls"] == ["https://arxiv.org/pdf/2020.00001"]
    assert out["providers_searched"] == ["arxiv"]
    assert out["providers_failed"] == []

    # 2. A confirmed paper without an open-access URL is `paywalled`.
    provider = _FakeProvider(PaperSource.ARXIV, papers=[_paper(pdf_url=None)])
    mcp, patcher = _served(_client_with({PaperSource.ARXIV: provider}))
    with patcher:
        out = await mcp.tools["sx_verify_citation"](citation=CITATION)
    assert out["status"] == "paywalled"
    assert out["open_access_urls"] == []
    assert out["paper"]["title"] == "A Study of Multi-Agent Systems"

    # 3. An unconfirmed citation is `not_found`, naming the providers searched.
    provider = _FakeProvider(PaperSource.ARXIV, papers=[_paper(title="Unrelated Work")])
    mcp, patcher = _served(_client_with({PaperSource.ARXIV: provider}))
    with patcher:
        out = await mcp.tools["sx_verify_citation"](citation=CITATION)
    assert out["status"] == "not_found"
    assert out["paper"] is None
    assert out["providers_searched"] == ["arxiv"]

    # 4. A blank input refuses with CITATION_REQUIRED and calls no provider.
    mcp, patcher = _served(_client_with({}))
    with patcher:
        out = await mcp.tools["sx_verify_citation"](citation="   ")
    assert out == {"error": "CITATION_REQUIRED"}

    # 5. A DOI input resolves through the providers that accept a DOI lookup.
    provider = _FakeProvider(PaperSource.SEMANTIC_SCHOLAR, doi_paper=_paper())
    mcp, patcher = _served(_client_with({PaperSource.SEMANTIC_SCHOLAR: provider}))
    with patcher:
        out = await mcp.tools["sx_verify_citation"](citation="doi:10.1234/mas")
    assert out["status"] == "verified"
    assert provider.doi_calls == 1
    assert provider.search_calls == 0


@pytest.mark.spec("CONN-SCHOLARX-LITERATURE-VERIFICATION-R002")
async def test_batch_verify_links_duplicates_to_one_record():
    other = _paper(
        id="arxiv:2021.00002",
        title="Another Paper",
        authors=["Bo Jones"],
        doi="10.1234/other",
        pdf_url=None,
    )
    citations = [CITATION, "Jones et al. 2021. Another Paper. Science", CITATION]

    def _provider_for(query):
        if "Another Paper" in query.query:
            return [other]
        return [_paper()]

    provider = _FakeProvider(PaperSource.ARXIV)
    provider.search = AsyncMock(side_effect=lambda query: _provider_for(query))
    client = _client_with({PaperSource.ARXIV: provider})
    mcp, patcher = _served(client)
    with patcher:
        out = await mcp.tools["sx_verify_citations"](citations="\n".join(citations))

    records = out["records"]
    assert [r["input"] for r in records] == citations  # one record per input, in order
    assert [r["status"] for r in records] == ["verified", "paywalled", "verified"]
    assert records[0]["duplicate_of"] is None
    assert records[1]["duplicate_of"] is None
    # The duplicate item names the canonical confirmed paper id.
    assert records[2]["duplicate_of"] == records[0]["paper"]["id"]

    # An over-cap list refuses with LIMIT_EXCEEDED and causes no provider call.
    provider = _FakeProvider(PaperSource.ARXIV, papers=[_paper()])
    mcp, patcher = _served(_client_with({PaperSource.ARXIV: provider}))
    with patcher:
        out = await mcp.tools["sx_verify_citations"](citations="\n".join([CITATION] * 51))
    assert out == {"error": "LIMIT_EXCEEDED"}
    assert provider.search_calls == 0


@pytest.mark.spec("CONN-SCHOLARX-LITERATURE-VERIFICATION-R003")
async def test_handoff_ingests_only_verified_papers_with_provenance():
    from scion_sdk.ingest import IngestError

    unconfirmed = _paper(title="Unrelated Work")
    provider = _FakeProvider(PaperSource.ARXIV, papers=[_paper(), unconfirmed])
    client = _client_with({PaperSource.ARXIV: provider})
    citations = [CITATION, "Someone et al. 1999. A Different Work. Nowhere"]

    mcp, patcher = _served(client)
    with (
        patcher,
        patch(
            "scholarx.kg_ingest.ingest_papers",
            new=AsyncMock(return_value={"nodes": 1, "edges": 3}),
        ) as ingest_papers,
    ):
        out = await mcp.tools["sx_ingest_verified_citations"](citations="\n".join(citations))

    # Only the confirmed paper ingests; the not_found item never does.
    assert [r["status"] for r in out["records"]] == ["verified", "not_found"]
    papers = ingest_papers.call_args.args[0]
    assert len(papers) == 1
    assert papers[0]["title"] == "A Study of Multi-Agent Systems"
    # The verification record travels with the paper.
    assert papers[0]["verificationStatus"] == "verified"
    assert papers[0]["verifiedAt"]
    assert papers[0]["verificationProviders"] == ["arxiv"]
    assert out["ingested"] == {"nodes": 1, "edges": 3}

    # When no engine is reachable, `ingested` is null and the records still return.
    mcp, patcher = _served(client)
    with (
        patcher,
        patch(
            "scholarx.kg_ingest.ingest_papers",
            new=AsyncMock(side_effect=IngestError("engine unreachable")),
        ),
    ):
        out = await mcp.tools["sx_ingest_verified_citations"](citations=CITATION)
    assert out["ingested"] is None
    assert out["records"][0]["status"] == "verified"
