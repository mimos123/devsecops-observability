#!/usr/bin/env bash
# One-command, non-destructive DevSecOps integration and security smoke checks.
# Usage: bash scripts/run-all-tests.sh [--ci]
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1
CI_MODE=0
if [[ "${1:-}" == "--ci" ]]; then CI_MODE=1
elif [[ $# -gt 0 ]]; then echo "Usage: $0 [--ci]"; exit 2
fi

COMPOSE=(docker compose -f compose.yaml -f compose.monitoring.yaml -f compose.logging.yaml)
PASS=0
FAIL=0
SKIP=0
OUTPUT="$(mktemp)"
trap 'rm -f "$OUTPUT"' EXIT

check() {
  local name="$1"; shift
  if "$@" >"$OUTPUT" 2>&1; then
    printf 'PASS  %s\n' "$name"; ((PASS+=1))
  else
    printf 'FAIL  %s\n' "$name"; ((FAIL+=1))
    tail -n 12 "$OUTPUT" | sed 's/^/      /'
  fi
}

skip() { printf 'SKIP  %s\n' "$1"; ((SKIP+=1)); }

ready() {
  local url="$1" attempt
  for attempt in {1..35}; do
    if curl -fsS --max-time 4 "$url" -o /dev/null; then return 0; fi
    sleep 2
  done
  echo "Service not ready: $url"
  return 1
}

headers_ok() {
  python3 - <<'PY'
import urllib.request
r = urllib.request.urlopen("http://127.0.0.1:8088/", timeout=8)
h = r.headers
assert h.get("X-Content-Type-Options", "").lower() == "nosniff", "X-Content-Type-Options"
assert h.get("Content-Security-Policy"), "Content-Security-Policy"
assert h.get("Referrer-Policy"), "Referrer-Policy"
assert h.get("Permissions-Policy"), "Permissions-Policy"
assert not h.get("X-Powered-By"), "X-Powered-By exposed"
PY
}

prometheus_ok() {
  python3 - <<'PY'
import json, time, urllib.parse, urllib.request
base = "http://127.0.0.1:9090/api/v1/query?query="
for expr, expected in [
    ('probe_success{job="roundcube-availability"}', "available"),
    ('probe_duration_seconds{job="roundcube-latency"}', "latency"),
]:
    for attempt in range(15):
        url = base + urllib.parse.quote(expr, safe="")
        data = json.load(urllib.request.urlopen(url, timeout=8))
        series = data.get("data", {}).get("result", [])
        if series:
            value = float(series[0]["value"][1])
            if expected == "available":
                assert value == 1.0, f"Roundcube DOWN: {value}"
            break
        time.sleep(2)
    else:
        raise AssertionError(f"Missing Prometheus metric: {expr}")
PY
}

loki_roundtrip() {
  python3 - <<'PY'
import json, time, urllib.parse, urllib.request, uuid
base = "http://127.0.0.1:3100"
token = "devsecops-test-" + uuid.uuid4().hex
stamp = time.time_ns()
body = {"streams": [{"stream": {"job": "devsecops_validation"},
                       "values": [[str(stamp), token]]}]}
request = urllib.request.Request(
    base + "/loki/api/v1/push",
    data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(request, timeout=10) as response:
    assert response.status == 204, "Loki rejected test message"
for _ in range(12):
    params = urllib.parse.urlencode({
        "query": '{job="devsecops_validation"}',
        "start": str(stamp - 5_000_000_000),
        "end": str(time.time_ns() + 5_000_000_000),
        "limit": "100",
    })
    with urllib.request.urlopen(
        base + "/loki/api/v1/query_range?" + params, timeout=10
    ) as response:
        data = json.load(response)
    if any(token == line for stream in data["data"]["result"]
           for _, line in stream["values"]):
        break
    time.sleep(1)
else:
    raise AssertionError("Pushed Loki log was not queryable")
PY
}

roundcube_to_mail() {
  docker exec lab-roundcube php -r '
    foreach ([3025, 3143] as $port) {
      $sock = @fsockopen("greenmail", $port, $errno, $errstr, 3);
      if (!$sock) { fwrite(STDERR, "Cannot reach GreenMail:".$port."\n"); exit(1); }
      fclose($sock);
    }
  '
}

real_log_stream() {
  curl -fsS --max-time 5 http://127.0.0.1:8088/ -o /dev/null || return 1
  python3 - <<'PY'
import json, time, urllib.parse, urllib.request
base = "http://127.0.0.1:3100/loki/api/v1/query_range?"
start = time.time_ns() - 120_000_000_000
for _ in range(12):
    params = urllib.parse.urlencode({
        "query": '{job="docker",container="lab-roundcube"}',
        "start": str(start), "end": str(time.time_ns() + 1_000_000_000),
        "limit": "20",
    })
    data = json.load(urllib.request.urlopen(base + params, timeout=10))
    if data["data"]["result"]:
        break
    time.sleep(2)
else:
    raise AssertionError("No Roundcube container logs arrived in Loki")
PY
}

printf '\nDevSecOps — consolidated final test suite\n'
printf 'Mode: %s (running services are never stopped by this script)\n\n' "$([[ $CI_MODE -eq 1 ]] && echo CI || echo local)"

check "All three Compose configurations" "${COMPOSE[@]}" config --quiet
check "Full-stack Compose security policy" python3 tests/check_compose_security.py
check "Collector Python syntax" python3 -m py_compile scripts/ship-container-logs.py
check "Redaction pattern is present" grep -Fq -- 'greenmail.users=[REDACTED]' scripts/ship-container-logs.py
check "systemd installation template" test -f monitoring/systemd/devsecops-log-collector.service

check "Roundcube HTTP reachable" ready http://127.0.0.1:8088/
check "Prometheus ready" ready http://127.0.0.1:9090/-/ready
check "Grafana health" ready http://127.0.0.1:3000/api/health
check "Loki ready" ready http://127.0.0.1:3100/ready
check "Roundcube HTTP security headers" headers_ok
check "Roundcube to GreenMail SMTP + IMAP" roundcube_to_mail
check "Prometheus availability + latency metrics" prometheus_ok
check "Grafana Loki datasource mounted" docker exec lab-grafana test -f /etc/grafana/provisioning/datasources/loki.yml
check "Loki write and read round-trip" loki_roundtrip

if [[ $CI_MODE -eq 1 ]]; then
  skip "WSL systemd collector (host-only; not present in CI)"
  skip "Host-collected application logs (collector is WSL-only)"
else
  check "WSL systemd collector active" systemctl --user is-active --quiet devsecops-log-collector.service
  if systemctl --user is-active --quiet devsecops-log-collector.service; then
    check "Live Roundcube Docker logs in Loki" real_log_stream
  else
    skip "Live log forwarding (collector not active)"
  fi
fi

printf '\nResult: %s passed, %s failed, %s skipped\n' "$PASS" "$FAIL" "$SKIP"
printf 'Security scanners (Gitleaks, Semgrep, Trivy, ZAP) run in the GitHub Actions pipeline.\n'
printf 'Authenticated ZAP scanning requires separate verified session configuration.\n'
[[ "$FAIL" -eq 0 ]]
