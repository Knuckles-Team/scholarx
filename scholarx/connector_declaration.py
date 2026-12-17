"""What Scholarx provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
The ``PROFILE`` block is what the README and the connector page are rendered from.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    CapabilityClaim,
    ConnectorDeclaration,
)
from scion_sdk.manifest.connector_profile import (
    ConnectorProfile,
    ProfileExample,
    ProfilePurpose,
    ProfileSetting,
)

PROFILE = ConnectorProfile(
    sentence=(
        "Search, read, download and verify research papers from arXiv, PubMed Central, bioRxiv, "
        "medRxiv, PsyArXiv, OSF and Semantic Scholar, and keep them in a local library or the knowledge graph."
    ),
    asks=(
        "Find recent arXiv papers on multi-agent systems and list their authors.",
        "Do all the references in this bibliography exist, and which ones are paywalled?",
        "Download these five arXiv papers into my library and tell me what is already stored.",
    ),
    example=ProfileExample(
        tool="sx_search_search",
        arguments={"query": "multi-agent systems", "sources": "arxiv", "max_results": 5},
        text="Returns up to five matching arXiv papers with title, authors and abstract; nothing is changed.",
    ),
    purposes=(
        ProfilePurpose(
            purpose="Search and read papers",
            can_do="Search across the paper sources, read one paper, and list a paper's citing papers, an author's papers or recent papers.",
            tools=("sx_search_*",),
        ),
        ProfilePurpose(
            purpose="Sources and categories",
            can_do="See which paper sources are enabled and healthy and which categories each one offers.",
            tools=("sx_info_*", "sx_enabled_sources"),
        ),
        ProfilePurpose(
            purpose="Download and library",
            can_do="Download papers by id or URL, queue slow downloads, follow them and list what is stored locally.",
            tools=("sx_storage_*", "sx_download_*"),
        ),
        ProfilePurpose(
            purpose="Verify citations",
            can_do="Check whether a citation or DOI names a real paper and whether it is open access, paywalled or not found.",
            tools=("sx_verify_*",),
        ),
        ProfilePurpose(
            purpose="Knowledge graph",
            can_do="Write fetched papers, or only the confirmed ones from a citation list, into the knowledge graph.",
            tools=("sx_ingest_*",),
        ),
        ProfilePurpose(
            purpose="Provider search and saved documents",
            can_do="Search the independent paper providers and save one authorized full document, or get a closed refusal.",
            tools=("paper_search", "paper_download"),
        ),
        ProfilePurpose(
            purpose="Provider feeds",
            can_do="Pull one page at a time from a single provider's feed into the knowledge graph.",
            tools=("paper_stream_*",),
        ),
        ProfilePurpose(
            purpose="Paper maintenance",
            can_do="Apply an approved maintenance order that withdraws papers from the knowledge graph.",
            tools=("paper_maintenance_apply",),
        ),
    ),
    settings=(
        ProfileSetting(
            name="NCBI_API_KEY",
            required=False,
            meaning="Raises the PubMed Central rate limit from 3 to 10 requests a second.",
            example="your-ncbi-api-key",
        ),
        ProfileSetting(
            name="S2_API_KEY",
            required=False,
            meaning="Raises the Semantic Scholar rate limit.",
            example="your-semantic-scholar-key",
        ),
        ProfileSetting(
            name="OSF_TOKEN",
            required=False,
            meaning="Token for the OSF and PsyArXiv providers.",
            example="your-osf-token",
        ),
    ),
)

DECLARATION = ConnectorDeclaration(
    title="Scholarx",
    capabilities=(
        CapabilityClaim(id="papers", tool="paper_search"),
    ),
    profile=PROFILE,
)
