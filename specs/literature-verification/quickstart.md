# CONN-SCHOLARX-LITERATURE-VERIFICATION — Quickstart

The shortest path that shows the served behaviour working.

```text
uv run pytest tests/test_citation_verification.py
```

The planned tests start the connector in process, call the served verification tools against controlled providers and a fake ingest transport, and read the verification records. A test marked planned in `test-spec.md` runs once the code change that lands its row adds it.
