# Deployment, operations and incident-demo runbook

## Scope and safety

Local training environment (WSL2 + Docker Desktop or compatible Linux host). Test accounts and an unauthenticated Loki HTTP endpoint exist by design. Do not publish ports to external networks, use real mail accounts or remove persistent volumes casually.

## 1. Prerequisites

Docker CLI with Compose plugin, WSL2 Ubuntu with systemd if using the collector service, git, curl, Python 3 and adequate local resources. For WSL2, start Docker Desktop and ensure Docker integration works:

~~~bash
docker version
docker compose version
systemctl --user is-system-running
~~~

The systemd step is only needed for the host-side collector. A clean Ubuntu environment without WSL still supports manual collector invocation.

## 2. Environment configuration

Clone repo and use a secret local admin password in an ignored file:

~~~bash
git clone https://github.com/mimos123/devsecops-observability.git
cd devsecops-observability
umask 077
read -rsp "Local Grafana admin password: " GRAFANA_ADMIN_PASSWORD
echo
printf 'GRAFANA_ADMIN_PASSWORD=%s\n' "$GRAFANA_ADMIN_PASSWORD" > .env
unset GRAFANA_ADMIN_PASSWORD
~~~

Avoid the literal example test password in real systems. The application Compose file also contains intentionally weak GreenMail demonstration accounts; **replace them before sharing or exposing the environment**. Editing demo account credentials may require clearing/carefully migrating test state. Never commit .env.

## 3. Bootstrap

~~~bash
docker compose \
  -f compose.yaml \
  -f compose.monitoring.yaml \
  -f compose.logging.yaml \
  config --quiet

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

Expected: GreenMail, Roundcube, Blackbox, Prometheus, Grafana, Toxiproxy and Loki running; **loki-init** should have **Exited (0)**. Loki init is a one-shot service, not a crash-loop.

Check service health after initial startup:

~~~bash
curl -fsS http://localhost:8088/ -o /dev/null
curl -fsS http://localhost:9090/-/ready
curl -fsS http://localhost:3000/api/health
curl -fsS http://localhost:3100/ready
~~~

Loki may initially return HTTP 503 until it finishes starting. If so, inspect its container logs and retry. If Grafana's admin password is unexpected after an edit to .env, remember that its database volume persists initial setup.

## 4. Query monitoring and logs

Prometheus:

~~~promql
probe_success{job="roundcube-availability"}
probe_duration_seconds{job="roundcube-latency"}
~~~

Grafana dashboard: **DevSecOps — Roundcube Observability**. The dashboard JSON and data-source provisioning files are source-controlled. Alerts/Slack contact point were configured interactively and must be recreated or migrated on a fresh instance.

Loki from Grafana Explore:

~~~logql
{job="docker",container="lab-roundcube"}
{job="docker",container="lab-greenmail"}
~~~

## 5. Install host log collector

~~~bash
mkdir -p ~/.config/systemd/user
cp monitoring/systemd/devsecops-log-collector.service \
  ~/.config/systemd/user/devsecops-log-collector.service
systemctl --user daemon-reload
systemctl --user enable --now devsecops-log-collector.service
systemctl --user status devsecops-log-collector.service --no-pager
journalctl --user -u devsecops-log-collector.service -n 30 --no-pager
~~~

The unit points to **~/devsecops-observability**. Modify ExecStart and WorkingDirectory for another clone path. If a manual Python collector was started earlier, stop it first; multiple collectors cause duplicate streams. Service availability depends on WSL and Docker being running. For temporary stop:

~~~bash
systemctl --user stop devsecops-log-collector.service
~~~

Restart after changing the collector code:

~~~bash
systemctl --user restart devsecops-log-collector.service
~~~

## 6. Smoke checks

Local checks were reported 16/16 passing on the separate testing feature branch. When scripts/run-all-tests.sh becomes available (testing [PR #1](https://github.com/mimos123/devsecops-observability/pull/1)):

~~~bash
bash scripts/run-all-tests.sh
~~~

The runner does not intentionally trigger real outages. Existing GitHub Actions jobs run SAST, secret scanning, container scanning and passive DAST.

## 7. Controlled incident drills

Only after verifying **this is the local lab**:

~~~bash
# Roundcube outage and safe restoration
bash scripts/simulate-incident.sh outage 90

# Repeat 3 outage/recovery cycles; not a quick one-shot test
bash scripts/simulate-incident.sh flap 45

# 2-second synthetic proxy latency for 120 seconds
bash scripts/simulate-latency.sh 120
~~~

Watch the live Grafana availability/latency dashboard, query Prometheus, and capture Slack FIRING/RESOLVED messages. After every drill validate:

~~~bash
curl -fsS http://localhost:8088/ -o /dev/null
curl -fsS http://localhost:9090/-/ready
curl -fsS http://localhost:3100/ready
~~~

Note that outage/flap temporarily stop the application and delay injection targets the proxy path. The latency script removes the toxic via its shell trap.

## 8. Stop and recover

~~~bash
# Stops containers but preserves stateful volumes
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml stop

# Restart without deleting state
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml up -d
~~~

Avoid docker compose down --volumes unless deliberately resetting all test data, Grafana configuration and Loki/Prometheus state. For error diagnostics use:

~~~bash
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml ps -a
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml logs --tail=80 --no-color
journalctl --user -u devsecops-log-collector.service -n 50 --no-pager
~~~

## 9. Troubleshooting notes

| Symptom | Likely check |
|---|---|
| loki-init Exited (0) | Normal successful initialization |
| Loki permission denied | Ensure loki-init completed and volume ownership is 10001 |
| Grafana Loki datasource cannot connect | Docker-internal URL must be http://loki:3100; localhost from Grafana container is wrong |
| Grafana login password mismatch | Check persisted grafana-data and previously initialized admin credentials |
| No Docker logs in Loki | Check systemd user service and Docker CLI access; newly connected collector uses --tail 0 |
| Duplicate startup lines | Ensure only one collector runs; old test logs remain until retention |
| Slack notifications missing on fresh clone | UI-created alert rules/contact point not yet provisioned in source control |
| Prometheus DOWN | Verify Roundcube, probe targets, and incident simulation status |

## 10. Security caution

Never paste Slack webhooks or actual Grafana credentials into issues or reports. Logs may contain sensitive text; the current regex masks only a known GreenMail startup pattern, and past ingested data is not automatically scrubbed.
