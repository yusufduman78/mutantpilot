"""Serve the bundled MutantPilot workspace on the loopback interface."""

import argparse
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
VERSION = "1"
ENTRY = "demo/index.html"
WORKSPACE_ENTRY = "demo/workspace.html"
SERVABLE_DIRECTORIES = ("demo", "docs", "results")
REQUIRED_ASSETS = (
    ENTRY,
    "demo/app.js",
    "demo/data.js",
    "demo/history.html",
    "demo/history.js",
    "demo/history-ui.js",
    "demo/scenarios/catalog.js",
    "demo/scenarios/fold-1-budget-10/history-a-10-percent.csv",
    "demo/scenarios/fold-1-budget-10/history-b-100-percent.csv",
    "demo/scenarios/fold-2-budget-25/history-a-10-percent.csv",
    "demo/scenarios/fold-2-budget-25/history-b-100-percent.csv",
    "demo/study.js",
    "demo/styles.css",
    "docs/course-report.md",
    "results/gfp_rank_plot_inputs.csv",
)
WORKSPACE_ASSETS = (
    WORKSPACE_ENTRY,
    "demo/audit.html",
    "demo/reporter-panel.html",
    "demo/reporter-source-tables.html",
    "demo/reporter-tape-av-gfp.html",
    "demo/reporter-combingym-eqfp611.html",
    "demo/audit.css",
    "demo/audit-ui.js",
    "demo/audit-guide.js",
    "demo/audit-catalog.js",
    "results/benchmark_catalog.json",
    "results/benchmark_extract.csv",
    "docs/research/2026-12-14-benchmark-audit-landscape.md",
    "demo/report-preview.js",
    "demo/report-integrity.js",
    "demo/verify-report.js",
    "demo/workspace-state.js",
    "demo/benchmark.html",
    "demo/benchmark.js",
    "demo/explorer.html",
    "demo/explorer.js",
    "demo/explorer-data.js",
    "demo/explorer-sources.js",
    "demo/explorer-coverage.js",
    "demo/explorer.css",
    "demo/library.html",
    "demo/study-library.js",
    "demo/library-controls.js",
    "demo/library-ui.js",
    "demo/report-export.js",
    "demo/report-download.js",
    "demo/disagreement.html",
    "demo/disagreement.css",
    "demo/disagreement-data.js",
    "demo/disagreement-logic.js",
    "demo/disagreement-ui.js",
    "demo/metric-conflict-data.js",
    "demo/metric-conflict-logic.js",
    "demo/metric-conflict-ui.js",
    "demo/generalization.css",
    "demo/generalization-data.js",
    "demo/generalization-logic.js",
    "demo/generalization-ui.js",
    "demo/evaluate.html",
    "demo/evaluate.css",
    "demo/evaluate-data.js",
    "demo/evaluate-logic.js",
    "demo/evaluate-report.js",
    "demo/evaluate-ui.js",
    "docs/decisions/bounded-reporter-evaluation.md",
    "docs/decisions/gfp-reporter-assay.md",
    "docs/research/2026-12-02-gfp-measured-baselines.md",
    "docs/research/2026-12-03-cgregfp-second-assay.md",
    "docs/research/2026-12-06-gfp-sequence-feature-baseline.md",
    "docs/research/2026-12-13-metric-direction-conflicts.md",
    "docs/research/2026-12-13-generalization-evidence.md",
    "docs/research/2026-12-14-gfp-published-landscape.md",
    "results/gfp_archived_sensitivity.json",
    "results/gfp_combiner_audit.json",
    "results/gfp_published_panel_summary.csv",
    "results/gfp_rank_comparison.png",
    "results/gfp_rank_vs_recovery.csv",
    "results/gfp_rank_vs_recovery.png",
    "results/proteingym_gfp_published_scores.csv",
)


def check_assets(root):
    """Select the checkout's entry page and verify its bundled inputs."""
    entry = ENTRY
    required = list(REQUIRED_ASSETS)
    if (root / WORKSPACE_ENTRY).exists():
        entry = WORKSPACE_ENTRY
        required.extend(WORKSPACE_ASSETS)
    if (root / "scripts/run_avgfp_study.py").is_file():
        required.append("scripts/templates/avgfp-study.html")

    missing = []
    for filename in required:
        path = root / filename
        if not path.is_file() or path.stat().st_size == 0:
            missing.append(filename)
    if missing:
        names = ", ".join(missing)
        raise ValueError(f"Missing or empty bundled files: {names}. Restore them from the checkout.")
    return entry, len(required)


def checkout_revision(root):
    """Use the source revision when Git metadata is available."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True, timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    return result.stdout.strip()


class WorkspaceHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, entry, directory, **kwargs):
        self.entry = entry
        self.public_directories = tuple(Path(directory) / name for name in SERVABLE_DIRECTORIES)
        super().__init__(*args, directory=directory, **kwargs)

    def send_head(self):
        if urlsplit(self.path).path in ("/", "/demo/"):
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", f"/{self.entry}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None

        path = Path(self.translate_path(self.path)).resolve()
        if not path.is_file() or not any(
            path.is_relative_to(directory) for directory in self.public_directories
        ):
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        return super().send_head()


class WorkspaceServer(ThreadingHTTPServer):
    allow_reuse_address = sys.platform != "win32"


def make_server(root, port, entry):
    handler = partial(WorkspaceHandler, entry=entry, directory=str(root.resolve()))
    return WorkspaceServer((HOST, port), handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the checkout and exit.")
    parser.add_argument("--port", type=int, default=8000, help="Loopback port. Use 0 for an available port.")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    try:
        entry, asset_count = check_assets(ROOT)
    except (OSError, ValueError) as error:
        parser.exit(1, f"MutantPilot setup error: {error}\n")

    print(
        f"MutantPilot launcher {VERSION}, checkout {checkout_revision(ROOT)}, "
        f"Python {sys.version.split()[0]}",
        flush=True,
    )
    print(f"Checked {asset_count} bundled files. Entry page: {entry}.", flush=True)
    if args.check:
        return

    try:
        server = make_server(ROOT, args.port, entry)
    except OSError as error:
        parser.exit(
            1, f"Could not listen on {HOST}:{args.port} ({error}). "
            "Close the program using that port or rerun with --port 0.\n",
        )

    with server:
        print(f"Open http://{HOST}:{server.server_port}/ in your browser.", flush=True)
        print("Press Ctrl+C to stop the server.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nMutantPilot stopped.", flush=True)


if __name__ == "__main__":
    main()
