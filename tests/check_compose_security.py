"""Security gates for the complete Docker Compose stack."""
import json
import subprocess
import sys

COMPOSE_FILES = [
    "compose.yaml",
    "compose.monitoring.yaml",
    "compose.logging.yaml",
]

result = subprocess.run(
    ["docker", "compose", *[part for path in COMPOSE_FILES for part in ("-f", path)],
     "config", "--format", "json"],
    capture_output=True,
    text=True,
    check=True,
)

config = json.loads(result.stdout)
errors = []

for name, service in config["services"].items():
    if service.get("privileged", False):
        errors.append(f"{name}: privileged mode enabled")

    if service.get("network_mode") == "host":
        errors.append(f"{name}: host networking enabled")

    for port in service.get("ports", []):
        if port.get("host_ip") not in ("127.0.0.1", "::1"):
            errors.append(
                f"{name}: port {port.get('published')} "
                "is not restricted to localhost"
            )

    for mount in service.get("volumes", []):
        if "/var/run/docker.sock" in str(mount):
            errors.append(f"{name}: Docker socket mounted")

if errors:
    print("SECURITY GATE FAILED")
    for error in errors:
        print(" -", error)
    sys.exit(1)

print("SECURITY GATE PASSED: full Compose stack")
