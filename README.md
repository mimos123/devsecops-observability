# DevSecOps Security & Observability Lab

**A security-aware webmail lab combining CI security checks, synthetic availability/performance monitoring, incident simulation, centralized logs, and Slack notifications.**

> **Status (11 December 2026):** Local lab monitoring, incident simulations, Slack notifications, and Loki log collection have been demonstrated. Container CPU/RAM telemetry is implemented as an optional extension and requires enabling the WSL statistics collector; it is not yet validated on the user's running host. Security assessment remains **incomplete**: image vulnerabilities, authenticated DAST, SCA release gates, host-wide CPU/RAM, distributed tracing and load testing are not resolved by this extension. **Do not expose this demo to the public internet.**

## Why this project?

The initial *cahier des charges*, **“Plateforme intégrée de sécurité applicative, de monitoring de l'expérience utilisateur et de supervision des performances”**, asks for a unified DevSecOps and observability platform around a webmail application. This project implements a practical, local demonstration of several pillars, with traceability to the original requirements in [CDC comparison](docs/CDC-COMPARISON.md). A separate teaching handout on distributed observability (ShopFlow TP7) is reference material, not the source CDC.

## Architecture

~~~text
                              GitHub repository (push / pull request)
                                           |
                               GitHub Actions workflow
                                  |     |      |      |
                               Semgrep Gitleaks Trivy  ZAP
                                            |
                                  audit reports/artifacts
                                            
 Browser -- localhost:8088 --> Roundcube (hardened Apache/PHP)
                                      |
                               SMTP/IMAP (Docker network)
                                      v
                                   GreenMail

 Blackbox Exporter -- HTTP probes --> Roundcube
                  \-- via Toxiproxy --> Roundcube (delay injection)
          |
     Prometheus --> Grafana dashboards --> Grafana alert rules --> Slack

 Docker CLI (WSL host) -- logs --> Python collector --> Loki --> Grafana Explore
~~~

All application data stays in a **local Docker lab**. The collector runs on the trusted WSL host and does **not** mount the Docker socket into a container. This avoids a dangerous socket mount, but it does not make the host collector or the local HTTP ingestion endpoint suitable for untrusted networks. [Architecture details](docs/architecture.md).

## Implemented components

