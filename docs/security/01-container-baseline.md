# Container Security Baseline — Roundcube

Assessment date: 2026-12-09

## Scope
Target: roundcube/roundcubemail:latest-apache
Image ID:
sha256:78658af19b96e0e82071f83e2de2ca5c398bb2157d342a7869fcd64a18c0515a

## Trivy Results
- Total findings: 344
- Critical: 4
- High: 340
- Unique CVEs: 244
- Findings with reported fixes: 167
- Affected status: 173
- Fix deferred: 4

## Critical Vulnerability Assessment

### CVE-2026-6653
Package: libxml2
Status: Affected
Risk: Requires investigation of runtime exposure.
Remediation: Review vendor advisories and available patches.

### CVE-2026-139281
Package: linux-libc-dev
Status: Fixed version identified
Assessment: Kernel-header finding; runtime applicability unverified.

### CVE-2026-143060
Package: linux-libc-dev
Status: Affected
Assessment: Kernel-header finding; runtime applicability unverified.

### CVE-2026-143150
Package: linux-libc-dev
Status: Fixed version identified
Assessment: Kernel-header finding; runtime applicability unverified.

## Container Configuration
- Privileged: false
- Read-only root filesystem: false
- Default user: not explicitly configured
- Docker host kernel: 6.6.87.2-microsoft-standard-WSL2

## Conclusion
The image requires vulnerability triage and hardening.
Scanner findings are not proof of exploitability.
No remediation has yet been applied.
