# CONN-SCHOLARX-LITERATURE-VERIFICATION — Data model

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Entities

### VerificationStatus (planned, `scholarx/models.py`)

A `StrEnum` classifying one verification outcome.

| Value | Meaning |
|---|---|
| `verified` | A provider confirmed the paper and an open-access URL was found. |
| `paywalled` | A provider confirmed the paper; no open-access URL was found. |
| `not_found` | No provider confirmed the citation; the record names the providers searched. |

### CitationVerification (planned, `scholarx/models.py`)

A Pydantic model holding the result of one verification. It is the wire shape of one result item.

| Field | Type | Meaning |
|---|---|---|
| `input` | `str` | The citation string or DOI exactly as given. |
| `status` | `VerificationStatus` | The verification outcome. |
| `paper` | `Paper \| None` | The confirmed paper; `null` when `not_found`. |
| `doi` | `str \| None` | The confirmed DOI; `null` when `not_found`. |
| `open_access_urls` | `list[str]` | The open-access links found for the confirmed paper; empty when `not_found`. |
| `providers_searched` | `list[str]` | The enabled provider sources queried for this item. |
| `providers_failed` | `list[str]` | The provider queries that errored, each named as its source. |
| `duplicate_of` | `str \| None` | The canonical confirmed paper id when this item's paper merged into another item's record; `null` otherwise. |

### `:Paper` node provenance (planned, `scholarx/kg_ingest.py`)

The handoff writes the existing typed `:Paper` node through `ingest_entities`. The planned `_paper_node` extension adds three properties so the verification record travels with the paper.

| Property | Value |
|---|---|
| `verificationStatus` | `verified` or `paywalled`; a `not_found` item never writes a node. |
| `verifiedAt` | The ISO-8601 date of the verification. |
| `verificationProviders` | The provider sources that confirmed the paper. |

## Relations

- A duplicate verification record links to one canonical record through `duplicate_of`; the dedup engine (`scholarx/deduplication.py::deduplicate_papers`) decides the canonical paper.
- A verified paper links to its `:Paper` node through the handoff write path (`scholarx/kg_ingest.py::ingest_papers`).

## Secret-bearing data

None of the fields above carries credential material. Provider API keys stay in environment variables; the connector model layer never copies them into a record or a node property. A response states no secret-bearing field.
