# Final Technical Report — Approved English Structure

**Title:** Design and Implementation of a DevSecOps Application Security and Observability Platform for Webmail

**Subtitle:** CI/CD Security Testing, Runtime Monitoring, Incident Simulation, Centralized Logging, and Traceability to the Original Requirements Specification

**Reporting date:** December 10, 2026 (evidence snapshot).  
**Language:** English.  
**Audience:** Technical supervisors, academic evaluators, cybersecurity/DevSecOps engineers.  
**Format:** Formal A4 technical report, roughly 35–45 substantive pages plus appendices, subject to layout.  
**Integrity rule:** Distinguish implemented and verified functionality from partial coverage, known findings, and planned enhancements. This is a student laboratory project, not a certified security assessment.

## Front matter
- Title page, project scope and reporting date (do not invent institutional or supervisor details)
- Executive summary
- Abstract and keywords
- Table of contents, list of diagrams/tables, acronyms

## 1. Introduction and project background
- Web application attack surface and service reliability
- The DevSecOps and observability problem statement
- Goals, scope, methodology and report organization

## 2. Analysis of the original requirements specification (CDC)
- Source: the user's three-page “cahier des charges.docx” (not the separate distributed observability TP7 handout)
- Three expected functional blocks
- Twelve functional requirements
- Ten expected demonstration scenarios
- Eight required deliverables and acceptance evidence

## 3. Technology evaluation and design choices
- Roundcube and GreenMail as isolated webmail under test
- Docker Compose, isolated network, localhost-only exposure
- GitHub Actions, Semgrep, Gitleaks, Trivy, OWASP ZAP
- Prometheus, Blackbox Exporter, Grafana
- Toxiproxy, Loki, Python host-side collector, systemd and Slack
- Security and operational trade-offs

## 4. System architecture and technical design
- Topology and trust boundary diagrams
- CI security checks versus runtime telemetry and incident flows
- Services, ports, Docker volumes and environment configuration
- Metrics and log data flows; missing tracing pipeline
- Threat model and control limitations

## 5. Webmail implementation and hardening
- Docker image and Compose configuration
- SMTP/IMAP interactions, web UI and validation evidence
- Apache/PHP hardening, headers and CSP
- Authentication and test-account limitations

## 6. DevSecOps CI security pipeline
- GitHub trigger events, jobs, workflow artifacts
- Gitleaks secret scanning and Semgrep SAST
- Trivy image vulnerability baseline and actual-image gap
- ZAP passive unauthenticated DAST versus authenticated tests
- Existing gates versus missing severity-based blocking policy

## 7. Observability, logging and incident alerting
- Synthetic HTTP availability and response-time metrics
- Grafana dashboard panels and queries
- Outage/flapping simulations and recovery
- Toxiproxy injection and latency alert
- Loki log storage, collector, systemd lifecycle and limits
- Grafana Slack alerts: FIRING/RESOLVED
- Missing CPU/RAM, RUM and distributed traces

## 8. Experiments, evidence and verification
- Reproducible procedure and environment description
- Validation of Docker, services, endpoints, probes and logs
- Sixteen locally passed smoke checks (user-reported)
- Verified fault injection and alert notifications
- GitHub Actions results and limitations
- Evidence screenshots, commands, expected/observed outcomes

## 9. Security findings and risk management
- Attack surface, local network boundary and data protection
- Snapshot: upstream Roundcube Trivy baseline (4 critical / 340 high)
- Semgrep issues in Loki collector
- OWASP ZAP warning limitations and CSP trade-offs
- Secret disclosure and historical log retention risks
- Risk register and prioritized mitigations

## 10. Implementation-versus-CDC comparison
- Requirement-by-requirement comparison (all 12)
- Demonstration scenarios comparison (all 10)
- Required deliverables comparison (all 8)
- Added functionality beyond the source specification
- Explicit technical justifications for differences
- Compliance assessment without unsupported overall percentages

## 11. Limitations, future work and roadmap
- Dependency SCA/SBOM and severity-based CI gates
- Authenticated ZAP, derived-image vulnerability remediation
- k6/JMeter workload, host/container CPU/RAM exporters
- RUM and tracing with OpenTelemetry and Jaeger/Tempo
- Declarative Grafana rules/contact points, collector robustness
- Production security requirements beyond this lab

## Conclusion
- Delivered technical outcomes and learning objectives
- Evidence-backed results, remaining risks and next steps

## Appendices
A. GitHub Actions artifacts and anonymized screenshots  
B. Prometheus/Grafana dashboard queries and event screenshots  
C. Loki Explore logs and systemd service evidence  
D. Key configuration and script excerpts  
E. Complete requirements traceability and risk matrix  
F. References, versions, glossary and reproducibility checklist

## Editorial rules
- Clear diagrams, numbered headings, captioned figures, concise technical prose and citations to actual files and evidence.
- Mark *implemented*, *partial*, *not implemented* and *additional* requirements.
- No fabricated screenshots, vulnerability resolutions, scanned results, CPU/RAM numbers or incident response times.
- Never expose passwords, webhook tokens, private mail, or log lines that reveal credentials.
- The local 16/16 test report does not establish overall software security.
- All technical claims must be traceable to the CDC, GitHub versioned files, CI results or user-supplied observations.

**Approval:** The user approved this report structure and requested the completed document in English.
