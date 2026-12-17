# CONN-SCHOLARX-LITERATURE-VERIFICATION — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Summary

This plan states how `scholarx` delivers the rows of `CONN-SCHOLARX-LITERATURE-VERIFICATION`. The live caller is the `scholarx-mcp` serve entry point. The owner is the `scholarx` package. The rows compose the existing fan-out search, the provider DOI lookups, the dedup engine and the `scholarx/kg_ingest.py` write path; they add no second client, store or authority. The plan changes no runtime code.

## Technical Context

- **Language/Version**: Python >=3.12, <3.15
- **Primary Dependencies**: scion-sdk[mcp]>=0.14.1,<0.15; fastmcp; httpx>=0.28.1; Levenshtein>=0.27.6; further pins in `pyproject.toml`
- **Storage**: N/A, the connector keeps no store of its own
- **Testing**: pytest; each row names the proving test as `path::name`
- **Target Platform**: Linux container and stdio or streamable HTTP MCP clients
- **Project Type**: connector
- **Performance Goals**: each item's provider calls obey the shared 30-second timeout (`scholarx/providers/base.py:92`); the batch semaphore bounds fan-out
- **Constraints**: vendor calls go through the provider layer with per-source rate limiting; no connector-local transport
- **Scale/Scope**: 3 active row(s) in this spec

## Constitution Check

- Organization constitution 1.5.0, spec-first change: pass. Every behaviour is a row of this spec with a bound or planned test.
- Repository article R-I, connector scope: pass. The rows stay inside this connector's one external system, the wrapped research paper sources, and reuse the SDK for shared capabilities.

## Project Structure

- `scholarx/models.py` (existing; planned additions: `VerificationStatus`, `CitationVerification`)
- `scholarx/api_client.py` (existing; planned additions: `verify_citation`, `verify_citations`, `ingest_verified_citations`, `_MAX_VERIFICATION_BATCH`)
- `scholarx/mcp_server.py` (existing; planned addition: `register_verification_tools`)
- `scholarx/__init__.py` (existing; planned addition: one `tool_registry` entry)
- `scholarx/kg_ingest.py` (existing; planned addition: verification provenance in `_paper_node`)
- `scholarx/connector_contracts.py` (existing; planned addition: one `ToolUseContract` and one `SurfaceLink`)
- `scholarx/deduplication.py` (existing; reused unchanged)
- `scholarx/providers/` (existing; reused unchanged)
- `tests/test_citation_verification.py` (new, planned)

## Phase 0: Research

No unknowns. Every row names its code and test; the caller chain of each row was read from the code.

## Phase 1: Design

### Architecture

The verification workflow attaches to the existing served surface. `register_verification_tools` in `scholarx/mcp_server.py` (planned) registers three tools; the tool registry in `scholarx/__init__.py` (planned entry) serves them under the `scholarx-mcp` connector identity. The client methods in `scholarx/api_client.py` (planned) compose the existing fan-out search, the provider DOI lookups and the dedup engine. The handoff reuses `scholarx/kg_ingest.py` and adds only the planned provenance fields.

### Untangled design (R001 to R003)

- **Owner.** This repository, the `scholarx` package, owns the three rows; the knowledge-graph write path stays the SDK ingest facade called from `scholarx/kg_ingest.py`.
- **Cohesion.** The verification record model, the client operations and the served tools change together and sit beside each other; the provider API calls and the dedup engine change for another reason and stay apart.
- **Dependency direction.** `scholarx/mcp_server.py` calls `scholarx/api_client.py`, which calls `scholarx/deduplication.py`, `scholarx/models.py` and `scholarx/providers/`; the handoff points at `scholarx/kg_ingest.py`. Every new import points toward code that changes less; no cycle.
- **Interface depth.** The three public client methods are the small surface hiding the work; the parse, confirm and classify helpers stay private to `scholarx/api_client.py`. No new module: one call-site file would not justify an abstraction.
- **Special cases.** The status taxonomy treats DOI input, citation input and provider failure uniformly: every path ends in one of the three statuses or in a typed refusal. No branch patches one source's symptom.
- **State.** None. A verification is one computation; the three statuses classify an outcome, they are not a lifecycle.
- **Environment.** None beyond the existing provider configuration; the optional provider API keys stay in environment variables and never enter a record.

## Phase 2: Task approach

`tasks.md` holds one task per row, producer first. Rows that depend on none run in parallel. A task is checked when its `Spec:` trailer is on the default branch.

## Complexity Tracking

None. The constitution check passed.

## Build contract

- `pre-commit run --all-files` runs ruff check, ruff format, the shared `connector-standard`, `secrets` and `dependency-readiness` gates at the pinned shared revision.
- The pre-push `spec` hook runs the spec-standard, contract-coverage, decomposition, status and trailer gates; `tests-fast` runs the test suite.
- `uv run pytest tests` runs the proving tests; a planned test is added by the code change that lands its row.
- A change adds no scanner suppression and no duplicate implementation of an SDK helper.

## Production caller chain

- `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001`: the `scholarx-mcp` serve entry point (`pyproject.toml`) builds the Connector declared in `scholarx/__init__.py:100`; its tool registry (scholarx/__init__.py:109) runs `register_verification_tools` (planned) in `scholarx/mcp_server.py`; `sx_verify_citation` calls `ScholarXClient.verify_citation` (planned) in `scholarx/api_client.py`, which calls provider `search` and `get_paper` and `deduplicate_papers`.
- `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002`: the same registry runs `register_verification_tools` (planned); `sx_verify_citations` calls `ScholarXClient.verify_citations` (planned) in `scholarx/api_client.py`, which calls `verify_citation` per item and `deduplicate_papers` (scholarx/deduplication.py:133) once at the end.
- `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003`: the same registry runs `register_verification_tools` (planned); `sx_ingest_verified_citations` calls `ScholarXClient.ingest_verified_citations` (planned) in `scholarx/api_client.py`, which calls `verify_citations` and then `kg_ingest.ingest_papers` (scholarx/kg_ingest.py:233), which calls `ingest_entities` (scholarx/kg_ingest.py:77) and the SDK ingest facade.
- `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004`: MCP `prompts/list` reaches `scholarx/prompts/scholarx-citation-auditor.json`, which `scholarx/connector_contracts.py` binds to the `verify-citations` and `read-a-paper` contracts through the `citation-auditor` role and the `verify-citations` link.

## Cross-repo seams

None. The rows reuse the in-repo `scholarx/kg_ingest.py` path and the published `scion-sdk` package, which the connector imports.
