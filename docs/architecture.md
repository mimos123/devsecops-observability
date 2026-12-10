# Technical architecture and design decisions

**Baseline:** 10 December 2026. This document describes the actual running local lab and explicitly notes missing functionality.

## 1. Objectives and trust boundary

The source CDC defines one common architecture joining application security and observability around a webmail service. This proof of concept uses a single Docker Compose application network (lab-net), separate Compose overlay files and a WSL host log collector. It is intentionally **not production deployment**.

## 2. Logical architecture

~~~mermaid
flowchart TB
    dev[Git push / pull request] --> gha[GitHub Actions CI]
    gha --> sast[Semgrep SAST]
    gha --> secrets[Gitleaks]
    gha --> trivy[Trivy base-image report]
    gha --> zap[ZAP unauthenticated passive baseline]

    user[Local browser] --> rc[Roundcube / Apache / PHP]
    rc -->|SMTP 3025 + IMAP 3143| gm[GreenMail test server]

    bb[Blackbox HTTP probes] -->|direct| rc
    bb -->|proxied| toxic[Toxiproxy]
    toxic --> rc
    prom[Prometheus] -->|scrapes| bb
    prom --> gfx[Grafana dashboards + rules]
    gfx -->|webhook| slack[Slack demo channel]

    host[WSL Docker CLI] -->|docker logs follow| collector[Python log shipper]
    collector -->|local HTTP push| loki[Loki log storage]
    loki --> gfx
~~~

This visualization is logical; it does **not** imply a trace collector, distributed spans, real-user browser instrumentation, a production message relay or an automated deployment to production.

## 3. Deployed services and ports

| Service | Image/source | Host exposure | Function |
|---|---|---|---|
| Roundcube | Local Dockerfile derived from roundcube/roundcubemail:latest-apache | 127.0.0.1:8088 | Webmail application |
| GreenMail | greenmail/standalone:2.1.16 | None | Fake SMTP/IMAP |
| Blackbox | prom/blackbox-exporter:v0.30.0 | None | Synthetic HTTP checks |
| Prometheus | prom/prometheus:v3.16.0 | 127.0.0.1:9090 | Metrics store/query |
| Grafana | grafana/grafana:13.4.0 | 127.0.0.1:3000 | Panels, Explore, alert UI |
| Toxiproxy | ghcr.io/shopify/toxiproxy:2.13.0 | None | Network delay simulation |
| Loki | grafana/loki:3.7.0 | 127.0.0.1:3100 | Local log ingestion/query |
| Loki initializer | busybox:1.37 | None | One-time named-volume ownership fix |

Service addresses inside the Docker network are not browser URLs. Grafana reaches Loki at http://loki:3100, whereas the **host-side** Python collector uses http://127.0.0.1:3100.

## 4. Metrics and synthetic availability

The Blackbox Exporter module probes HTTP status 200 with a five-second timeout. Prometheus scrapes every five seconds. Key series:

~~~promql
probe_success{job="roundcube-availability"}
probe_duration_seconds{job="roundcube-availability"} * 1000
probe_duration_seconds{job="roundcube-latency"}
~~~

The direct path measures Roundcube health. The Toxiproxy path represents a **synthetic network degradation** that can be injected independently of the direct path. It is not RUM, network-level packet telemetry, or distributed tracing.

The versioned Grafana dashboard has three panels: live UP/DOWN status, HTTP probe response time, and availability history. Grafana alert rules configured through its UI use a 10-second evaluation interval and 20-second pending period for outage and latency. These settings were verified locally, but complete alert/contact provisioning has not been migrated into a reproducible source-controlled configuration.

## 5. Logs and persistence

Roundcube/GreenMail write to container stdout/stderr. A WSL **user systemd** service follows their logs using Docker CLI; a Python program forwards each line over a localhost-bound Loki push API. No container receives /var/run/docker.sock.

The script currently:
- labels messages by job and container;
- forwards only new lines with docker logs --tail 0 --follow;
- redacts a known GreenMail command-line user-list pattern;
- does not provide a durable cursor, guaranteed delivery, queue, general-purpose secret scrubbing or cross-restart exactly-once semantics.

Loki stores 24-hour retention data in a named Docker volume. The initializer sets UID 10001 ownership before Loki starts. Never assume retention has already erased previously forwarded credentials.

## 6. Incident simulations and observability evidence

1. **Availability outage:** stop Roundcube for a specified duration; service recovery occurs using a shell exit trap. Expected: direct probe 0, alert FIRING then RESOLVED after restart.
2. **Flapping:** three outage/recovery cycles to demonstrate history and alert behavior.
3. **Latency:** add a 2000-ms downstream Toxiproxy toxic, remove it automatically; expect high-latency alert FIRING then RESOLVED while the direct availability probe can remain UP.
4. **Log investigation:** query Loki for actual Roundcube/GreenMail events; Grafana Explore supports time correlation with Prometheus panels, not trace-ID-based correlation.

Screenshots and the user's Slack tests demonstrate these behaviors locally. Any quantitative evidence published later should include times, query expressions, screenshots and environment details.

## 7. Security posture and threat boundaries

- Local-only published ports, no privileged Compose containers, no mounted Docker daemon socket.
- Test-only GreenMail accounts are deliberately simple; never use production mail or Internet-facing deployment.
- The derived Roundcube image adds HTTP response headers and PHP settings; its CSP still needs unsafe-inline and unsafe-eval compatibility concessions.
- Grafana administrative password comes from an ignored .env file; initial setup requires a nonempty password.
- Slack webhook stays inside Grafana state, not committed to the repository.
- Loki uses unauthenticated HTTP for **local** ingestion; this is a consciously limited trust boundary rather than an encrypted network design.
- Trivy base-image findings and Semgrep collector findings remain to be assessed and addressed, not assumed harmless.

See [security assessment](SECURITY-STATUS.md).

## 8. Deferred extensions

The source CDC additionally requests SCA, risk-policy blocking, load generation and CPU/RAM observations, plus an application trace-capable architecture. None of these should be marked fully implemented without code/configuration and measured evidence. See [CDC compliance matrix](CDC-COMPARISON.md).

## 9. Primary source files

- compose.yaml
- compose.monitoring.yaml
- compose.logging.yaml
- .github/workflows/security.yml
- monitoring/prometheus/prometheus.yml
- monitoring/blackbox/blackbox.yml
- monitoring/grafana/dashboards/roundcube-observability.json
- monitoring/loki/config.yaml
- monitoring/systemd/devsecops-log-collector.service
- scripts/ship-container-logs.py
- scripts/simulate-incident.sh
- scripts/simulate-latency.sh
