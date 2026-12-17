# CONN-SCHOLARX-API-COVERAGE — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-SCHOLARX-API-COVERAGE-R001` | `tests/test_operation_tools.py::test_tools_are_registered_with_hints` | The three tools are listed with the right annotations, return the client results, and the canonical connector-standard API-parity check passes at the repository's measured baseline. |
| T-002 | `CONN-SCHOLARX-API-COVERAGE-R002` | `tests/test_paper_maintenance_tool.py::test_tool_binds_the_scholarx_stream` (planned) | Test: `tests/test_paper_maintenance_tool.py::test_tool_binds_the_scholarx_stream` (L3). A served test applies an order against the scholarx stream and reads the receipt. |
| T-003 | `CONN-SCHOLARX-API-COVERAGE-R003` | `scholarx/kg_ingest.py::ingest_entities` | Test: `tests/test_paper_ingest_admission.py::test_ingest_job_uses_staging_and_admission` (L3). A served test asserts that no claim exists for the excluded paper. |

## Negative and boundary cases

Each proving test above includes the refusal or error case that its row names. A vendor outage or an unauthorised call must return the SDK typed error.

## Quality and release proof

Run `uv run pytest tests` and `pre-commit run --all-files` from the repository root. A planned test is added by the code change that lands the row.

## Adoption of scion-sdk 0.10.0 (`CONN-SCHOLARX-API-COVERAGE-R004`)

| Requirement | Test | Observation |
|---|---|---|
| `CONN-SCHOLARX-API-COVERAGE-R004` | `tests/test_scion_sdk_0_10_imports.py::test_every_scion_sdk_import_resolves_on_the_pinned_release` | Every `scion_sdk` import resolves on the pinned release; a removed path fails the test. |

## Row test entries

- `CONN-SCHOLARX-API-COVERAGE-R005`: `tests/test_scion_sdk_served.py::test_the_installed_scion_sdk_satisfies_every_declared_requirement` — reads every scion-sdk requirement from pyproject.toml, asserts the installed scion-sdk satisfies each, and drives the SDK RefusalError the served refusals ride on.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-SCHOLARX-API-COVERAGE-R005` | n/a: the row reads a manifest and the installed distribution, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: an unsatisfied requirement fails the bound test whole | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-SCHOLARX-API-COVERAGE-R005` (the bound test fails when the installed scion-sdk leaves a declared range) |
