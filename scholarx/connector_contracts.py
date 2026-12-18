"""Surface contracts: tool use, links, data locations and business roles."""

from scion_sdk.surface_contracts import (
    BusinessRole,
    DataLocation,
    Refusal,
    SurfaceLink,
    ToolStep,
    ToolUseContract,
)

CONTRACTS = (
    ToolUseContract(
        "search-papers",
        (
            ToolStep(
                "sx_enabled_sources",
                result=("sources",),
            ),
            ToolStep(
                "sx_search_search",
                params=("query", "sources", "categories", "max_results", "sort_by", "title", "paper_id"),
                result=("papers", "total_count", "sources_queried", "deduplicated_count"),
                refusals=(Refusal("SOURCE_UNAVAILABLE", "the paper source is disabled or does not answer"),),
            ),
            ToolStep(
                "scholarx_search",
                params=("query",),
                result=("papers", "total_count"),
                refusals=(Refusal("SOURCE_UNAVAILABLE", "the paper source is disabled or does not answer"),),
            ),
        ),
    ),
    ToolUseContract(
        "read-a-paper",
        (
            ToolStep(
                "sx_search_get",
                params=("sources", "paper_id"),
                result=("id", "title", "authors", "abstract", "pdf_url"),
                refusals=(
                    Refusal("PAPER_NOT_FOUND", "no paper has the id in that source"),
                    Refusal("INVALID_SOURCE", "the source is not one of the enabled paper sources"),
                ),
            ),
            ToolStep(
                "scholarx_get_paper",
                params=("source", "paper_id"),
                result=("id", "title", "authors", "abstract"),
                refusals=(
                    Refusal("PAPER_NOT_FOUND", "no paper has the id in that source"),
                    Refusal("INVALID_SOURCE", "the source is not one of the enabled paper sources"),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "find-citing-papers",
        (
            ToolStep(
                "sx_search_citations",
                params=("paper_id", "sources", "max_results"),
                result=("papers", "total_count"),
                refusals=(
                    Refusal("PAPER_ID_REQUIRED", "no paper id was supplied"),
                    Refusal("CITATIONS_UNSUPPORTED", "the source has no citation graph"),
                ),
            ),
            ToolStep(
                "scholarx_get_citing_papers",
                params=("source", "paper_id", "limit"),
                result=("id", "title", "authors"),
                refusals=(Refusal("INVALID_SOURCE", "the source is not configured or has no citation graph"),),
            ),
        ),
    ),
    ToolUseContract(
        "find-papers-by-author",
        (
            ToolStep(
                "sx_search_author",
                params=("author", "max_results"),
                result=("papers", "total_count"),
                refusals=(Refusal("AUTHOR_REQUIRED", "no author name was supplied"),),
            ),
        ),
    ),
    ToolUseContract(
        "track-recent-papers",
        (
            ToolStep(
                "sx_search_recent",
                params=("categories", "days", "sources"),
                result=("papers", "total_count", "sources_queried"),
                refusals=(Refusal("SOURCE_UNAVAILABLE", "the paper source is disabled or does not answer"),),
            ),
            ToolStep(
                "scholarx_get_recent_papers",
                params=("categories", "days", "sources"),
                result=("papers", "total_count"),
                refusals=(Refusal("SOURCE_UNAVAILABLE", "the paper source is disabled or does not answer"),),
            ),
        ),
    ),
    ToolUseContract(
        "explore-sources-and-categories",
        (
            ToolStep(
                "sx_info_sources",
                result=("sources",),
            ),
            ToolStep(
                "sx_info_categories",
                params=("source",),
                result=("categories",),
                refusals=(Refusal("INVALID_SOURCE", "the source is not one of the enabled paper sources"),),
            ),
            ToolStep(
                "scholarx_get_source_status",
                result=("source", "enabled", "status"),
            ),
            ToolStep(
                "scholarx_list_categories",
                params=("source",),
                result=("categories",),
                refusals=(Refusal("INVALID_SOURCE", "the source is not one of the enabled paper sources"),),
            ),
            ToolStep(
                "scholarx_enabled_sources",
                result=("sources",),
            ),
        ),
    ),
    ToolUseContract(
        "download-papers",
        (
            ToolStep(
                "sx_storage_download",
                params=("source", "paper_ids"),
                result=("status", "local_path", "paper_id"),
                refusals=(
                    Refusal("PAPER_NOT_FOUND", "no paper has the id in that source"),
                    Refusal("INVALID_SOURCE", "the source is not one of the enabled paper sources"),
                    Refusal("LIMIT_EXCEEDED", "the id list or input exceeds the documented bound"),
                ),
            ),
            ToolStep(
                "sx_storage_download_url",
                params=("paper_ids",),
                result=("results",),
                refusals=(
                    Refusal("LIMIT_EXCEEDED", "the id list or input exceeds the documented bound"),
                    Refusal("INVALID_ARXIV_ID", "the identifier is not an arXiv id or URL"),
                ),
            ),
            ToolStep(
                "sx_download_papers",
                params=("source", "paper_ids", "concurrency"),
                result=("results",),
                refusals=(
                    Refusal("INVALID_SOURCE", "the source is not one of the enabled paper sources"),
                    Refusal("LIMIT_EXCEEDED", "the id list or input exceeds the documented bound"),
                ),
            ),
            ToolStep(
                "sx_download_urls",
                params=("paper_ids", "concurrency"),
                result=("results",),
                refusals=(Refusal("LIMIT_EXCEEDED", "the id list or input exceeds the documented bound"),),
            ),
            ToolStep(
                "scholarx_download_paper",
                params=("paper",),
                result=("local_path",),
                refusals=(Refusal("SOURCE_UNAVAILABLE", "the paper source is disabled or does not answer"),),
            ),
            ToolStep(
                "scholarx_download_papers",
                params=("papers", "concurrency"),
                result=("results",),
                refusals=(Refusal("SOURCE_UNAVAILABLE", "the paper source is disabled or does not answer"),),
            ),
            ToolStep(
                "scholarx_download_urls",
                params=("raw_ids", "concurrency"),
                result=("results",),
                refusals=(Refusal("LIMIT_EXCEEDED", "the id list or input exceeds the documented bound"),),
            ),
        ),
    ),
    ToolUseContract(
        "queue-background-downloads",
        (
            ToolStep(
                "sx_storage_bulk_download",
                params=("source", "paper_ids"),
                result=("results", "job_id"),
                refusals=(
                    Refusal("INVALID_SOURCE", "the source is not one of the enabled paper sources"),
                    Refusal("LIMIT_EXCEEDED", "the id list or input exceeds the documented bound"),
                ),
            ),
            ToolStep(
                "scholarx_queue_download",
                params=("paper",),
                result=("job_id",),
            ),
            ToolStep(
                "sx_storage_status",
                params=("job_id",),
                result=("status",),
                refusals=(Refusal("JOB_NOT_FOUND", "no queued job has the id"),),
            ),
            ToolStep(
                "scholarx_get_download_status",
                params=("job_id",),
                result=("status",),
                refusals=(Refusal("JOB_NOT_FOUND", "no queued job has the id"),),
            ),
            ToolStep(
                "sx_storage_queue",
                result=("downloads",),
            ),
            ToolStep(
                "scholarx_get_queue_status",
                result=("downloads",),
            ),
        ),
    ),
    ToolUseContract(
        "review-stored-papers",
        (
            ToolStep(
                "sx_storage_stored",
                result=("papers", "stats"),
            ),
        ),
    ),
    ToolUseContract(
        "ingest-papers-to-graph",
        (
            ToolStep(
                "scholarx_ingest_papers",
                params=("query", "sources", "categories", "max_results", "platform_goals"),
                result=("fetched", "ingested"),
                refusals=(Refusal("NO_ENGINE", "no knowledge-graph engine is reachable, ingested is null"),),
            ),
        ),
    ),
    ToolUseContract(
        "verify-citations",
        (
            ToolStep(
                "sx_verify_citation",
                params=("citation",),
                result=(
                    "input",
                    "status",
                    "paper",
                    "doi",
                    "open_access_urls",
                    "providers_searched",
                    "providers_failed",
                ),
                refusals=(Refusal("CITATION_REQUIRED", "no citation or DOI was supplied"),),
            ),
            ToolStep(
                "scholarx_verify_citation",
                params=("citation",),
                result=(
                    "input",
                    "status",
                    "paper",
                    "doi",
                    "open_access_urls",
                    "providers_searched",
                    "providers_failed",
                ),
                refusals=(Refusal("CITATION_REQUIRED", "no citation or DOI was supplied"),),
            ),
            ToolStep(
                "sx_verify_citations",
                params=("citations",),
                result=("records",),
                refusals=(Refusal("LIMIT_EXCEEDED", "the citation list exceeds the documented cap of 50 items"),),
            ),
            ToolStep(
                "scholarx_verify_citations",
                params=("citations",),
                result=("records",),
                refusals=(Refusal("LIMIT_EXCEEDED", "the citation list exceeds the documented cap of 50 items"),),
            ),
            ToolStep(
                "sx_ingest_verified_citations",
                params=("citations",),
                result=("records", "ingested"),
                refusals=(
                    Refusal("LIMIT_EXCEEDED", "the citation list exceeds the documented cap of 50 items"),
                    Refusal("NO_ENGINE", "no knowledge-graph engine is reachable, ingested is null"),
                ),
            ),
            ToolStep(
                "scholarx_ingest_verified_citations",
                params=("citations",),
                result=("records", "ingested"),
                refusals=(
                    Refusal("LIMIT_EXCEEDED", "the citation list exceeds the documented cap of 50 items"),
                    Refusal("NO_ENGINE", "no knowledge-graph engine is reachable, ingested is null"),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "serve-sdk-paper-tools",
        (
            ToolStep(
                "paper_search",
                params=("query",),
                result=("records", "reports", "completeness"),
            ),
            ToolStep(
                "paper_download",
                params=("request",),
                result=("receipt", "reason"),
                refusals=(
                    Refusal("unauthorized", "the host did not admit this request context, tenant or offer"),
                    Refusal(
                        "egress_denied", "the offer's origin is outside the connector's declared document allow-list"
                    ),
                ),
            ),
            ToolStep(
                "paper_maintenance_apply",
                params=("order",),
                result=("receipt", "reason"),
                refusals=(
                    Refusal("STALE_REVISION", "the order's expected revision is not the accepted one"),
                    Refusal("ORDER_EXPIRED", "the order's validity window has passed"),
                    Refusal("OVER_CEILING", "the order exceeds the documented ceiling"),
                    Refusal("AUTHORIZATION_MISSING", "the order carries no authorization"),
                    Refusal("SINK_UNAVAILABLE", "the connector's engine sink is not reachable"),
                ),
            ),
            ToolStep(
                "paper_stream_arxiv",
                result=("records", "next", "checkpoint"),
                refusals=(
                    Refusal("PROVIDER_PAGE_REFUSED", "the provider page was refused; the stream does not advance"),
                ),
            ),
            ToolStep(
                "paper_stream_pmc",
                result=("records", "next", "checkpoint"),
                refusals=(
                    Refusal("PROVIDER_PAGE_REFUSED", "the provider page was refused; the stream does not advance"),
                ),
            ),
            ToolStep(
                "paper_stream_biorxiv",
                result=("records", "next", "checkpoint"),
                refusals=(
                    Refusal("PROVIDER_PAGE_REFUSED", "the provider page was refused; the stream does not advance"),
                ),
            ),
            ToolStep(
                "paper_stream_medrxiv",
                result=("records", "next", "checkpoint"),
                refusals=(
                    Refusal("PROVIDER_PAGE_REFUSED", "the provider page was refused; the stream does not advance"),
                ),
            ),
            ToolStep(
                "paper_stream_psyarxiv",
                result=("records", "next", "checkpoint"),
                refusals=(
                    Refusal("PROVIDER_PAGE_REFUSED", "the provider page was refused; the stream does not advance"),
                ),
            ),
            ToolStep(
                "paper_stream_osf",
                result=("records", "next", "checkpoint"),
                refusals=(
                    Refusal("PROVIDER_PAGE_REFUSED", "the provider page was refused; the stream does not advance"),
                ),
            ),
            ToolStep(
                "paper_stream_semantic_scholar",
                result=("records", "next", "checkpoint"),
                refusals=(
                    Refusal("PROVIDER_PAGE_REFUSED", "the provider page was refused; the stream does not advance"),
                ),
            ),
        ),
    ),
)

LINKS = (
    SurfaceLink(
        "search-papers",
        tools=("sx_enabled_sources", "sx_search_search", "scholarx_search"),
        prompts=(
            "scholarx-operator",
            "scholarx-research-scout",
            "scion_sdk_enhancement_scan",
            "biomimicry_innovation_scan",
        ),
        skills=("scholarx-paper-search",),
    ),
    SurfaceLink(
        "read-a-paper",
        tools=("sx_search_get", "scholarx_get_paper"),
        prompts=("scholarx-operator", "scholarx-research-scout"),
        skills=("scholarx-paper-search",),
    ),
    SurfaceLink(
        "find-citing-papers",
        tools=("sx_search_citations", "scholarx_get_citing_papers"),
        prompts=("scholarx-operator", "scholarx-research-scout"),
        skills=("scholarx-paper-search",),
    ),
    SurfaceLink(
        "find-papers-by-author",
        tools=("sx_search_author",),
        prompts=("scholarx-operator", "scholarx-research-scout"),
        skills=("scholarx-paper-search",),
    ),
    SurfaceLink(
        "track-recent-papers",
        tools=("sx_search_recent", "scholarx_get_recent_papers"),
        prompts=("scholarx-operator", "scholarx-research-scout", "scion_sdk_enhancement_scan"),
        skills=("scholarx-paper-search",),
    ),
    SurfaceLink(
        "explore-sources-and-categories",
        tools=(
            "sx_info_sources",
            "sx_info_categories",
            "scholarx_get_source_status",
            "scholarx_list_categories",
            "scholarx_enabled_sources",
        ),
        prompts=("scholarx-operator", "scholarx-research-scout"),
        skills=("scholarx-paper-search",),
    ),
    SurfaceLink(
        "download-papers",
        tools=(
            "sx_storage_download",
            "sx_storage_download_url",
            "sx_download_papers",
            "sx_download_urls",
            "scholarx_download_paper",
            "scholarx_download_papers",
            "scholarx_download_urls",
        ),
        prompts=("scholarx-operator", "scholarx-librarian"),
        skills=("scholarx-paper-library",),
    ),
    SurfaceLink(
        "queue-background-downloads",
        tools=(
            "sx_storage_bulk_download",
            "scholarx_queue_download",
            "sx_storage_status",
            "scholarx_get_download_status",
            "sx_storage_queue",
            "scholarx_get_queue_status",
        ),
        prompts=("scholarx-operator", "scholarx-librarian"),
        skills=("scholarx-paper-library",),
    ),
    SurfaceLink(
        "review-stored-papers",
        tools=("sx_storage_stored",),
        prompts=("scholarx-operator", "scholarx-librarian"),
        skills=("scholarx-paper-library",),
    ),
    SurfaceLink(
        "ingest-papers-to-graph",
        tools=("scholarx_ingest_papers",),
        prompts=("scholarx-operator", "scholarx-librarian"),
        skills=("scholarx-kg-ingestion",),
    ),
    SurfaceLink(
        "verify-citations",
        tools=(
            "sx_verify_citation",
            "sx_verify_citations",
            "sx_ingest_verified_citations",
            "scholarx_verify_citation",
            "scholarx_verify_citations",
            "scholarx_ingest_verified_citations",
        ),
        prompts=("scholarx-operator", "scholarx-librarian", "scholarx-citation-auditor"),
        skills=("scholarx-kg-ingestion",),
    ),
    SurfaceLink(
        "serve-sdk-paper-tools",
        tools=(
            "paper_search",
            "paper_download",
            "paper_maintenance_apply",
            "paper_stream_arxiv",
            "paper_stream_pmc",
            "paper_stream_biorxiv",
            "paper_stream_medrxiv",
            "paper_stream_psyarxiv",
            "paper_stream_osf",
            "paper_stream_semantic_scholar",
        ),
        prompts=("scholarx-operator", "scholarx-librarian"),
        skills=("scholarx-paper-search",),
    ),
    SurfaceLink(
        "scholarx-operations",
        tools=("sx_search_search", "sx_storage_download", "scholarx_search"),
        skills=("scholarx-operations",),
    ),
)

LOCATIONS = (
    DataLocation(
        "scholarx-paper-sources",
        ("Paper", "PaperSource", "ResearchCategory"),
        "SCHOLARX_SOURCES",
        "sx_search_search",
        route_param="sources",
        federation_key="paper_id",
    ),
    DataLocation(
        "scholarx-paper-store",
        ("Paper",),
        "SCHOLARX_OUTPUT_DIR",
        "sx_storage_stored",
        federation_key="paper_id",
    ),
)

ROLES = (
    BusinessRole(
        "research-scout",
        tasks=(
            "search-papers",
            "read-a-paper",
            "find-papers-by-author",
            "find-citing-papers",
            "track-recent-papers",
            "explore-sources-and-categories",
        ),
    ),
    BusinessRole("citation-auditor", tasks=("verify-citations", "read-a-paper")),
    BusinessRole("enhancement-analyst", tasks=("search-papers", "track-recent-papers")),
    BusinessRole("biomimicry-analyst", tasks=("search-papers",)),
    BusinessRole(
        "librarian",
        tasks=("download-papers", "queue-background-downloads", "review-stored-papers", "ingest-papers-to-graph"),
    ),
)

#: What each hand-written tool does: read, write (adds or edits, recoverable) or destructive
#: (overwrites, deletes, sends, runs code or changes access); served as the tool's annotations.
EFFECTS = {
    "scholarx_queue_download": "write",
    "paper_download": "write",
    "scholarx_ingest_papers": "write",
    "sx_ingest_verified_citations": "destructive",
    "sx_storage_bulk_download": "write",
    "sx_storage_download": "write",
    "sx_storage_download_url": "write",
}
