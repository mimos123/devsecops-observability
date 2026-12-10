
#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "$0")/.."

COMPOSE=(
  docker compose
  -f compose.yaml
  -f compose.monitoring.yaml
)

SCENARIO="${1:-outage}"
DURATION="${2:-90}"

if [[ ! "$DURATION" =~ ^[0-9]+$ ]] ||
   (( DURATION < 30 || DURATION > 300 )); then
  echo "Duration must be between 30 and 300 seconds."
  exit 1
fi

if [[ "$SCENARIO" != "outage" &&
      "$SCENARIO" != "flap" ]]; then
  echo "Usage: $0 outage|flap [duration_seconds]"
  exit 1
fi

if ! "${COMPOSE[@]}" ps --status running --services |
     grep -qx roundcube; then
  echo "Roundcube must be running before the test."
  exit 1
fi

restore() {
  echo "Restoring Roundcube..."
  "${COMPOSE[@]}" start roundcube || true
}

# Restore the application even if interrupted.
trap restore EXIT

simulate_outage() {
  echo "INCIDENT: Roundcube unavailable"

  "${COMPOSE[@]}" stop roundcube
  sleep "$DURATION"

  restore
  echo "RECOVERY: Roundcube started"
}

case "$SCENARIO" in
  outage)
    simulate_outage
    ;;
  flap)
    for i in 1 2 3; do
      echo "Cycle $i/3"
      simulate_outage

      if (( i < 3 )); then
        echo "Recovery observation period..."
        sleep 120
      fi
    done
    ;;
esac

echo "Simulation complete."
