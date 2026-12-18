# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.3.10] - 2026-12-03

### Changed
- Require scion-sdk 0.14.1. The server starts under the SDK's served-security profile and its owner-approval check.

## [2.3.8] - 2026-10-30

### Changed
- Require `scion-sdk>=0.6.4,<0.7.0`; `uv.lock` relocked.

## [2.3.6] - 2026-10-26

### Changed

- Adopted the central connector hooks, rendered container workflow, and
  spec-delivery Pages dashboard.

## [Unreleased]

### Changed
- Breaking: 14 tools of the previous release are no longer served (the scholarx_* tools derived from the client methods are served once, as sx_*). They are listed under `[tool.pipelines] retired-tools` with their successors.

### Added
- **Background Download Queue** — `queue_download()`, `get_download_status()`, and `get_queue_status()` methods on `ScholarXClient` for non-blocking paper downloads. New module: `queue.py`.
- **MCP Download Management** — `download_status` and `list_downloads` MCP tools for monitoring queued background downloads.
- **Docker Reorganization** — Moved `Dockerfile`, `compose.yml`, and `debug.Dockerfile` into `docker/` subdirectory. Added `mcp.compose.yml` for MCP-specific container orchestration.
- **Pre-commit Configuration** — Added `.pre-commit-config.yaml` for automated code quality checks.

### Changed
- **`bulk_download_papers`** — Refactored from synchronous to queue-based background downloading. Returns `job_id` references instead of blocking until completion.
- **MCP Server Cleanup** — Removed `scanner` tool group (`scan_daily`, `score_papers`) and `DEFAULT_SCANNERTOOL` environment variable. Relevance scoring is now handled by the `research-scanner` universal skill.
- **`api_client.py`** — Expanded with queue management methods and updated `download_paper` docstring for clarity.

### Removed
- **`scanner.py`** — Removed the monolithic `RelevanceScanner` module. Feature replaced by the agentic `research-scanner` skill workflow using `dynamic_scorer.py`.
- **`SCANNERTOOL` toggle** — Removed the `SCANNERTOOL` environment variable and `register_scanner_tools` from MCP server initialization.

### Fixed
- **`sx_storage` download** — Bound the inline fetch (60s); on timeout the job is
  handed to the existing background download queue and its `job_id` is returned
  to poll via `action='status'`. Prevents a slow/large source from exceeding the
  MCP child-call timeout and wedging every subsequent (serialized) call. Fast
  downloads still return the local path inline.
- **`paper_storage.py`** — Minor fix to storage path handling.

## [1.8.0] - 2026-04-30

### Added
- Initial release with 7-source paper search, 3-tier deduplication, and KG integration.
