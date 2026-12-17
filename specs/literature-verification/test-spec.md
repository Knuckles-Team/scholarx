# CONN-SCHOLARX-LITERATURE-VERIFICATION — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001` | `tests/test_citation_verification.py::test_verify_citation_returns_verified_paywalled_and_not_found` (planned) | A served test calls `sx_verify_citation` against controlled providers: a confirmed paper with an open-access link returns `verified` with DOI and open-access URLs; a confirmed paper without one returns `paywalled`; an unconfirmed citation returns `not_found` naming the providers searched. |
| T-002 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | `tests/test_citation_verification.py::test_batch_verify_links_duplicates_to_one_record` (planned) | A served test calls `sx_verify_citations` with a list holding one paper twice: every item returns its own status, the duplicate item carries `duplicate_of` naming the canonical confirmed paper id, and an over-cap list refuses with `LIMIT_EXCEEDED`. |
| T-003 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003` | `tests/test_citation_verification.py::test_handoff_ingests_only_verified_papers_with_provenance` (planned) | A served test calls `sx_ingest_verified_citations` with a fake ingest transport: no `not_found` item ingests, each ingested `:Paper` node carries its verification provenance, and `ingested` is `null` when no engine is reachable. |
| T-004 | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004` | `tests/test_citation_auditor_prompt.py::test_the_auditor_is_served_and_the_surface_has_no_gap` | The served surface has no finding, every tool the prompt names is served and used by a contract, storing needs an explicit yes and never takes a not_found line, and a prompt naming an unserved tool is refused. |

## Negative and boundary cases

Each proving test above includes the refusal or error case that its row names. An empty single citation refuses with `CITATION_REQUIRED`; an empty batch list returns empty results and makes no provider call. A provider error never raises: the record names the failed provider under `providers_failed` and the batch continues. An engine outage returns `ingested: null`.

## Quality and release proof

Run `uv run pytest tests` and `pre-commit run --all-files` from the repository root. A planned test is added by the code change that lands the row.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001` | n/a: the row reuses the provider client `ScholarXClient` already configures | n/a: one item fans out under the client's existing gather | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001` | n/a: a read recomputes the same status | n/a: each provider call obeys the shared 30-second timeout | n/a: the read-only tool carries no credential into the record | n/a: no stored state; removing the tool restores the prior surface |
| `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R001` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | n/a: a read recomputes the same records | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | n/a: the read-only tool carries no credential into the records | n/a: no stored state; removing the tool restores the prior surface |
| `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | n/a: one change set submits after verification completes | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003` | n/a: node ids derive from the paper id; a repeat submits the same nodes | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R003` | n/a: the write path is the SDK ingest facade under the connector contract | n/a: no stored state; the provenance fields are additive node properties |
| `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004` | n/a: the prompt is static data and runs nothing itself | n/a: the prompt holds no state; one batch runs at a time by its own rule | n/a: a repeated store of the same papers submits the same nodes (R003) | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R002` | `CONN-SCHOLARX-LITERATURE-VERIFICATION-R004` | n/a: removing the prompt and the role restores the prior surface |
