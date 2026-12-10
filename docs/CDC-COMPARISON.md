# CDC versus implemented project — requirement traceability

**Reference document:** *cahier des charges.docx*, 3 pages, titled “Plateforme intégrée de sécurité applicative, de monitoring de l'expérience utilisateur et de supervision des performances”, supplied 3 December 2026. This is the original project CDC, **not** the separate ShopFlow observability TP handout.

**Snapshot:** 10 December 2026, source repository + demonstrated local lab. Status definitions:

- **Delivered:** code/configuration and an observed test exist for the principal scope.
- **Partial:** subset exists, or integration/automation/evidence is incomplete.
- **Missing:** no project implementation or verification found.
- **Extra:** not explicitly required in the original CDC.

## Functional requirements (12 items)

| CDC ID | Original need | Existing implementation/evidence | Status | Difference to explain |
|---|---|---|---|---|
| F1 | Intégration avec le dépôt de code source | GitHub repo; CI triggered on push, pull request and workflow_dispatch | Delivered | GitHub Actions selected for pipeline |
| F2 | Analyse statique du code source (SAST) | Semgrep job in CI; detected collector findings | Partial | Automated scan is real but currently blocking; not all findings remediated |
| F3 | Analyse des dépendances logicielles (SCA) | Trivy scans upstream base-image vulnerabilities; no dedicated dependency inventory/SBOM/SCA gate found | Missing/partial overlap | Container vulnerability reporting does not fulfill comprehensive SCA |
| F4 | Détection des secrets | Gitleaks checks git history and current files | Delivered | Policy scan is automated |
| F5 | Analyse dynamique (DAST) | ZAP unauthenticated passive baseline; artifacts | Partial | No authenticated/active coverage and warnings are nonblocking |
| F6 | Gestion des vulnérabilités et des risques | Trivy artifact and preliminary manual vulnerability review | Partial | No full triage workflow, prioritization/remediation tracking or acceptance gate |
| F7 | Règles de décision automatiques | Semgrep --error blocks; Trivy --exit-code 0 and ZAP -I do not enforce severity threshold | Partial | CDC expects consistent risk-based release policies |
| F8 | Supervision de l'infrastructure | Blackbox probes service reachability; no host/container CPU/RAM exporters found | Partial | Synthetic HTTP health is not full infrastructure resource monitoring |
| F9 | Monitoring applicatif | Prometheus Blackbox HTTP success/response-time probes and Grafana charts | Partial | External probes only; no real user monitoring, request tracing or per-route instrumentation |
| F10 | Centralisation et analyse des logs | Docker CLI host collector -> Loki -> Grafana Explore, both containers observed | Delivered for logs | New custom collection architecture; no trace pipeline |
| F11 | Tableaux de bord de supervision | Provisioned three-panel availability/response-time/history dashboard | Partial | No full security and system performance overview or unified vulnerability panel |
| F12 | Alerting et gestion des incidents | Grafana outage and high-latency rules -> Slack; FIRING/RESOLVED demonstrated | Partial | Operational alerting demonstrated; no complete incident/ticket lifecycle or declarative alert provisioning |

CDC also expects a coherent **integrated architecture**. The application and telemetry share Compose network and dashboard environment, while the CI security jobs remain repository-side and are not fed into a unified vulnerability/security dashboard.

## Validation scenario comparison (CDC items 1–10)

| CDC validation step | Status | Evidence / gap |
|---|---|---|
| 1. Deliberately introduce a vulnerability into the Webmail source | Missing | No controlled source-code-vulnerability demo established |
| 2. Commit to Git | Delivered | Multiple GitHub commits and CI runs |
| 3. Automatically trigger pipeline | Delivered | GitHub Actions push/PR event |
| 4. Run SAST | Delivered with finding | Semgrep executes; blocking collector findings |
| 5. Detect and classify vulnerability | Partial | Semgrep/Trivy report categories; no complete risk triage |
| 6. Generate report and enforce defined blocking policy | Partial | Reports exist; complete severity-based policy not enforced |
| 7. Deploy application in test | Delivered locally | Compose-based Roundcube/GreenMail |
| 8. Run OWASP ZAP DAST | Partial | Passive unauthenticated ZAP baseline |
| 9. Generate artificial load using k6/JMeter | Missing | No k6/JMeter load suite/results |
| 10. Visualize CPU, RAM and response time in Grafana | Partial | HTTP probe response time is available; CPU/RAM not evidenced |

