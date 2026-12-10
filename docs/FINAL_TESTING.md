# One-command DevSecOps validation

The repository contains an additive, non-destructive integration test runner:

```bash
cd ~/devsecops-observability
bash scripts/run-all-tests.sh
```

It validates all three Docker Compose files, cross-service configuration security policy, Python syntax, log-redaction guard, systemd service template, Roundcube, Prometheus, Grafana, Loki, security headers, SMTP/IMAP connectivity, Prometheus metrics, Loki write/read queries, and locally running log collection.

Run it after starting the stack with:

```bash
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml up -d --build
bash scripts/run-all-tests.sh
```

In GitHub Actions, the same runner uses `--ci` and skips WSL-specific systemd/log-forwarding checks. The DevSecOps Security Pipeline additionally runs **Gitleaks**, **Semgrep**, **Trivy**, and **OWASP ZAP passive baseline** in separate parallel jobs in a *single workflow run*. The Trivy base image scan is reporting-only (`--exit-code 0`); the ZAP baseline is passive, unauthenticated, and ignores warning exit status (`-I`). These are not security clearance or authenticated application tests.

**Current known CI finding:** Semgrep on the log collector flags use of unencrypted local loopback HTTP to Loki and use of urllib's dynamic request objects. Review and document this localhost-only trust boundary, or implement authenticated TLS before claiming the findings are fixed; do not silently suppress findings. Do not point the collector at remote untrusted hosts.

**Safety:** The unified runner does not intentionally stop services, recreate Docker volumes, trigger outage/latency simulations, send mail, or send Slack alerts. It writes a uniquely tagged synthetic log into Loki for a round-trip test. Running a DAST active scan or authenticated testing requires explicit separate configuration using only the owned local lab and test accounts. The script does not cover full authenticated end-to-end security testing or baseline vulnerability remediation.
