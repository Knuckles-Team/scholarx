"""CONN-SCHOLARX-API-COVERAGE-R002: the maintenance tool binds the scholarx stream.

A served test lists the registered surface and applies one admitted
maintenance order through ``paper_maintenance_apply``: the order executes as
engine withdrawals against the connector's own ingest stream (the sink
``scholarx.kg_ingest`` commits through). An idle server performs no
withdrawal, and a stale revision refuses closed.
"""

from __future__ import annotations

import pytest
from fastmcp import Client, FastMCP
from medulla.generated.source_ingestion import (
    SourceCheckpoint,
    SourceIngestionDisposition,
    SourceIngestStatus,
    SourceTombstoneReceipt,
)
from scion_sdk.adapters.paper_maintenance import PaperMaintenanceOrder
from scion_sdk.testing.sinks import _ingestion_receipt

from scholarx.sdk_paper_tools import register
from tests.test_paper_tools_served import _ControlledProvider, _FakeQuotaClient

pytestmark = pytest.mark.spec("CONN-SCHOLARX-API-COVERAGE-R002")

CHECKPOINT = SourceCheckpoint(stream="scholarx", position="p1", content_hash="a" * 64)
REVISION = "b" * 64


class RecordingSink:
    """The connector's engine sink: records every batch it commits."""

    def __init__(self, *, digest=REVISION):
        self.batches = []
        self.digest = digest

    async def source_status(self, connector, stream):
        return SourceIngestStatus(
            connector=connector,
            stream=stream,
            accepted_checkpoint=CHECKPOINT,
            accepted_checkpoint_digest=self.digest,
        )

    async def submit(self, batch):
        self.batches.append(batch)
        receipt = _ingestion_receipt(batch, affected=0, disposition=SourceIngestionDisposition.COMMITTED)
        tombstones = [
            SourceTombstoneReceipt(
                entity=withdrawal.entity.model_dump(),
                node_id=f"n:{withdrawal.entity.record_id}",
                reason=withdrawal.reason,
            )
            for withdrawal in batch.withdrawals
        ]
        return receipt.model_copy(
            update={
                "tombstones": tombstones,
                "tombstoned_count": len(tombstones),
                "receipt_digest": "c" * 64,
            }
        )


def _order(**over):
    base = {
        "order_id": "o1",
        "tenant_id": "t",
        "goal_id": "g",
        "candidate_ids": ("scholarx:paper:p1", "scholarx:paper:p2"),
        "expected_revision": REVISION,
        "cost_ceiling": 2,
        "owner_authorization_ref": "auth:1",
        "admission_verdict_digest": "d" * 64,
        "issued_at_ms": 1,
        "expires_at_ms": 10_000_000_000_000,
    }
    base.update(over)
    return PaperMaintenanceOrder(**base)


async def test_tool_binds_the_scholarx_stream(tmp_path):
    sink = RecordingSink()
    server = FastMCP("scholarx-test")
    register(
        server,
        providers={"arxiv": _ControlledProvider([])},
        quota_client=_FakeQuotaClient(),
        sink=sink,
        storage_root=tmp_path,
    )

    async with Client(server) as client:
        tools = await client.list_tools()
        (tool,) = [t for t in tools if t.name == "paper_maintenance_apply"]
        assert tool.annotations.destructive_hint is True

        # An idle server performs no withdrawal.
        assert sink.batches == []

        # The order binds the connector's own ingest stream.
        applied = await client.call_tool(
            "paper_maintenance_apply",
            {"order": _order().model_dump(mode="json")},
        )
        assert applied.structured_content["reason"] is None
        receipt = applied.structured_content["receipt"]
        assert receipt["withdrawn_ids"] == ["scholarx:paper:p1", "scholarx:paper:p2"]
        assert sink.batches[0].withdrawals[0].entity.stream == "scholarx"

        # A stale revision refuses closed and writes nothing.
        stale = await client.call_tool(
            "paper_maintenance_apply",
            {"order": _order(expected_revision="f" * 64).model_dump(mode="json")},
        )
        assert stale.structured_content == {"receipt": None, "reason": "STALE_REVISION"}
        assert len(sink.batches) == 1
