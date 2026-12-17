"""CONN-SCHOLARX-CONNECTOR-CONTENT-R012: the research tools are served once, in the sx_ scheme."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastmcp import Client
from scion_sdk.connector import build_server

from scholarx.connector_contracts import EFFECTS

pytestmark = pytest.mark.spec("CONN-SCHOLARX-CONNECTOR-CONTENT-R012")

CLIENT_METHOD_TOOLS = (
    "scholarx_search",
    "scholarx_get_paper",
    "scholarx_get_citing_papers",
    "scholarx_get_recent_papers",
    "scholarx_get_source_status",
    "scholarx_list_categories",
    "scholarx_enabled_sources",
    "scholarx_download_paper",
    "scholarx_download_papers",
    "scholarx_download_urls",
    "scholarx_queue_download",
    "scholarx_get_download_status",
    "scholarx_get_queue_status",
    "scholarx_verify_citation",
    "scholarx_verify_citations",
    "scholarx_ingest_verified_citations",
    "scholarx_ingest_papers",
)
PACKAGE = Path(__file__).resolve().parents[1] / "scholarx"


def _served() -> set[str]:
    import asyncio

    _, mcp = build_server("scholarx", command_args=[])

    async def names() -> set[str]:
        async with Client(mcp) as client:
            return {tool.name for tool in await client.list_tools()}

    return asyncio.run(names())


def test_the_client_method_tools_are_not_served() -> None:
    served = _served()
    assert not served & set(CLIENT_METHOD_TOOLS)
    assert not [name for name in served if name.startswith("scholarx_")]
    assert {"sx_search_search", "sx_search_get", "sx_verify_citation", "sx_ingest_papers", "sx_enabled_sources"} <= served


def test_no_prompt_or_contract_names_a_removed_tool() -> None:
    text = (PACKAGE / "connector_contracts.py").read_text(encoding="utf-8")
    text += (PACKAGE / "connector_sources.py").read_text(encoding="utf-8")
    for prompt in sorted((PACKAGE / "prompts").glob("*.json")):
        text += json.dumps(json.loads(prompt.read_text(encoding="utf-8")))
    assert [name for name in CLIENT_METHOD_TOOLS if name in text] == []


def test_every_hand_written_tool_declares_its_effect() -> None:
    served = _served()
    assert sorted(served - set(EFFECTS)) == []
