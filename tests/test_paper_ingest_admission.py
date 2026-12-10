"""CONN-SCHOLARX-API-COVERAGE-R003: the paper ingest job stages and admits.

A served test drives ``scholarx.kg_ingest.ingest_entities`` — the ingest job —
with a recording engine sink and a fake ``Decide`` transport: the papers are
staged first, the engine admits one, and no claim exists for the excluded
paper. The tool surface carries the ``platform_goals`` argument the job reads.
"""

from __future__ import annotations

import inspect

import pytest
from medulla.generated.source_ingestion import (
    SourceIngestionDisposition,
    SourceIngestStatus,
)
from scion_sdk.adapters.paper_admission import (
    CLAIM_MAPPING,
    STAGED_MAPPING,
    AdmissionBinding,
    PaperAdmissionRefusal,
)
from scion_sdk.testing.sinks import _ingestion_receipt

from scholarx.kg_ingest import ingest_entities, paper_entities
from scholarx.models import Paper, PaperSource

pytestmark = pytest.mark.spec("CONN-SCHOLARX-API-COVERAGE-R003")

BINDING = AdmissionBinding(
    graph="scholarx-live",
    plan={"steps": []},
    feature_schema={"id": "papers"},
    policy={"id": "policy"},
)

PAPERS = [
    Paper(
        id="p1",
        source=PaperSource.ARXIV,
        title="A Study of Multi-Agent Systems",
        authors=["Ada Smith"],
        abstract="We study multi-agent systems.",
        doi="10.1234/mas",
        pdf_url="https://arxiv.org/pdf/2020.00001",
    ),
    Paper(
        id="p2",
        source=PaperSource.ARXIV,
        title="Another Paper",
        authors=["Bo Jones"],
        abstract="We study something else.",
        doi="10.1234/other",
    ),
]

CLAIMS = {
    "c1": {"text": "claim one", "paper_id": "scholarx:paper:p1"},
    "c2": {"text": "claim two", "paper_id": "scholarx:paper:p2"},
}


class _RecordingSink:
    """The engine sink: records every batch it commits."""

    def __init__(self):
        self.batches = []

    async def source_status(self, connector, stream):
        return SourceIngestStatus(connector=connector, stream=stream)

    async def submit(self, batch):
        self.batches.append(batch)
        return _ingestion_receipt(
            batch,
            affected=len(batch.records),
            disposition=SourceIngestionDisposition.COMMITTED,
        )


class _AdmittingEngine:
    """A fake ``Decide`` transport: admits p1, excludes p2."""

    def __init__(self, error=None):
        self.error = error
        self.requests = []

    async def decide(self, request):
        self.requests.append(request)
        if self.error:
            raise self.error
        return {
            "records": [
                {
                    "record_digest": "d" * 8,
                    "outcome": {
                        "outcome": "advisory",
                        "scores": [{"option_id": "scholarx:paper:p1"}],
                    },
                    "premises": [
                        {
                            "fact": "paper.claim_ids:scholarx:paper:p1=c1",
                        }
                    ],
                }
            ]
        }


async def test_ingest_job_uses_staging_and_admission():
    entities, relationships = paper_entities(PAPERS)
    paper_ids = {e["id"] for e in entities if e["node_type"] == "Paper"}
    assert paper_ids == {"scholarx:paper:p1", "scholarx:paper:p2"}

    sink = _RecordingSink()
    engine = _AdmittingEngine()
    result = await ingest_entities(
        entities,
        relationships,
        sink=sink,
        decide=engine,
        admission=BINDING,
        claims=CLAIMS,
        platform_goals="find relevant papers",
        tenant="t",
        graph_version=7,
    )

    # 1. The papers are staged first — one StagedPaper record per paper.
    staged = sink.batches[0]
    assert {r.mapping_reference for r in staged.records} == {STAGED_MAPPING}
    assert {r.record_id for r in staged.records} == paper_ids

    # 2. The engine's Decide request carries the platform goals from the tool
    # argument and the graph version from the engine status.
    request = engine.requests[0]
    assert request["question"]["kind"] == "paper_admission"
    params = {p["name"]: p["value"]["value"] for p in request["params"]}
    assert params == {"graph.version": 7, "platform.goals": "find relevant papers"}

    # 3. Claims land only for the admitted paper: no claim exists for the
    # excluded paper.
    assert len(sink.batches) == 2
    claims = sink.batches[1]
    assert [r.record_id for r in claims.records] == ["c1"]
    assert all(r.mapping_reference == CLAIM_MAPPING for r in claims.records)
    assert not any("p2" in r.record_id for r in claims.records)

    # 4. The receipt counts the staged papers plus the admitted claim.
    assert result == {"nodes": 3, "edges": 0}


async def test_no_engine_answer_admits_no_paper_and_writes_no_claim():
    # The SDK adds no fallback that admits papers when the engine is
    # unavailable: the admission refuses and no claim batch is written.
    entities, relationships = paper_entities(PAPERS)
    sink = _RecordingSink()
    engine = _AdmittingEngine(error=RuntimeError("engine unreachable"))
    with pytest.raises(PaperAdmissionRefusal) as excinfo:
        await ingest_entities(
            entities,
            relationships,
            sink=sink,
            decide=engine,
            admission=BINDING,
            claims=CLAIMS,
            platform_goals="find relevant papers",
            tenant="t",
            graph_version=7,
        )
    assert excinfo.value.code == "PAPER_ADMISSION_UNAVAILABLE"
    assert len(sink.batches) == 1  # staged only; no claim batch


def test_ingest_tool_reads_the_platform_goals_argument():
    from scholarx.mcp_server import register_kg_tools

    class _MCP:
        def __init__(self):
            self.tools = {}

        def tool(self, *args, **kwargs):
            def decorator(func):
                self.tools[func.__name__] = func
                return func

            return decorator

    mcp = _MCP()
    register_kg_tools(mcp)
    signature = inspect.signature(mcp.tools["scholarx_ingest_papers"])
    assert "platform_goals" in signature.parameters
