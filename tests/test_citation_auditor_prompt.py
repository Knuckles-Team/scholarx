"""CONN-SCHOLARX-LITERATURE-VERIFICATION-R004: the citation auditor is a complete, served agent."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scion_sdk.connector import build_server
from scion_sdk.surface_contracts import load_surface, prompt_agent_findings
from scion_sdk.testing.surface_check import served_surface, surface_check

pytestmark = pytest.mark.spec("CONN-SCHOLARX-LITERATURE-VERIFICATION-R004")

PROMPT = Path(__file__).resolve().parents[1] / "scholarx" / "prompts" / "scholarx-citation-auditor.json"
VERIFY_TOOLS = {
    "sx_verify_citation",
    "sx_verify_citations",
    "sx_ingest_verified_citations",
    "scholarx_verify_citation",
    "scholarx_verify_citations",
    "scholarx_ingest_verified_citations",
}


def _document() -> dict:
    return json.loads(PROMPT.read_text(encoding="utf-8"))


def test_the_auditor_is_served_and_the_surface_has_no_gap() -> None:
    mcp = build_server("scholarx", command_args=[])[1]
    surface = served_surface(mcp)
    assert "scholarx-citation-auditor" in surface.prompts
    assert surface_check("scholarx") == []


def test_every_tool_the_auditor_names_is_served_and_used_by_a_contract() -> None:
    mcp = build_server("scholarx", command_args=[])[1]
    surface = served_surface(mcp)
    declaration = load_surface("scholarx", connector=mcp.name)
    findings = prompt_agent_findings(
        _document(), declaration, surface.tools, surface.skills, name="scholarx-citation-auditor"
    )
    assert findings == []
    assert VERIFY_TOOLS <= set(_document()["agent"]["tools"])


def test_storing_waits_for_approval_and_never_takes_an_unconfirmed_line() -> None:
    agent = _document()["agent"]
    approval = " ".join(agent["guardrails"]["approval_required"])
    assert "sx_ingest_verified_citations" in approval
    never = " ".join(agent["guardrails"]["never"]).lower()
    assert "explicit yes" in never
    assert "not_found" in never and "ingest" in never
    assert agent["data"]["writes"] == []


def test_a_prompt_naming_an_unserved_tool_is_refused() -> None:
    mcp = build_server("scholarx", command_args=[])[1]
    surface = served_surface(mcp)
    declaration = load_surface("scholarx", connector=mcp.name)
    document = _document()
    document["agent"]["tools"] = [*document["agent"]["tools"], "sx_verify_everything"]
    findings = prompt_agent_findings(
        document, declaration, surface.tools, surface.skills, name="scholarx-citation-auditor"
    )
    assert any("sx_verify_everything" in finding for finding in findings)
