# Scholarx

[Pages](https://knuckles-team.github.io/scholarx/) | [Canopy](https://knuckles-team.github.io/architecture/#repo=scholarx) | [Organization](https://knuckles-team.github.io/)

[![PyPI](https://img.shields.io/pypi/v/scholarx)](https://pypi.org/project/scholarx/) [![License](https://img.shields.io/pypi/l/scholarx)](LICENSE) [![CI](https://github.com/Knuckles-Team/scholarx/actions/workflows/connector.yml/badge.svg)](https://github.com/Knuckles-Team/scholarx/actions/workflows/connector.yml)

Search, read, download and verify research papers from arXiv, PubMed Central, bioRxiv, medRxiv, PsyArXiv, OSF and Semantic Scholar, and keep them in a local library or the knowledge graph.

## What you can ask

- Find recent arXiv papers on multi-agent systems and list their authors.
- Do all the references in this bibliography exist, and which ones are paywalled?
- Download these five arXiv papers into my library and tell me what is already stored.

## Use it through Arbora

```bash
arbora plugin install --harness <harness>
```

`<harness>` is one of `claude-code`, `opencode`, `codex`, `grok`. Then ask your harness to find the tools: `find(intent="Scholarx tools")`. Arbora serves this connector as the fleet server `scholarx`.

If `find` does not list the tools, the connector is not enabled in your Arbora yet. Ask the operator of your Arbora to enable `scholarx`, or start it yourself as below.

Without Arbora, install the package and start the server yourself:

```bash
pip install scholarx
scholarx --transport stdio
```

## Example

Returns up to five matching arXiv papers with title, authors and abstract; nothing is changed.

```python
act(
    op="fleet.call",
    params={
        "server": "scholarx",
        "tool": "sx_search_search",
        "arguments": {"query": "multi-agent systems", "sources": "arxiv", "max_results": 5},
    },
)
```

## Tools by purpose

30 tools; 21 only read and change nothing. The last column names every tool that changes or removes data.

| Purpose | What you can do | Tools that change or remove data |
|---|---|---|
| Search and read papers | Search across the paper sources, read one paper, and list a paper's citing papers, an author's papers or recent papers. | none |
| Sources and categories | See which paper sources are enabled and healthy and which categories each one offers. | none |
| Download and library | Download papers by id or URL, queue slow downloads, follow them and list what is stored locally. | `sx_download_papers`, `sx_download_urls`, `sx_storage_bulk_download`, `sx_storage_download`, `sx_storage_download_url` |
| Verify citations | Check whether a citation or DOI names a real paper and whether it is open access, paywalled or not found. | none |
| Knowledge graph | Write fetched papers, or only the confirmed ones from a citation list, into the knowledge graph. | `sx_ingest_papers`, `sx_ingest_verified_citations` |
| Provider search and saved documents | Search the independent paper providers and save one authorized full document, or get a closed refusal. | `paper_download` |
| Provider feeds | Pull one page at a time from a single provider's feed into the knowledge graph. | none |
| Paper maintenance | Apply an approved maintenance order that withdraws papers from the knowledge graph. | `paper_maintenance_apply` |

## Settings

| Setting | Required | What it does |
|---|---|---|
| `NCBI_API_KEY` | no | Raises the PubMed Central rate limit from 3 to 10 requests a second. |
| `S2_API_KEY` | no | Raises the Semantic Scholar rate limit. |
| `OSF_TOKEN` | no | Token for the OSF and PsyArXiv providers. |

Transport, port, TLS profile and telemetry settings that every connector shares come from the SDK (`SCION_*` and `MCP_*`; see the scion-sdk documentation). Secrets are never written to logs.

## Development

```bash
scripts/bootstrap.sh
uv run pytest
```

Architecture and the full environment-variable reference are in [`docs/`](docs/).

## License

MIT. See [LICENSE](LICENSE).
