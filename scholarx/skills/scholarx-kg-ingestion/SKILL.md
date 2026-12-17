---
name: scholarx-kg-ingestion
skill_type: skill
description: >-
  Ingest research papers into the knowledge graph via the scholarx MCP server as typed :Paper nodes with sources, categories and authors, plus PDF blobs. Use to persist papers for graph or semantic queries or build a research corpus. Not for plain search (scholarx-paper-search) or PDF download only (scholarx-paper-library).
license: MIT
tags: [scholarx, research, knowledge-graph, ingestion, ontology, mcp]
metadata:
  author: Knuckles-Team
  version: '0.1.0'
---
# ScholarX Knowledge-Graph Ingestion

Scope: Native medulla ingestion of research papers via the scholarx MCP server — fetch papers and push them into the knowledge graph as typed :Paper nodes with their :PaperSource, :ResearchCategory and :Person (author) nodes and links, plus full-text PDFs as :MediaAsset blobs. Use when the agent must persist papers into the KG for later graph/semantic queries or build a research corpus. Do NOT use for plain search/metadata lookups (use scholarx-paper-search) or for downloading PDFs to disk without KG persistence (use scholarx-paper-library).

Push fetched papers natively into the ONE medulla as typed OWL nodes. A
`:Paper` carries its abstract as searchable `text` (the document modality), links
to its `:PaperSource`, `:ResearchCategory` and `:Person` authors, and — once its
PDF is downloaded — to a `:MediaAsset` PDF blob via `:hasFullText`. All writes are
best-effort and no-op cleanly when no engine is reachable.

## When to use
- Persist a search's worth of papers into the KG as typed `:Paper` nodes (`scholarx_ingest_papers`).
- Build a durable, queryable research corpus for later graph/semantic queries.
- Ensure authors/sources/categories are materialized as linked graph nodes.

## When NOT to use
- One-off metadata lookups with no persistence → `scholarx-paper-search`.
- Downloading PDFs to disk without needing KG nodes → `scholarx-paper-library`
  (though it still ingests the PDF blob best-effort).

## Prerequisites & environment
Connect via the `mcp-client` skill against the **`scholarx`** MCP server. Native
ingestion targets a reachable medulla engine (the `GraphComputeEngine`
fast client); with no engine present every ingestion path silently no-ops.

| Variable | Required | Notes |
|----------|----------|-------|
| `NCBI_API_KEY` / `S2_API_KEY` / `OSF_TOKEN` | optional | Raise per-source fetch limits |

## Steps

1. Preview the corpus first by calling `sx_search_search` with the intended `query` and `sources`. Verify the results are the papers you want persisted.
2. Ingest by calling `scholarx_ingest_papers` with `query`, `sources`, `categories` and `max_results`. Verify the response contains an `ingested` value.
3. Check the outcome by reading `ingested`. Verify it reports node and edge counts rather than `null`.
4. Attach full text by calling `sx_storage_download` with `source` and `paper_ids` for chosen papers. Verify the status is completed, which links a `:MediaAsset` via `:hasFullText`.

## Failure recovery

| Failure | Cause | Recovery |
|---------|-------|----------|
| `ingested` is `null` | No medulla engine was reachable, so the tool no-opped | Restore the engine connection, then call `scholarx_ingest_papers` again with the same `query` (ids are stable, so it merges) |
| Zero papers ingested | `query` or `categories` matched nothing | Test the same `query` with `sx_search_search`, broaden it, and re-run ingest |
| Fetch limits hit | Provider rate limits without keys | Set `NCBI_API_KEY`, `S2_API_KEY` or `OSF_TOKEN` and lower `max_results` |

## Tools
| Tool | Purpose |
|------|---------|
| `scholarx_ingest_papers` | Search + push results as typed `:Paper` nodes into the KG |

Search (`sx_search_search`) and download (`sx_storage_download`) **also** ingest
best-effort automatically — this tool is the explicit, parameterized entry point.

### Key parameters
- `query` — search query for the papers to ingest.
- `sources` — comma-separated sources; empty = all.
- `categories` — comma-separated category filters.
- `max_results` — how many papers to fetch and ingest (1–100).

### Ontology written (`https://knuckles-team.github.io/ontology/connector/scholarly-papers`)
- Nodes: `:Paper` (id `scholarx:paper:<id>`), `:PaperSource` (`scholarx:source:<src>`),
  `:ResearchCategory` (`scholarx:category:<cat>`), shared `:Person` (`scholarx:person:<slug>`).
- Links: `:publishedInSource`, `:hasCategory`, `:authoredBy`, `:hasFullText`.

## Recipes
Ingest recent multi-agent papers into the KG:
```
scholarx_ingest_papers query="multi-agent systems" sources="arxiv,semantic_scholar" max_results=30
```
Ingest a category slice for corpus building:
```
scholarx_ingest_papers query="graph neural networks" categories="cs.LG" max_results=50
```

## Gotchas
- Ingestion is idempotent — node ids are content-stable (`scholarx:paper:<id>`),
  so re-ingesting a paper MERGEs rather than duplicates.
- `ingested` is `null` when no engine is reachable — that is a clean no-op, not an error.
- The PDF `:MediaAsset` blob is created only after the paper is downloaded
  (`scholarx-paper-library`); metadata-only ingestion carries the abstract text.

## Citation verification

Verify a citation before persisting it: the verifier resolves each citation
against the configured providers and reports `verified`, `paywalled` or
`not_found` per item (a failed provider is named under `providers_failed`,
never a status). Only confirmed papers may be ingested.

| Tool | Purpose |
|------|---------|
| `sx_verify_citation` | Verify one citation (or bare DOI); returns the resolved paper, DOI and open-access URLs. |
| `sx_verify_citations` | Verify up to 50 citations in one bounded call (concurrency 5). |
| `sx_ingest_verified_citations` | Verify a citation list and ingest only the confirmed papers; `not_found` items never ingest. |
| `scholarx_verify_citation` | Verify one citation (client operation). |
| `scholarx_verify_citations` | Verify a citation list (client operation). |
| `scholarx_ingest_verified_citations` | Verify + ingest confirmed papers (client operation). |

- A citation with no DOI and no resolvable title refuses closed
  (`CITATION_REQUIRED`); a list over the cap refuses (`LIMIT_EXCEEDED`).
- `ingested` is `null` when no engine is reachable — verification results are
  still returned.

## Related
- **Programmatic API:** `scholarx.kg_ingest.ingest_papers` (typed nodes) and
  `scholarx.kg_media.ingest_pdf` (PDF blobs) — the mappers this tool wraps.
- **Search / library:** `scholarx-paper-search`, `scholarx-paper-library`.
