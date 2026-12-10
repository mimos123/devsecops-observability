
#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/.."

DURATION="${1:-120}"
PROXY="roundcube_latency_lab"
TOXIC="latency_downstream"

if ! [[ "$DURATION" =~ ^[0-9]+$ ]] ||
   (( DURATION < 30 || DURATION > 300 )); then
  echo "Duration must be between 30 and 300 seconds."
  exit 1
fi

COMPOSE=(
  docker compose
  -f compose.yaml
  -f compose.monitoring.yaml
)

TOXIPROXY=(
  "${COMPOSE[@]}"
  exec -T toxiproxy /toxiproxy-cli
)

if "${TOXIPROXY[@]}" inspect "$PROXY" |
   grep -q "$TOXIC"; then
  echo "A latency toxic is already active."
  exit 1
fi

ACTIVE=0

cleanup() {
  if (( ACTIVE == 1 )); then
    echo "Removing artificial latency..."
    "${TOXIPROXY[@]}" toxic remove \
      -n "$TOXIC" "$PROXY" || true
    ACTIVE=0
  fi
}

trap cleanup EXIT

echo "SIMULATION: Injecting 2000ms latency"

"${TOXIPROXY[@]}" toxic add \
  -t latency \
  -a latency=2000 \
  "$PROXY"

ACTIVE=1

echo "Performance degradation active."
sleep "$DURATION"

echo "Simulation complete."

