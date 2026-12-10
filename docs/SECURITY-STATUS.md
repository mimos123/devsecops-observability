# Security assessment and unresolved risks

**Assessment snapshot:** 10 December 2026. This document is evidence-based: CI job success is not equivalent to zero vulnerabilities.

## 1. Security controls actually implemented

- **Semgrep SAST:** GitHub Actions job triggered by push, pull request and manual workflow dispatch.
- **Gitleaks:** scans Git history and working tree, passing in the latest main-branch run inspected.
- **Trivy:** scans upstream roundcube/roundcubemail:latest-apache for HIGH and CRITICAL vulnerabilities; JSON report uploaded as CI artifact.
- **OWASP ZAP:** passive unauthenticated baseline of the local Roundcube service; HTML/JSON report artifacts.
- **Compose configuration gate:** rejects privileged mode, host network mode, non-loopback published ports, and Docker daemon socket mounts (base-stack check on main, full-layer check proposed in testing PR #1).
- **Roundcube hardening:** Apache security response headers and PHP runtime settings via a custom Dockerfile.
- **Grafana:** admin password configured via ignored .env and restricted local port binding.
- **Alert notifications:** operational incidents (outage and high latency) reported through Slack using a UI-configured contact point; notifications demonstrated locally.
- **Log scrubbing:** basic regex redaction for GreenMail startup user-list argument before local Loki ingestion.

## 2. Findings and severity

### Trivy upstream image baseline — not remediated

The recorded snapshot in docs/security/01-container-baseline.md reported **344 HIGH/CRITICAL findings** across the upstream Roundcube image: 4 CRITICAL and 340 HIGH, with 244 distinct CVEs. It is an assessment of an upstream image identifier, not proof of the same findings in every derived build and not proof all findings are exploitable.

**Status:** needs triage, fixed-version review, dependency/package patch planning and rescanning the **actual hardened image**. CI uses --exit-code 0 so Trivy's job can succeed even when major vulnerabilities exist. It is a **reporting control** and does not implement CDC-driven risk blocking.

### Semgrep collector findings — currently blocking

GitHub Actions Semgrep reported 3 blocking findings around scripts/ship-container-logs.py. They involve:
- cleartext HTTP connection to Loki's loopback endpoint;
- urllib.request.Request using HTTP;
- a dynamic URL/request through urllib.

The current design binds Loki to 127.0.0.1 and sends from a trusted WSL host, reducing network exposure but **not erasing the static-analysis findings**. Local-only HTTP may warrant a narrowly scoped accepted-risk record; if transport crosses hosts, configure authenticated TLS. A narrow allowlist and explicit URL scheme check can address dynamic request concerns. Do not silently disable the rules or claim zero findings. The CI job was failing on the latest main-branch run examined.

### ZAP baseline limitations

The baseline is **passive** and does not log in. GitHub uses -I, meaning warning-level issues do not fail the workflow. Security headers were improved but the Roundcube-compatible Content-Security-Policy permits unsafe-inline and unsafe-eval, limiting XSS protection. There is no completed session-authenticated attack-surface coverage, access-control test matrix or application pentest. Active scans, where authorized, must target **only this controlled lab**.

### Secrets and logs

The lab's hard-coded GreenMail test credentials are low assurance by design. Historic startup logs may contain sensitive command-line arguments ingested **before** redaction was added. The Loki retention window is 24 hours, but expiration is not guaranteed immediately at its boundary; verify deletion before sharing logs. Sensitive credentials must not be published in Git commits, README screenshots, Slack examples or the future PDF. The regex only handles a specific option format; it is not general redaction for messages or mail bodies.

### Local services

Roundcube, Grafana, Prometheus, Loki and Roundcube host ports are limited to loopback. **Loki has no authentication** and ingestion is HTTP. A Linux user with Docker CLI access is privileged over this local Docker environment; keeping the Docker socket outside the containers protects their isolation but not a compromised host account.

## 3. Prioritized risk register

| ID | Risk | Impact | Likelihood evidence | Treatment / owner | Status |
|---|---|---|---|---|---|
| R-01 | Upstream vulnerable packages | Potential exploitable dependencies | Trivy baseline, runtime applicability unverified | Patch/replace base; scan derived image; triage CVEs | Open |
| R-02 | SAST findings on log collector | Unencrypted transport / dynamic URL pattern | Semgrep evidence | Decide accepted local risk vs TLS, constrain URL schemes and re-scan | Open |
| R-03 | Unauthenticated web-app scan | Auth-only paths not covered | ZAP workflow configuration | Add safe authenticated ZAP context and session tests | Open |
| R-04 | Non-enforcing severity policies | Vulnerable images could pass CI | Trivy --exit-code 0; ZAP -I | Define controlled HIGH/CRITICAL blocking exceptions policy | Open |
| R-05 | Persistent credentials/log disclosure | Unintended secrets in telemetry | Startup log example / local 24h storage | Sanitize test data, scoped redaction, retention verification | Partial |
| R-06 | Alert configuration not declared | Reproducibility failure on fresh clone | Contact point/rules created in Grafana UI | Safe secret-based declarative provisioning | Open |
| R-07 | No TLS and authentication for observability endpoints | Host-local API misuse if exposed | Local port bindings | Maintain loopback; authenticated TLS if deployed remotely | Accepted only for local lab |

## 4. What should not be claimed

- No claim of production security certification or PCI/ISO compliance.
- No claim all vulnerability findings were remediated.
- No claim that GreenMail is a production email gateway.
- No claim ZAP active/authenticated coverage is complete.
- No claim SCA/risk-blocking rules, trace collection or full-stack CPU/RAM monitoring are operational.
- No claim all CI jobs are green while Semgrep has outstanding blocking results.

## 5. Recommended evidence for the final PDF

- CI run/commit SHA, individual job statuses, Semgrep finding titles and remediation decisions.
- Trivy findings by severity with base-image digest/date and *derived-image* follow-up results if available.
- ZAP baseline warnings count with limitations and screenshots.
- Grafana alert rule expressions, firing/resolved Slack evidence (hide webhook/identifiers).
- Evidence of localhost-only bindings and non-privileged/no-socket Compose policy.
- Explicitly list not-implemented CDC obligations in compliance appendix.

**References:** .github/workflows/security.yml; docs/security/01-container-baseline.md; docker/roundcube; scripts/ship-container-logs.py; tests/check_compose_security.py; original 3-page CDC.
