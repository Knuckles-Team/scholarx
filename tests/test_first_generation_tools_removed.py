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


#: Every tool the previous PyPI release served.
PREVIOUS_RELEASE_TOOLS = (
    "scholarx_download_paper",
    "scholarx_download_papers",
    "scholarx_download_urls",
    "scholarx_enabled_sources",
    "scholarx_get_citing_papers",
    "scholarx_get_download_status",
    "scholarx_get_paper",
    "scholarx_get_queue_status",
    "scholarx_get_recent_papers",
    "scholarx_get_source_status",
    "scholarx_ingest_papers",
    "scholarx_list_categories",
    "scholarx_queue_download",
    "scholarx_search",
    "sx_download_papers",
    "sx_download_urls",
    "sx_enabled_sources",
    "sx_info_categories",
    "sx_info_sources",
    "sx_search_author",
    "sx_search_citations",
    "sx_search_get",
    "sx_search_recent",
    "sx_search_search",
    "sx_storage_bulk_download",
    "sx_storage_download",
    "sx_storage_download_url",
    "sx_storage_queue",
    "sx_storage_status",
    "sx_storage_stored",
)
#: The previous-release tools this release no longer serves, and the served tool that replaces each
#: (None: removed with no successor).
RETIRED_TOOLS = {
    "scholarx_download_paper": "sx_storage_download",
    "scholarx_download_papers": "sx_download_papers",
    "scholarx_download_urls": "sx_download_urls",
    "scholarx_enabled_sources": "sx_enabled_sources",
    "scholarx_get_citing_papers": "sx_search_citations",
    "scholarx_get_download_status": "sx_storage_status",
    "scholarx_get_paper": "sx_search_get",
    "scholarx_get_queue_status": "sx_storage_queue",
    "scholarx_get_recent_papers": "sx_search_recent",
    "scholarx_get_source_status": "sx_info_sources",
    "scholarx_ingest_papers": "sx_ingest_papers",
    "scholarx_list_categories": "sx_info_categories",
    "scholarx_queue_download": "sx_storage_bulk_download",
    "scholarx_search": "sx_search_search",
}


def test_retired_tool_names_point_to_their_successors() -> None:
    """Each lost name is declared retired, no longer served, and its successor is served."""
    from scion_sdk.connector_builder.check_tool_parity import declared_retired_tools, lost_tools

    served = _served()
    retired = declared_retired_tools(Path(__file__).resolve().parents[1])
    assert set(RETIRED_TOOLS) <= retired
    assert not set(RETIRED_TOOLS) & served
    assert {new for new in RETIRED_TOOLS.values() if new} <= served
    # The previous release served every old name; with the declaration none is a lost tool,
    # and the declared names are exactly the lost ones.
    assert lost_tools(set(PREVIOUS_RELEASE_TOOLS), served, retired) == []
    assert lost_tools(set(PREVIOUS_RELEASE_TOOLS), served, set()) == sorted(RETIRED_TOOLS)