| Layer | Implementation | Evidence / qualification |
|---|---|---|
| Application | Roundcube webmail + GreenMail synthetic mail server | Local SMTP/IMAP demo; not production mail |
| Containerization | Docker Compose base, monitoring and logging overlays | Three Compose files |
| CI/CD security | GitHub Actions: Semgrep SAST, Gitleaks, Trivy image baseline, passive ZAP DAST | CI exists; not all security gates pass |
| Web hardening | Custom Apache headers, PHP settings and CSP | CSP retains unsafe-inline/unsafe-eval compatibility compromises |
| Synthetic monitoring | Blackbox Exporter and Prometheus | Direct availability and proxied latency |
| Container CPU/RAM | WSL Docker CLI stats → Node Exporter textfile → Prometheus | Optional, requires user-service setup; not Windows host metrics |
| Visualization | Grafana, provisioned Prometheus/Loki data sources and an availability dashboard | Dashboard in source control |
| Incidents | Outage, repeated flapping and 2-second synthetic proxy latency | Reversible simulation scripts |
| Alerting | Grafana rule for unavailability and a rule for high latency; Slack firing/resolved tests | Rules/contact point created in the lab UI; not fully provisioned as code |
| Centralized logs | Loki + WSL host Python forwarding service | Live Roundcube and GreenMail logs demonstrated |
| Validation | Local consolidated suite: 16 checks reported passing | Test runner is in [testing PR #1](https://github.com/mimos123/devsecops-observability/pull/1), not yet merged into main |

## Prerequisites

- Windows + WSL2 Ubuntu with Docker Desktop/Compose and a working Docker CLI, or a compatible Linux Docker host.
- Docker Engine/Compose plugin, Python 3, curl, and git.
- Sufficient local disk and RAM for Roundcube, GreenMail, Prometheus, Grafana, Loki and supporting containers.
- A local-only lab: the named test users/credentials in the Compose sample are intentionally insecure and must be changed before any broader environment.

## Quick start

1. Clone the repository and enter the directory.
2. Set a **local, uncommitted** Grafana password in the ignored .env file.
3. Start the complete stack:

~~~bash
git clone https://github.com/mimos123/devsecops-observability.git
cd devsecops-observability

# Set a unique local password; do not commit .env.
read -rsp "Grafana admin password: " GRAFANA_ADMIN_PASSWORD
echo
printf 'GRAFANA_ADMIN_PASSWORD=%s\n' "$GRAFANA_ADMIN_PASSWORD" > .env
unset GRAFANA_ADMIN_PASSWORD
chmod 600 .env

docker compose \
  -f compose.yaml \
  -f compose.monitoring.yaml \
  -f compose.logging.yaml \
  up -d --build

docker compose \
  -f compose.yaml \
  -f compose.monitoring.yaml \
  -f compose.logging.yaml \
  ps -a
~~~

For details, checks and first-run caveats, use [Deployment & operations](docs/OPERATIONS.md). Never run a Compose command with -v against important volumes unless you explicitly intend to delete state.

## Interfaces

| Service | Local URL |
|---|---|
| Roundcube | http://localhost:8088 |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Loki readiness | http://localhost:3100/ready |

Loki has no public authentication in this local design. Its port is restricted to 127.0.0.1; keep it there.

## Logs: WSL host collector

The collector streams Docker CLI output for lab-roundcube and lab-greenmail to Loki. The systemd unit template is at monitoring/systemd/devsecops-log-collector.service.

~~~bash
mkdir -p ~/.config/systemd/user
cp monitoring/systemd/devsecops-log-collector.service \
   ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now devsecops-log-collector.service
systemctl --user status devsecops-log-collector.service --no-pager
~~~

The unit expects the clone to be at ~/devsecops-observability; edit WorkingDirectory and ExecStart if it is elsewhere. WSL and Docker must be running, and the user manager must be active. To view forwarded logs in Grafana Explore, select Loki and query:

~~~logql
{job="docker",container=~"lab-roundcube|lab-greenmail"}
~~~

Some historic pre-redaction startup logs were already sent to the local Loki store; log redaction is best-effort and not a comprehensive data-loss-prevention solution. Avoid real mail, passwords and personal data in this lab.

## CPU and memory monitoring (optional extension)

Docker container CPU usage, RAM used, and memory utilization are added to the bottom row of the provisioned Grafana dashboard. A host-side Python collector writes Prometheus textfiles; a read-only, non-root Node Exporter exposes them through the internal Docker network. **No Docker socket is mounted into a container.** The new collector is not automatically installed on the host simply by pulling the repository.

Follow [Container CPU/RAM setup](docs/CONTAINER-RESOURCES.md) for installation and verification. CPU 100% represents one logical core; the memory percentage is relative to Docker's reported limit, not necessarily your Windows machine.

## GitHub Actions SAST and DAST status in Grafana

The dashboard also has two stat panels for the latest **main-branch** jobs: **Semgrep SAST** and **ZAP Passive Baseline**. An authenticated WSL user-service collector polls the GitHub API with the local `gh` CLI, writes a Prometheus textfile, and reuses the internal Node Exporter. **No GitHub token is committed or exposed to Grafana.**

Results are mapped to PASSED, FAILED, RUNNING, QUEUED and OTHER. ZAP's existing passive scan ignores warning-level findings, so PASSED is a **workflow job conclusion**, not proof of zero vulnerabilities. The panels hide stale polls after 180 seconds.

Read [CI status monitoring and setup](docs/CI-STATUS-GRAFANA.md) for installation, authentication, Prometheus queries and troubleshooting.

## Safe incident demonstrations

**Warning:** These intentionally disrupt availability or performance of the **local test application**. Do not run against production.

~~~bash
# Stop/restart Roundcube for 90 seconds (trap restores on interruption).
bash scripts/simulate-incident.sh outage 90

# Three outage/recovery cycles.
bash scripts/simulate-incident.sh flap 45

# Inject a 2000 ms latency toxic into the proxy probe path.
bash scripts/simulate-latency.sh 120
~~~

Expected evidence: Prometheus availability and latency, Grafana panels, Slack FIRING/RESOLVED notifications and Loki log events. The latency experiment affects the **proxied probe** and should not be presented as measured end-user browser latency.

## Testing and security

- A proposed integrated test runner runs 16 local checks from one command once [PR #1](https://github.com/mimos123/devsecops-observability/pull/1) is merged (or when checked out on its branch).
- Existing GitHub Actions run Gitleaks, Semgrep, Trivy and ZAP as independent jobs. A successful job does **not** mean all findings are fixed.
- Trivy currently scans the upstream Roundcube base image with --exit-code 0 (report-only). The previously assessed baseline contained 4 critical and 340 high findings; counts are snapshot-specific.
- ZAP is a **passive, unauthenticated baseline** with warnings ignored (-I), not a full authenticated penetration test.
- Semgrep's current blocking findings are centered on the log collector's local cleartext HTTP and dynamic urllib request construction. They must be triaged; no unreviewed suppression is claimed.
- A demo Slack contact point and UI-created Grafana rules are stored locally; a clean clone needs configuration, and the webhook must stay secret.

See [Testing & evidence](docs/TESTING.md), [Security assessment](docs/SECURITY-STATUS.md) and [CDC comparison](docs/CDC-COMPARISON.md).

## Repository layout

~~~text
.github/workflows/security.yml       CI security jobs
compose.yaml                         Roundcube / GreenMail
compose.monitoring.yaml              Prometheus / Grafana / Blackbox / Toxiproxy
compose.logging.yaml                 Loki + storage permissions initializer
docker/roundcube/                    Hardened image configuration
monitoring/                           Exporter, dashboard, data source and Loki configs
monitoring/systemd/                  Host log collector unit
scripts/simulate-incident.sh         Outage and flapping tests
scripts/simulate-latency.sh          Synthetic latency test
scripts/ship-container-logs.py       Host log-forwarding agent
tests/check_compose_security.py      Compose policy check
docs/                                Architecture, operations, testing, CDC mapping
~~~

## Scope and limitations

This is a **local educational proof of concept**, not an enterprise-grade mail gateway, not production monitoring, and not a claim of completed vulnerability remediation. Missing elements from the CDC and suggested next steps are detailed in the [comparison matrix](docs/CDC-COMPARISON.md). In particular, tracing, real-user monitoring, full host-wide resource telemetry, load-generation results and risk-based release gates must not be inferred from the existing dashboards. Container CPU/RAM collection requires the separately configured WSL statistics service.

## Documentation and demonstration

- [Architecture and data flows](docs/architecture.md)
- [Deployment and operations](docs/OPERATIONS.md)
- [Tests and evidence](docs/TESTING.md)
- [Security posture and unresolved findings](docs/SECURITY-STATUS.md)
- [Original CDC vs delivered implementation](docs/CDC-COMPARISON.md)
- [Final report structure (review before PDF production)](docs/REPORT-OUTLINE.md)

**Project owner:** engineering-student portfolio / educational lab. **Evidence date:** 10 December 2026.
