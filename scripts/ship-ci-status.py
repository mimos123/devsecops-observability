#!/usr/bin/env python3
"""Expose the latest main-branch SAST/DAST GitHub Actions job results to Grafana.

Runs only on the trusted WSL host using its existing GitHub CLI login.
No tokens, GitHub credentials, external webhooks, or Prometheus endpoints
are stored in source control. Writes an atomic Node Exporter textfile.
"""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

REPO = "mimos123/devsecops-observability"
WORKFLOW = "security.yml"
OUTPUT = Path(__file__).resolve().parents[1] / "monitoring/docker-stats/data/ci-status.prom"
CHECKS = {"sast": "Semgrep SAST", "dast": "ZAP Passive Baseline"}
POLL_INTERVAL_SECONDS = 60

# Stable numeric states for Grafana value mappings.
FAILED = 0
PASSED = 1
RUNNING = 2
QUEUED = 3
OTHER = 4


def github_api(path: str) -> dict:
    """Query a fixed GitHub repository using gh's existing local authentication."""
    result = subprocess.run(
        ["gh", "api", "-H", "Accept: application/vnd.github+json", path],
        check=True,
        capture_output=True,
        text=True,
        timeout=20,
    )
    data = json.loads(result.stdout)
    if not isinstance(data, dict):
        raise ValueError("Unexpected GitHub response type")
    return data


def interpret_job(job: dict | None, run_status: str) -> int:
    """Return an explicit state, keeping skipped/cancelled distinct from failure."""
    if job is None:
        return QUEUED if run_status != "completed" else OTHER
    status = job.get("status")
    if status in ("in_progress",):
        return RUNNING
    if status in ("queued", "waiting", "pending", "requested"):
        return QUEUED
    if status != "completed":
        return OTHER

    conclusion = job.get("conclusion")
    if conclusion == "success":
        return PASSED
    if conclusion in ("failure", "timed_out", "action_required", "startup_failure"):
        return FAILED
    return OTHER  # cancelled, skipped, neutral, unknown


def collect_status() -> tuple[int, float, dict[str, int]]:
    """Read the newest workflow run on main and its latest-attempt jobs."""
    runs = github_api(
        f"repos/{REPO}/actions/workflows/{WORKFLOW}/runs?branch=main&per_page=1"
    )
    matches = runs.get("workflow_runs")
    if not isinstance(matches, list) or not matches:
        raise ValueError("No main-branch workflow runs available")

    run = matches[0]
    if run.get("head_branch") != "main":
        raise ValueError("GitHub returned an unexpected branch")
    run_id = int(run["id"])
    if run_id <= 0:
        raise ValueError("Invalid GitHub Actions run ID")

    job_response = github_api(f"repos/{REPO}/actions/runs/{run_id}/jobs?per_page=100")
    jobs = job_response.get("jobs")
    if not isinstance(jobs, list):
        raise ValueError("No jobs array in GitHub Actions response")

    known_jobs = {job.get("name"): job for job in jobs if isinstance(job, dict)}
    results = {
        key: interpret_job(known_jobs.get(name), run.get("status", ""))
        for key, name in CHECKS.items()
    }

    # Capture the workflow's actual execution timestamp (not the poll timestamp).
    date_string = run.get("run_started_at") or run.get("created_at")
    if not isinstance(date_string, str):
        raise ValueError("Missing workflow timestamp")
    run_time = datetime.fromisoformat(date_string.replace("Z", "+00:00")).timestamp()
    return run_id, run_time, results


def render_metrics(
    run_id: int, run_timestamp: float, results: dict[str, int], poll_timestamp: float
) -> str:
    lines = [
        "# HELP devsecops_ci_job_status Latest main-branch GitHub Actions job state (0=failed,1=passed,2=running,3=queued,4=other).",
        "# TYPE devsecops_ci_job_status gauge",
    ]
    for check in CHECKS:
        if check not in results or results[check] not in (0, 1, 2, 3, 4):
            raise ValueError(f"Invalid {check} job status")
        lines.append(f'devsecops_ci_job_status{{check="{check}"}} {results[check]}')
    lines.extend([
        "# HELP devsecops_ci_workflow_run_id Numeric ID of latest GitHub Actions workflow on main.",
        "# TYPE devsecops_ci_workflow_run_id gauge",
        f"devsecops_ci_workflow_run_id {run_id}",
        "# HELP devsecops_ci_workflow_run_timestamp_seconds Unix start time of the latest main-branch workflow run.",
        "# TYPE devsecops_ci_workflow_run_timestamp_seconds gauge",
        f"devsecops_ci_workflow_run_timestamp_seconds {run_timestamp:.3f}",
        "# HELP devsecops_ci_collector_last_poll_timestamp_seconds Unix time of last successful GitHub API poll.",
        "# TYPE devsecops_ci_collector_last_poll_timestamp_seconds gauge",
        f"devsecops_ci_collector_last_poll_timestamp_seconds {poll_timestamp:.3f}",
    ])
    return "\n".join(lines) + "\n"


def write_atomic(content: str) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        prefix=".ci-status-", suffix=".tmp", dir=OUTPUT.parent
    )
    try:
        os.fchmod(descriptor, 0o644)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, OUTPUT)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def collect_once() -> tuple[int, dict[str, int]]:
    run_id, run_time, values = collect_status()
    write_atomic(render_metrics(run_id, run_time, values, time.time()))
    return run_id, values


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor SAST and DAST GitHub Actions status")
    parser.add_argument("--once", action="store_true", help="Poll GitHub once and exit")
    args = parser.parse_args()

    while True:
        try:
            run_id, values = collect_once()
            if args.once:
                print(f"GitHub Actions run {run_id}: {values}")
        except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError) as error:
            # Don't log gh CLI response bodies; authentication failures should not
            # accidentally expose headers, tokens or API payloads in the journal.
            print(f"CI status collection failed ({type(error).__name__}). Check gh auth status and repo access.", file=sys.stderr, flush=True)
            if args.once:
                raise SystemExit(1) from None
        if args.once:
            break
        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
