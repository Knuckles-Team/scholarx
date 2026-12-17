# CONN-SCHOLARX-LITERATURE-VERIFICATION — The connector verifies cited papers against their original sources

Owner: scholarx. Cross-repo IDs: none.

## Purpose and user stories

The `scholarx-mcp` server verifies cited papers against the provider sources it wraps.
A consuming library resolves one citation or a DOI, receives confirmed metadata with a
DOI and open-access links, verifies a citation list in one call, and hands the verified
papers to the knowledge graph with their verification record. A citation no provider
confirms is `not_found`; the connector never guesses a match.

## Delivery mapping

Component: scholarx connector
Part: conn.knowledge.scholarx — scholarx

Code: ../../scholarx/__init__.py

## User Scenarios & Testing

### User Story 1 - Verify one cited paper (Priority: P1)

The fleet operator and the engine rely on this behaviour of `scholarx`: `sx_verify_citation` resolves one citation string or DOI against the provider sources and returns the verification status with the confirmed metadata. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `scholarx` connector built from the default branch, **When** `tests/test_citation_verification.py::test_verify_citation_returns_verified_paywalled_and_not_found` runs, **Then** a confirmed paper with an open-access link returns `verified` with its DOI and open-access URLs; a confirmed paper without one returns `paywalled`; an unconfirmed citation returns `not_found` naming the providers searched.

### User Story 2 - Verify a citation list in one call (Priority: P1)

The fleet operator and the engine rely on this behaviour of `scholarx`: `sx_verify_citations` verifies a citation list in one call, returns one record per item, and links duplicate citations to one canonical record. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `scholarx` connector built from the default branch, **When** `tests/test_citation_verification.py::test_batch_verify_links_duplicates_to_one_record` runs, **Then** every item carries its own status, a duplicate item carries `duplicate_of` naming the canonical confirmed paper id, and an over-cap list refuses with `LIMIT_EXCEEDED` and makes no provider call.

### User Story 3 - Hand verified papers to the knowledge graph (Priority: P1)

The fleet operator and the engine rely on this behaviour of `scholarx`: `sx_ingest_verified_citations` ingests only the confirmed papers, as typed document nodes carrying their verification record. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `scholarx` connector built from the default branch, **When** `tests/test_citation_verification.py::test_handoff_ingests_only_verified_papers_with_provenance` runs, **Then** no `not_found` item ingests, each ingested `:Paper` node carries its verification provenance, and `ingested` is `null` when no engine is reachable.

### Edge Cases

- A citation no provider confirms returns `not_found` naming the providers searched; the connector never guesses a match.
- A provider errors during verification: the record names it under `providers_failed`; the batch continues with the remaining items.
- An empty single citation is refused with `CITATION_REQUIRED`; an empty batch list returns empty results and makes no provider call.
- A list over the batch cap is refused with `LIMIT_EXCEEDED` and causes no provider call.
- No knowledge-graph engine is reachable: the handoff returns `ingested: null` and never fails the verification records.

## Requirements

- **FR-001**: Citation verification resolves one citation or DOI. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001`.
- **FR-002**: Batch verification verifies a citation list in one call. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002`.
- **FR-003**: Verified papers hand off to the knowledge graph. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003`.
- **FR-004**: A citation auditor agent checks a reference list with the verification tools and stores only on approval. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004`.

## Success Criteria

- **SC-001**: A confirmed citation returns `verified` with DOI and open-access URLs, or `paywalled` without an open-access URL; an unconfirmed citation returns `not_found` naming the providers searched. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001`.
- **SC-002**: One call verifies up to 50 citations, returns one record per item in input order, and links duplicate citations to one canonical record. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002`.
- **SC-003**: Only confirmed papers ingest into the knowledge graph, each carrying its verification provenance; `ingested` is `null` without a reachable engine. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003`.
- **SC-004**: A citation auditor agent checks a reference list with the verification tools and stores only on approval. Rows: `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004`.

## Assumptions

- The provider set and the per-source rate limits stay as `DEFAULT_SOURCE_CONFIGS` declares them.
- The confirmation bar stays the dedup fuzzy threshold: a 0.90 normalized-title Levenshtein ratio with first-author agreement.
- The SDK knowledge-ingest facade stays the write path into the knowledge graph.
- The consuming library verifies lists of about 40 citations per video; the batch cap of 50 covers one list per call.

## Why a new spec

Searched `specs/` of `scholarx` with `git grep -n` for citation, verification, resolve, DOI, dedup, batch, provenance and ingest. Results: `CONN-SCHOLARX-CONNECTOR-CONTENT-R002` owns the citing-papers listing, which returns the papers that cite a given paper; that is the reverse direction of this capability. `CONN-SCHOLARX-API-COVERAGE-R003` owns the ingest job's staging and admission change; it does not own a verification handoff. No spec of this repository owns citation resolution, a verification status, batch verification, or a verification handoff. This spec owns the capability.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001` | plan.md Production caller chain | T-001 | tests/test_citation_verification.py::test_verify_citation_returns_verified_paywalled_and_not_found |
| FR-002 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | plan.md Production caller chain | T-002 | tests/test_citation_verification.py::test_batch_verify_links_duplicates_to_one_record |
| FR-003 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003` | plan.md Production caller chain | T-003 | tests/test_citation_verification.py::test_handoff_ingests_only_verified_papers_with_provenance |
| FR-004 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004` | plan.md Production caller chain | T-004 | tests/test_citation_auditor_prompt.py::test_the_auditor_is_served_and_the_surface_has_no_gap |
