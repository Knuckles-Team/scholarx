# CONN-SCHOLARX-CONNECTOR-CONTENT — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R002` | `tests/test_citing_papers.py::test_sx_search_citations_returns_documented_fields` (planned) | Test: the action returns the documented fields. |
| T-002 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R001` | `tests/test_default_content_surfaces.py::test_default_content_surfaces` | `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. |
| T-003 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R003` | `tests/test_paper_tools_served.py::test_registered_tools_search_and_stream` (planned) | Test: `tests/test_paper_tools_served.py::test_registered_tools_search_and_stream` (L3) calls the three tools through `tools/call` against controlled provider servers. |
| T-004 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R004` | `tests/test_ontology_extends_core.py::test_pack_declares_no_core_term` | The served Turtle declares none of the listed core terms. |
| T-005 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R006` | `tests/test_agent_rows.py` | The prompt `scholarx-operator` has exactly one row and the row names only tools the prompt holds. |
| T-006 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R007` | `tests/test_agent_rows.py` | The prompt `scholarx-research-scout` has exactly one row and the row names only tools the prompt holds. |
| T-007 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R008` | `tests/test_agent_rows.py` | The prompt `scholarx-librarian` has exactly one row and the row names only tools the prompt holds. |
| T-008 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R009` | `tests/test_agent_rows.py` | The prompt `biomimicry_innovation_scan` has exactly one row and the row names only tools the prompt holds. |
| T-009 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R010` | `tests/test_agent_rows.py` | The prompt `scion_sdk_enhancement_scan` has exactly one row and the row names only tools the prompt holds. |
| T-010 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R011` | `tests/test_connector_declaration.py::test_the_declaration_names_only_what_the_connector_serves` | Test: every named tool and parameter is served. |
| T-011 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R012` | `tests/test_first_generation_tools_removed.py` | The served list holds no `scholarx_` tool, every research tool is served as `sx_*`, and no prompt or contract names a removed tool. |
| T-012 | `CONN-SCHOLARX-CONNECTOR-CONTENT-R016` | `tests/test_prompt_approval.py::test_every_prompt_waits_for_approval_on_the_destructive_tools_it_names` | — builds the real server, asserts  every audited tool carries the destructive declaration, every prompt lists the destructive tools it names for approval and states what it changes, and a prompt that drops the approval is refused. |

## Negative and boundary cases

Each proving test above includes the refusal or error case that its row names. A vendor outage or an unauthorised call must return the SDK typed error.

## Quality and release proof

Run `uv run pytest tests` and `pre-commit run --all-files` from the repository root. A planned test is added by the code change that lands the row.

## Row test entries

- `CONN-SCHOLARX-CONNECTOR-CONTENT-R005`: `tests/test_surface_aggregator.py::test_the_served_surface_is_byte_identical` (planned): the served surface reads byte-identical through the declaration module alone and through the aggregator's reachable modules.
- `CONN-SCHOLARX-CONNECTOR-CONTENT-R012`: `tests/test_tool_effects.py::test_every_served_tool_states_read_only_destructive_or_an_effect` — builds the real server and asserts every tool states its effect.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-SCHOLARX-CONNECTOR-CONTENT-R005` | `CONN-SCHOLARX-CONNECTOR-CONTENT-R005` (a malformed aggregator re-export refuses at the reader, naming the module and the line). | `CONN-SCHOLARX-CONNECTOR-CONTENT-R005` (the reader follows the aggregator's in-package imports; without the reachable modules it reads nothing rather than a partial surface). | n/a: the audit reads the package offline and holds no shared state. | n/a: the audit reads every reachable module in one run and reports all gaps at once. | n/a: the read is deterministic over the package content. | n/a: the read sets no limit and walks the package only. | n/a: the audit reads the package and holds no credentials. | n/a: the re-export is a module shape inside the package; a rollback restores the single-module declaration file. |
| `CONN-SCHOLARX-CONNECTOR-CONTENT-R006` | n/a: the declaration is authored code | n/a: it needs only the SDK | n/a: read once at start | n/a: built whole | n/a: deterministic | n/a: bounded | n/a: it gates certification only | n/a: older SDKs never import the module |
| `CONN-SCHOLARX-CONNECTOR-CONTENT-R016` | `CONN-SCHOLARX-CONNECTOR-CONTENT-R016` (a prompt that drops the approval fails the proving test) | n/a: the row changes static prompt text and one declaration; it holds no runtime state | n/a: the declaration and the prompts are read together by the proving test | n/a: reading a declaration is repeatable | n/a: the row sets no limit | `CONN-SCHOLARX-CONNECTOR-CONTENT-R016` (the destructive declaration is what the caller's approval rules read) | n/a: removing the row restores the prior declaration and prompt text |
| `CONN-SCHOLARX-CONNECTOR-CONTENT-R017` | `CONN-SCHOLARX-CONNECTOR-CONTENT-R017` (a served tool that states no effect fails the proving test) | n/a: the row declares a static table; it holds no runtime state | n/a: the row declares a static table; it holds no runtime state | n/a: the declaration and the served tools are read together by the proving test | n/a: reading a declaration is repeatable | n/a: the row sets no limit | `CONN-SCHOLARX-CONNECTOR-CONTENT-R017` (the effect declaration is what the caller's approval rules read) | n/a: removing the row restores the prior declaration |
