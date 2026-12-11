# SAST and DAST GitHub Actions Status in Grafana

The current **DevSecOps — Roundcube Observability** dashboard now includes two additional panels showing the most recent **main-branch** CI job results:

- **CI — Semgrep SAST Status** (Semgrep SAST)
- **CI — OWASP ZAP DAST Status** (ZAP Passive Baseline)

The states are **FAILED, PASSED, RUNNING, QUEUED, OTHER**. Skipped, cancelled and unknown conclusions are **OTHER**, not falsely reported as passed.

**Critical distinction:** The ZAP job uses an unauthenticated passive scan with \`-I\`, which ignores warning-level findings. Its **PASSED** status means the configured job completed successfully; it **does not** mean OWASP ZAP found zero issues. The Trivy job is also report-only and is not included in these two panels.

## Architecture and security

~~~text
GitHub Actions (main branch)
         |
WSL host: gh api (authenticated locally)
         |
scripts/ship-ci-status.py (60 s poll)
         |
monitoring/docker-stats/data/ci-status.prom (atomic write)
         |
Node Exporter textfile collector (Docker network, read-only)
         |
Prometheus -> Grafana status panels
~~~

This reuses the same Node Exporter service as the CPU/RAM extension on this branch. **No GitHub token, SSH key or API credential is put in GitHub, Grafana, Prometheus or the exporter container.** The host-side collector uses the authentication already stored by GitHub CLI on your trusted WSL account. The webmail and monitoring endpoints remain local-only.

The collector issues two GitHub API queries per successful poll: the newest main-branch \`security.yml\` workflow run and its jobs. No webhook or inbound network access to WSL is required.

## Installation (on the CPU/RAM feature branch)

Keep local work safe before switching branches:

~~~bash
cd ~/devsecops-observability
git status --short
git fetch origin
git switch feat/container-resource-monitoring

python3 -m unittest discover -s tests -p 'test_ci_status.py' -v
python3 -m py_compile scripts/ship-ci-status.py
~~~

Check that GitHub CLI is available and logged into the same account that can access the repository:

~~~bash
gh --version
gh auth status
gh api repos/mimos123/devsecops-observability/actions/workflows/security.yml/runs?branch=main
~~~

The last command can return significant JSON; it is only for access verification. If not authenticated, use the interactive \`gh auth login\` on your WSL host. Do not paste your token into chats, reports, environment variables or repository files.

This feature **depends on the optional Node Exporter textfile service from PR #4**, so ensure it is running and Prometheus has loaded the \`docker-container-resources\` scrape job. Follow [Container Resources](CONTAINER-RESOURCES.md) for the exporter installation. If the Prometheus container fails to restart due to Docker Desktop's old WSL bind mount, verify that the config file exists and the three-layer Compose validation passes, then **recreate only Prometheus**:

~~~bash
test -f monitoring/prometheus/prometheus.yml
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml config --quiet
docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml up -d --no-deps --force-recreate prometheus
~~~

Do not use \`down -v\`; Prometheus's named volume must remain intact.

Run a manual collection and inspect the non-sensitive metric file:

~~~bash
python3 scripts/ship-ci-status.py --once
cat monitoring/docker-stats/data/ci-status.prom
~~~

Example *synthetic values* (not a current status claim):

~~~prometheus
devsecops_ci_job_status{check="sast"} 1
devsecops_ci_job_status{check="dast"} 2
~~~

These mean that SAST passed and DAST is still running in the most recently checked workflow. The actual collector obtains real statuses from GitHub.

Enable the systemd collector for continuous updates:

~~~bash
mkdir -p ~/.config/systemd/user
cp monitoring/systemd/devsecops-ci-status.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now devsecops-ci-status.service
systemctl --user status devsecops-ci-status.service --no-pager
~~~

The unit assumes the clone is in \`~/devsecops-observability\` and that \`gh auth\` works for the WSL user account. It fetches status every 60 seconds.

## State codes and Prometheus queries

| Numeric value | Display label | Interpretation |
|---:|---|---|
| 0 | FAILED | Job failed or timed out |
| 1 | PASSED | Job concluded successfully |
| 2 | RUNNING | Job is currently in progress |
| 3 | QUEUED | Job is waiting / not yet started |
| 4 | OTHER | Cancelled, skipped, neutral, unknown or missing |

These metrics live in Node Exporter's textfile collector and are scraped by the existing \`docker-container-resources\` Prometheus job:

~~~promql
devsecops_ci_job_status{check="sast"}
devsecops_ci_job_status{check="dast"}
devsecops_ci_workflow_run_id
time() - devsecops_ci_workflow_run_timestamp_seconds
time() - devsecops_ci_collector_last_poll_timestamp_seconds
~~~

The Grafana stat panels use **instant queries** with a freshness gate so they display **No data** rather than showing stale green results when the collector has not successfully polled GitHub for over 180 seconds:

~~~promql
devsecops_ci_job_status{check="sast"} and on() (time() - devsecops_ci_collector_last_poll_timestamp_seconds < 180)
~~~

The API poll time is distinct from the **run start time**. A green result may still be from the latest run several days ago if nobody has pushed to \`main\`; the panels do not imply that CI ran recently. Use the GitHub Actions link attached to each panel to inspect the run and job output.

## Troubleshooting

- **No metrics:** run \`gh auth status\`; the repo may be private or GitHub CLI may not be authenticated for this Linux user.
- **Python collector fails:** run \`python3 scripts/ship-ci-status.py --once\` and \`journalctl --user -u devsecops-ci-status.service -n 30 --no-pager\`.
- **Prometheus target DOWN:** ensure \`docker-stats-exporter\` is running and Prometheus loaded the new scrape configuration; check \`http://localhost:9090/targets\`.
- **Dashboard No data:** inspect the poll timestamp and metric existence. Stale polls intentionally hide status.
- **Job is OTHER:** GitHub reported an inconclusive/skipped/cancelled job or an unexpected job name. Check the GitHub Actions run link.
- **Status doesn't match a PR:** this collector deliberately monitors **main**; pull-request workflow runs are excluded.

**Security:** The collector never requests scan artifacts or source code and exports only two job states, a run ID and timing metadata. Credentials remain in the host's GitHub CLI auth store. Do not forward the host's CLI credentials to any container.
