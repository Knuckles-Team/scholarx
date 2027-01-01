# CONN-SCHOLARX-CONNECTOR-CONTENT — The connector serves its packaged content

Owner: scholarx. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `scholarx-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Delivery mapping

Component: scholarx connector
Part: conn.knowledge.scholarx — scholarx

Code: ../../scholarx/__init__.py

## User Scenarios & Testing

### User Story 1 - Citing-papers operation: sx_search action citations (Priority: P1)

The fleet operator and the engine rely on this behaviour of `scholarx`: Add sx_search action citations returning papers that cite a given id. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `scholarx` connector built from the default branch, **When** `tests/test_citing_papers.py::test_sx_search_citations_returns_documented_fields` runs, **Then** test: the action returns the documented fields.

### User Story 2 - Default content (Priority: P1)

The fleet operator and the engine rely on this behaviour of `scholarx`: `pyproject.toml` declares `scholarx-mcp` as the single `scion_sdk.connector` entry point. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `scholarx` connector built from the default branch, **When** `tests/test_default_content_surfaces.py::test_default_content_surfaces` runs, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.

### User Story 3 - Register the SDK paper tools and provider streams (Priority: P1)

The fleet operator and the engine rely on this behaviour of `scholarx`: Subsystem: connector. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `scholarx` connector built from the default branch, **When** `tests/test_paper_tools_served.py::test_registered_tools_search_and_stream` runs, **Then** test: `tests/test_paper_tools_served.py::test_registered_tools_search_and_stream` (L3) calls the three tools through `tools/call` against controlled provider servers.

### User Story 4 - The pack extends only the core ontology (Priority: P1)

The fleet operator and the engine rely on this behaviour of ``: its pack adds terms under the core ontology and declares no second copy of a core term. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `` connector built from the default branch, **When** `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` runs, **Then** the served Turtle declares none of the listed core terms.

### Edge Cases

- The vendor service is unreachable or rejects the credential: the connector returns the SDK typed error and never a partial result.
- An argument outside the documented inputs is refused with the SDK typed refusal and causes no effect on the vendor service.

## Requirements

- **FR-001**: Citing-papers operation: sx_search action citations. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R002`.
- **FR-002**: Default content. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R001`.
- **FR-003**: Register the SDK paper tools and provider streams. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R003`.
- **FR-004**: The pack extends only the core ontology. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R004`.

## Success Criteria

- **SC-001**: Test: the action returns the documented fields. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R002`.
- **SC-002**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R001`.
- **SC-003**: Test: `tests/test_paper_tools_served.py::test_registered_tools_search_and_stream` (L3) calls the three tools through `tools/call` against controlled provider servers. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R003`.
- **SC-004**: The served Turtle declares none of the listed core terms. Rows: `CONN-SCHOLARX-CONNECTOR-CONTENT-R004`.

## Assumptions

- The `scholarx` package keeps the entry point and module layout named in the rows.
- The shared SDK supplies the transport, authentication, retry and certification helpers the rows reuse.

## Why a new spec

Searched `specs/` of `scholarx` with `git grep` for the terms of this spec. No other spec of this repository owns the capability, so this spec owns it.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R002` | plan.md Production caller chain | T-001 | tests/test_citing_papers.py::test_sx_search_citations_returns_documented_fields |
| FR-002 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R001` | plan.md Production caller chain | T-002 | tests/test_default_content_surfaces.py::test_default_content_surfaces |
| FR-003 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R003` | plan.md Production caller chain | T-003 | tests/test_paper_tools_served.py::test_registered_tools_search_and_stream |
| FR-004 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R004` | plan.md Production caller chain | T-004 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |

## Cross-connector use cases

The onboarding video family follows the fleet's shared video pattern: every connector commits its own narration source and digest record, the explainer-video production skill renders it offline, and the hosting rule owned in pipelines publishes it as a release asset. The competency questions below answer the family's own surface; no cross-connector join enters the source.

### CQ-1 What does the connector video state?

- Join keys: none — the narration source joins no ontology classes; the scene content digest is the family's only identity.
- OWL: none — the family declares no properties and enters no vocabulary; the words are prose, not triples.
- SHACL: none — no shapes are declared; the bound test holds the JSON shape and the sentence ceilings instead.
- UQL: none — no graph queries exist; the surface is the README embed and the release asset.
- Source: `docs/video/script.json` — one sentence per beat; every sentence echoes a beat of this repository's README and the bound test proves the grounding.

### CQ-2 Where does the video publish and who hosts it?

- Join keys: none — publication joins no classes; the release asset URL is the stable identity.
- OWL: none — the hosting rule declares no ontology; it is a publication policy.
- SHACL: none — the release procedure gates the assets, not a graph; the bound test holds the embed vectors.
- UQL: none — no graph queries exist; consumers read the README link.
- Hosting rule: pipelines' video hosting rule (cited in prose above) — the video publishes as a release asset of the dedicated immutable `video-<version>` release; the Pages deploy carries zero video bytes.

### CQ-3 When does the video re-render?

- Join keys: none — the re-render rule keys on the scene content digest alone.
- OWL: none — the digest is a hash of the committed JSON, not an ontology record.
- SHACL: none — the digest check in the bound test is the only shape the record holds.
- UQL: none — no graph queries exist; the suite reads the record directly.
- Digest: the scene content digest recorded in `docs/video/digest.json` is the SHA-256 of the canonical JSON of the two scene sources, hashed in name order.

Cross-repo ID: PIPE-PAGES-R071 (pipelines' video hosting rule — the release-asset publication of CONN-SCHOLARX-CONNECTOR-CONTENT-R007; it resolves against pipelines' main when its hosting PR merges).
