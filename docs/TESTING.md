# Testing protocol and evidence inventory

This document separates **observed results**, **versioned test configuration**, and **tests not yet performed**. Snapshot: 10 December 2026.

## Test classes

| Class | Mechanism | Result/evidence | Status |
|---|---|---|---|
| Configuration | docker compose config for app + overlays | User reported successful combined validation | Passed locally |
| Full-stack smoke | scripts/run-all-tests.sh (testing PR #1) | User reported all **16/16** tests passing | Passed locally; PR pending |
| Container security policy | tests/check_compose_security.py | Main checks base stack; PR #1 expands to three layers | Implemented with expansion pending |
| Gitleaks secret scanning | CI workflow | Latest inspected main run passed | Passed |
| Semgrep SAST | CI workflow | Latest inspected main run failed on 3 collector findings | Failing / triage needed |
| Trivy vulnerability baseline | CI workflow, JSON report | Last inspected job passed but uses --exit-code 0 | Reporting only |
| ZAP passive baseline | CI workflow, JSON/HTML | Last inspected main run passed with -I | Reporting only |
| Roundcube availability | Blackbox + Prometheus + Grafana | Live dashboard screenshots; stop/recovery tests | Demonstrated |
| Flapping | simulate-incident.sh flap | Three availability dips in Grafana | Demonstrated |
| Proxy latency | simulate-latency.sh | Slack FIRING/RESOLVED for 2s injection | Demonstrated |
| Centralized logging | Docker CLI -> collector -> Loki -> Grafana Explore | Screenshots showing Roundcube/GreenMail logs | Demonstrated |
| Systemd collector | systemctl --user status | Active with child processes for both containers | Demonstrated |
| Alert recovery | Grafana rules + Slack | FIRING and RESOLVED screenshots | Demonstrated |
| Automated severity-based release gate | Policy as code | No passing proof; Trivy non-blocking | Not implemented |
| Dependency-level SCA | SCA tool/dependency report | No dedicated SCA evidenced | Not implemented |
| Authenticated dynamic scan | ZAP session-based scanning | No auth-based scan provided | Not implemented |
| Synthetic load with k6/JMeter | load script, performance curves | No code or metrics results provided | Not implemented |
| CPU/RAM host/container | resource exporters + Grafana panels | No data source/panel evidenced | Not implemented |
| Distributed tracing | OpenTelemetry/Jaeger/Tempo | No trace pipeline evidenced | Not implemented |

## The consolidated local runner

The feature branch feat/one-command-final-tests adds scripts/run-all-tests.sh and a CI integration job. The user ran it and reported **16 passed**. The runner checks the three Docker Compose configurations, policies, collector syntax/redaction marker, systemd template, HTTP endpoints and headers, GreenMail connectivity, Prometheus probes, Grafana-Loki data source, Loki round trip, and local collector/log forwarding.

After checking out that branch or merging [PR #1](https://github.com/mimos123/devsecops-observability/pull/1):

~~~bash
bash scripts/run-all-tests.sh
~~~

The script does not run SAST/DAST/SCA itself or simulate outages. In CI its --ci mode skips WSL-only user-service checks; CI runs other scanners in independent jobs.

## Reproduce observed incident evidence safely

1. Start all services with all three Compose files.
2. Open Grafana and the provisioned availability dashboard.
3. In Prometheus verify:

~~~promql
probe_success{job="roundcube-availability"}
probe_duration_seconds{job="roundcube-latency"}
~~~

4. Trigger **local** outage, then verify the probe_success metric becomes 0 and later 1, and look for Slack FIRING/RESOLVED:

~~~bash
bash scripts/simulate-incident.sh outage 90
~~~

5. Trigger proxy-latency test and inspect probe-duration series plus Slack:

~~~bash
bash scripts/simulate-latency.sh 120
~~~

6. Query Roundcube and GreenMail container logs in Grafana Explore:

~~~logql
{job="docker",container=~"lab-roundcube|lab-greenmail"}
~~~

7. Capture time-stamped screenshots and exported Grafana rules, with secrets redacted.

## Evidence checklist for report preparation

- [x] Local systemd collector showed Active (running), with Docker log-following child processes.
- [x] Grafana Explore displayed 110 Roundcube logs, 12 GreenMail entries and 2 synthetic Loki tests in the user-provided capture. These are **snapshot counts** and do not represent a sustained throughput test.
- [x] Two distinct Loki ingestion test messages were queryable.
- [x] Slack high-latency FIRING and RESOLVED were observed on injection/recovery; availability alert recovery was also tested.
- [x] Local test-runner result **16/16 passed**, as reported by the user; no signed test artifact attached yet.
- [ ] Attach full anonymized CI artifacts for all scanner jobs to the final PDF.
- [ ] Attach reconciled CPU/RAM and load-test results **only if those tests are later performed**.
- [ ] Demonstrate risk-based blocking with a non-dangerous synthetic finding if implementing the CDC's enforcement scenario.
- [ ] Demonstrate authenticated ZAP scan with test accounts if implemented.

## Pass criteria versus claims

"Working" is supported for synthetic HTTP probe availability and latency, local logs, and local alert notifications. "Secured" is **not** established because Trivy and Semgrep findings remain, and SCA/authenticated tests and enforcement policy are unfinished. A CI job with exit-code 0 is not proof of absence of vulnerabilities.

## Reproducibility considerations

Grafana dashboard and data sources are versioned. Grafana alert rules/contact point were created in its persistent volume; a new installation needs extra configuration. Source-controlled secret material must never contain a Slack webhook. Version pinning is partial; Roundcube is based on a moving latest-apache tag, and ZAP stable is also mutable.

Related documents: [Operations](OPERATIONS.md), [Architecture](architecture.md), [Security](SECURITY-STATUS.md) and [CDC comparison](CDC-COMPARISON.md).