## Expected deliverables (CDC 1–8)

| Deliverable | Status | Evidence |
|---|---|---|
| Architecture with rationale | In progress / document added | docs/architecture.md |
| CI and tool configuration | Delivered for current scope | .github/workflows/security.yml and Compose layers |
| SAST/DAST/SCA/secret configs | Partial | SAST, secret scan, passive DAST; no comprehensive SCA |
| Collectors, metrics, logs and traces | Partial | Blackbox/Prometheus + Loki logs; **no distributed traces** |
| Security, availability, performance dashboards | Partial | Availability/performance dashboard, no consolidated vulnerability dashboard |
| Trigger rules + notification demo | Delivered locally, portability partial | Grafana UI rules and Slack FIRING/RESOLVED |
| Documentation of choices, results | In progress / this documentation branch | README, architecture, operations, evidence and risk docs |
| Practical validation presentation | Partial | Incident demonstration runbook; presentation asset not yet produced |

## What we added beyond the minimum CDC

1. **Reversible fault injection:** Roundcube shutdown/restart, three-cycle flapping and 2,000 ms network delay injected via Toxiproxy.
2. **Separate availability and latency synthetic paths:** direct Roundcube probe versus Toxiproxy.
3. **Persistent WSL user-service log shipper:** no Docker daemon socket mounted inside monitoring containers.
4. **One-shot Loki volume permissions bootstrap:** using a busybox init container with explicit ownership.
5. **Slack FIRING and RESOLVED lifecycle:** operator-friendly runtime notifications tested for two failure categories.
6. **Consolidated local smoke suite:** 16 tests reported passing; versioned in separate testing PR #1.
7. **Webmail-specific hardening:** custom Apache security headers/PHP configuration and compatible CSP.

The above are **implementation choices or enhancements**, not evidence that unmet CDC criteria have been fulfilled.

## Scope decisions and technical explanation

- Selected an existing Roundcube webmail rather than developing an application from scratch; the CDC explicitly allows existing webmail products.
- Selected GreenMail for isolated fake SMTP/IMAP, so testing does not contact live email infrastructure.
- Selected GitHub Actions for CI rather than a self-hosted deployment pipeline; deployment is still manual with Docker Compose.
- Selected Prometheus/Blackbox for **synthetic** performance and availability rather than full application instrumentation.
- Selected Loki and a trusted host-side Docker-log collector, trading completeness and guaranteed delivery for a simple local laboratory without container socket access.
- Selected Slack for notifications, not a full incident case management platform.

## Priority gaps if CDC fulfillment is required

1. Dedicate SCA/SBOM scanning and patch/vulnerability triage across **the actual built image**.
2. Add severity-based CI release gates with documented exceptions and proof using a safe intentionally vulnerable sample.
3. Add authenticated ZAP coverage of webmail workflows (only in the owned local lab).
4. Add k6 or JMeter workload and reproducible performance measurements.
5. Add cAdvisor/node-exporter or compatible CPU/RAM telemetry and corresponding dashboard panels.
6. Add tracing (OpenTelemetry + collector and Tempo/Jaeger) if full trace requirements are mandatory.
7. Source-control Grafana alert rules safely and include credentials only via secure environment/secret configuration.
8. Add a security/vulnerability dashboard and evidence-based final demo artifacts.

## Reporting honesty

Avoid presenting the implementation as "100% CDC compliant". The final report should use this matrix, distinguish **demonstrated local functionality** from **CI coverage**, and explain each deviation with its architectural, scope and time trade-offs.
