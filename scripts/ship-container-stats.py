#!/usr/bin/env python3
"""Expose selected Docker container CPU and memory metrics via a textfile.

Runs on the trusted WSL/Linux host using the Docker CLI, never a Docker socket
mount inside an exporter container. A Node Exporter textfile collector serves
the atomic .prom file to Prometheus on the Docker internal network.
"""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

CONTAINERS = ("lab-roundcube", "lab-greenmail")
OUTPUT = Path(__file__).resolve().parents[1] / "monitoring/docker-stats/data/containers.prom"

UNIT_BYTES = {
    "B": 1,
    "kB": 1000,
    "KB": 1000,
    "MB": 1000**2,
    "GB": 1000**3,
    "TB": 1000**4,
    "PB": 1000**5,
    "KiB": 1024,
    "MiB": 1024**2,
    "GiB": 1024**3,
    "TiB": 1024**4,
    "PiB": 1024**5,
}
SIZE_RE = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([kKMGTPE]?i?B)\s*$")


def parse_bytes(text: str) -> float:
    """Parse Docker's human-readable memory units into bytes."""
    match = SIZE_RE.fullmatch(text.strip())
    if not match or match.group(2) not in UNIT_BYTES:
        raise ValueError(f"Unrecognized memory size: {text!r}")
    return float(match.group(1)) * UNIT_BYTES[match.group(2)]


def parse_percent(text: str) -> float:
    if not text.endswith("%"):
        raise ValueError(f"Expected a percentage, received: {text!r}")
    result = float(text[:-1].strip())
    if not 0 <= result < float("inf"):
        raise ValueError("Invalid percentage")
    return result


def collect() -> dict:
    """Use only running, named application containers from Docker Desktop."""
    listed = subprocess.run(
        ["docker", "ps", "--format", "{{.Names}}"],
        check=True, capture_output=True, text=True, timeout=15,
    )
    running = set(listed.stdout.splitlines())
    targets = [name for name in CONTAINERS if name in running]
    if not targets:
        return {}

    result = subprocess.run(
        ["docker", "stats", "--no-stream", "--format", "{{json .}}", *targets],
        check=True, capture_output=True, text=True, timeout=25,
    )
    stats = {}
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        name = item.get("Name")
        if name not in targets or name in stats:
            raise ValueError(f"Unexpected or duplicate stats record for {name!r}")
        used, separator, limit = item["MemUsage"].partition("/")
        if not separator:
            raise ValueError(f"Unexpected MemUsage for {name}")
        stats[name] = {
            "cpu_percent": parse_percent(item["CPUPerc"]),
            "memory_usage_bytes": parse_bytes(used),
            "memory_limit_bytes": parse_bytes(limit),
            "memory_percent": parse_percent(item["MemPerc"]),
        }

    if set(stats) != set(targets):
        raise RuntimeError("Docker stats returned incomplete container data")
    return stats


def render_metrics(stats: dict, timestamp: float) -> str:
    """Generate Prometheus textfile metrics with an observation timestamp."""
    description = (
        ("devsecops_container_cpu_percent", "Docker CPU usage percentage; 100 equals one CPU core."),
        ("devsecops_container_memory_usage_bytes", "Docker memory usage in bytes, as reported by the CLI."),
        ("devsecops_container_memory_limit_bytes", "Docker container or VM memory limit in bytes."),
        ("devsecops_container_memory_percent", "Docker memory utilization percentage against reported limit."),
        ("devsecops_container_stats_collected_timestamp_seconds", "Unix time of last valid container observation."),
    )
    lines = []
    for metric, help_text in description:
        lines.extend((f"# HELP {metric} {help_text}", f"# TYPE {metric} gauge"))
    for name in CONTAINERS:
        if name not in stats:
            continue
        values = stats[name]
        for key in ("cpu_percent", "memory_usage_bytes", "memory_limit_bytes", "memory_percent"):
            lines.append(f'devsecops_container_{key}{{container="{name}"}} {values[key]:.6f}')
        lines.append(
            f'devsecops_container_stats_collected_timestamp_seconds{{container="{name}"}} '
            f"{timestamp:.3f}"
        )
    lines.extend((
        "# HELP devsecops_docker_stats_exporter_last_success_seconds Unix time of last successful collection.",
        "# TYPE devsecops_docker_stats_exporter_last_success_seconds gauge",
        f"devsecops_docker_stats_exporter_last_success_seconds {timestamp:.3f}",
    ))
    return "\n".join(lines) + "\n"


def write_atomic(content: str) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".stats-", suffix=".tmp", dir=OUTPUT.parent)
    try:
        os.fchmod(descriptor, 0o644)  # readable by non-root exporter, owned by WSL user
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, OUTPUT)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect Docker container resource gauges")
    parser.add_argument("--once", action="store_true", help="Collect once then exit")
    args = parser.parse_args()
    while True:
        try:
            metrics = collect()
            write_atomic(render_metrics(metrics, time.time()))
            if args.once:
                print(f"Collected resource metrics for {', '.join(metrics) or 'no active containers'}")
        except (subprocess.SubprocessError, OSError, KeyError, ValueError, RuntimeError) as error:
            print(f"Docker resource collection failed: {error}", file=sys.stderr, flush=True)
            if args.once:
                raise SystemExit(1) from error
        if args.once:
            break
        time.sleep(10)


if __name__ == "__main__":
    main()
