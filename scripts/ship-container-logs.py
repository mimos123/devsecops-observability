#!/usr/bin/env python3
"""Forward selected Docker stdout/stderr logs to the localhost-only Loki lab.

Local security boundary: the fixed 127.0.0.1:3100 endpoint is deliberately
HTTP because this educational setup terminates at the same host's loopback.
Never expose Loki outside localhost or reuse this collector for remote HTTP.
For cross-host deployments, use verified TLS plus authentication instead.

No caller-controlled URLs or URI schemes are accepted; http.client's host,
port, and request path are compile-time constants.
"""

import http.client
import json
import re
import subprocess
import threading
import time

LOKI_HOST = "127.0.0.1"
LOKI_PORT = 3100
LOKI_PATH = "/loki/api/v1/push"
CONTAINERS = ("lab-roundcube", "lab-greenmail")
GREENMAIL_USERS = re.compile(r"-Dgreenmail\\.users=\\S+")


def redact_log_line(line: str) -> str:
    """Avoid forwarding GreenMail's known startup user/password argument."""
    return GREENMAIL_USERS.sub("-Dgreenmail.users=[REDACTED]", line.strip())


def ship_line(container: str, raw_line: str) -> bool:
    """Send one line to a fixed, trusted loopback Loki endpoint.

    Returns False for an empty message. Raises for a failed push.
    This test-lab collector intentionally offers no durable delivery queue.
    """
    if container not in CONTAINERS:
        raise ValueError("Unsupported container label")

    message = redact_log_line(raw_line)
    if not message:
        return False

    payload = {
        "streams": [{
            "stream": {"job": "docker", "container": container},
            "values": [[str(time.time_ns()), message]],
        }]
    }
    encoded = json.dumps(payload).encode("utf-8")

    # Fixed-host HTTPConnection cannot interpret user-controlled file:// URLs,
    # unlike urllib's general-purpose scheme dispatcher.
    connection = http.client.HTTPConnection(LOKI_HOST, LOKI_PORT, timeout=5)
    try:
        connection.request(
            "POST",
            LOKI_PATH,
            body=encoded,
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        try:
            response.read()  # consume/release response before closing
            if response.status != 204:
                raise RuntimeError(f"Loki returned HTTP {response.status}")
        finally:
            response.close()
    finally:
        connection.close()

    return True


def forward(container: str) -> None:
    """Continuously follow new container logs and reconnect on exit."""
    while True:
        try:
            command = [
                "docker", "logs",
                "--follow",
                "--tail", "0",
                "--timestamps",
                container,
            ]
            with subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            ) as proc:
                for line in proc.stdout:
                    try:
                        ship_line(container, line)
                    except (OSError, http.client.HTTPException, RuntimeError) as error:
                        print(f"{container}: {error}", flush=True)
        except (OSError, ValueError) as error:
            print(f"{container}: {error}", flush=True)

        time.sleep(3)


def main() -> None:
    for name in CONTAINERS:
        threading.Thread(
            target=forward,
            args=(name,),
            daemon=True,
        ).start()

    print("Forwarding Roundcube and GreenMail logs to Loki...")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Collector stopped.")


if __name__ == "__main__":
    main()
