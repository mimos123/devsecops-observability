# Container CPU and Memory Monitoring

This optional extension adds CPU and RAM usage for Roundcube and GreenMail to Grafana.

## Architecture

Host-side Docker CLI -> Python collector -> atomic Prometheus textfile -> Node Exporter textfile collector -> Prometheus -> Grafana.

No monitoring container receives the Docker socket or a privileged host mount. Node Exporter is configured with a read-only metrics directory, non-root user and no published host port. The collector needs the Docker CLI on the trusted WSL host. This is **container** CPU and memory, not the overall Windows host.

## Apply the feature branch in WSL

Before switching, check for uncommitted changes and preserve any ongoing work:

~~~bash
cd ~/devsecops-observability
git status --short
git fetch origin
git switch feat/container-resource-monitoring
~~~

Run validation:

~~~bash
python3 -m unittest discover -s tests -p 'test_container_stats.py' -v
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml config --quiet
~~~

Start only the exporter and reload Prometheus. This does not stop Roundcube, Loki, Grafana or Slack alerts:

~~~bash
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml up -d docker-stats-exporter
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml restart prometheus
~~~

Collect one real reading, then make it persistent:

~~~bash
python3 scripts/ship-container-stats.py --once
cat monitoring/docker-stats/data/containers.prom

mkdir -p ~/.config/systemd/user
cp monitoring/systemd/devsecops-container-stats.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now devsecops-container-stats.service
systemctl --user status devsecops-container-stats.service --no-pager
~~~

The systemd unit expects the repository at ~/devsecops-observability.

Open Prometheus at http://localhost:9090/targets and find job docker-container-resources with UP status. Try queries:

~~~promql
devsecops_container_cpu_percent
devsecops_container_memory_usage_bytes
devsecops_container_memory_percent
time() - devsecops_container_stats_collected_timestamp_seconds
~~~

Then open the existing Grafana dashboard DevSecOps — Roundcube Observability. Three extra panels appear below the original availability and response-time panels. The dashboard auto-refreshes every 10 seconds; allow a few scrapes for a new reading.

## Metric interpretation and limitations

- CPU percentage: 100% is one logical CPU core; a process using multiple cores may exceed 100%.
- Memory used: bytes consumed according to Docker stats. Docker's Linux CLI subtracts cache.
- Memory utilization: a percentage of Docker's memory limit, often the Docker Desktop VM limit rather than the physical Windows machine.
- Sampling: approximately every 10 seconds; Python writes the file atomically.
- Freshness: Grafana panels omit a container observation older than 45 seconds, avoiding ghost values if collection stops. The exporter itself may remain UP.
- Stopped containers disappear from the current snapshot; Prometheus retains historical data until its configured retention.
- This is a WSL educational lab; it is not an enterprise-level container monitoring agent.

Troubleshooting:

~~~bash
journalctl --user -u devsecops-container-stats.service -n 30 --no-pager
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml logs --tail=30 docker-stats-exporter
~~~

No existing Docker volumes need to be deleted. Do not mount Docker's socket or expose the exporter outside the internal lab network.
