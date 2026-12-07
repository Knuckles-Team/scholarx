"""CONN-SCHOLARX-CONNECTOR-CONTENT-R003: the SDK paper tools, served.

A served test calls ``paper_search``, ``paper_stream_arxiv`` and
``paper_download`` through ``tools/call`` against a controlled provider, with
the shared quota bound to a recording engine client: the connector owns the
provider binding and the document offers, the SDK owns the served surface.
"""

from __future__ import annotations

import pytest
from fastmcp import Client, FastMCP
from scion_sdk.adapters.paper_models import DocumentOffer, PaperQuery

from scholarx.models import Paper, PaperSource
from scholarx.sdk_paper_tools import register

pytestmark = pytest.mark.spec("CONN-SCHOLARX-CONNECTOR-CONTENT-R003")


class _ControlledProvider:
    """One controlled provider: fixed papers, no network."""

    source = PaperSource.ARXIV

    def __init__(self, papers):
        self._papers = list(papers)
        self.search_calls = 0

    async def search(self, query):
        self.search_calls += 1
        return list(self._papers)


class _FakeQuotaClient:
    """The engine KV the shared quota CASes against: an in-memory store."""

    def __init__(self):
        self.store: dict[str, tuple[int, bytes]] = {}

    async def _send(self, method, params=None, graph=None, *, idempotency_key=None):
        if method == "KvGet":
            entry = self.store.get(params["key"])
            return None if entry is None else {"value": entry[1], "version": entry[0]}
        if method == "KvCas":
            key = params["key"]
            entry = self.store.get(key)
            current = entry[0] if entry else 0
            if current != params["expected_version"]:
                return {"swapped": False, "version": current}
            self.store[key] = (current + 1, params["new"])
            return {"swapped": True, "version": current + 1}
        raise AssertionError(f"unexpected engine method: {method}")


def _paper() -> Paper:
    return Paper(
        id="2020.00001",
        source=PaperSource.ARXIV,
        title="A Study of Multi-Agent Systems",
        authors=["Ada Smith"],
        abstract="We study multi-agent systems.",
        doi="10.1234/mas",
        url="https://arxiv.org/abs/2020.00001",
        pdf_url="https://arxiv.org/pdf/2020.00001",
    )


async def test_registered_tools_search_and_stream(tmp_path):
    provider = _ControlledProvider([_paper()])
    server = FastMCP("scholarx-test")
    register(
        server,
        providers={"arxiv": provider},
        quota_client=_FakeQuotaClient(),
        storage_root=tmp_path,
    )

    async with Client(server) as client:
        # 1. paper_search through the connector's provider binding.
        query = PaperQuery(
            tenant="scholarx",
            query="multi-agent systems",
            provider_ids=("arxiv",),
            schema_revision="v1",
        )
        result = await client.call_tool("paper_search", {"query": query.model_dump(mode="json")})
        body = result.structured_content
        assert body["completeness"] == "complete", body
        assert body["reports"][0]["outcome"] == "ok"
        assert body["records"][0]["title"] == "A Study of Multi-Agent Systems"
        # The confirmed DOI is the record's canonical identity.
        assert body["records"][0]["canonical_id"] == "doi:10.1234/mas"
        # The connector owns the document offer: the record carries it.
        offers = body["records"][0]["document_offers"]
        assert [offer["url"] for offer in offers] == ["https://arxiv.org/pdf/2020.00001"]

        # 2. The provider stream serves one page of the same provider.
        page = await client.call_tool("paper_stream_arxiv", {})
        stream = page.structured_content
        assert stream["records"][0]["title"] == "A Study of Multi-Agent Systems"
        assert stream["next"] is None
        assert stream["checkpoint"]["generation"]

        # 3. paper_download is governed: an offer outside the connector's
        # declared document allow-list refuses closed, and no transfer runs.
        denied = await client.call_tool(
            "paper_download",
            {
                "request": {
                    "tenant": "scholarx",
                    "paper_id": "doi:10.1234/mas",
                    "revision": None,
                    "offer": DocumentOffer(
                        provider_id="arxiv",
                        url="https://evil.example.org/paper.pdf",
                        media_type="application/pdf",
                    ).model_dump(mode="json"),
                }
            },
        )
        assert denied.structured_content == {"receipt": None, "reason": "unauthorized"}

    assert provider.search_calls == 2  # the search and the stream page
