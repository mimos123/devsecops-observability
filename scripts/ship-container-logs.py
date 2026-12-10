
#!/usr/bin/env python3
import json

import re
import subprocess
import threading
import time
import urllib.request

LOKI_URL = "http://127.0.0.1:3100/loki/api/v1/push"
CONTAINERS = ["lab-roundcube", "lab-greenmail"]

def forward(container):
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
                    message = re.sub(
                         r"-Dgreenmail\.users=\S+",
                         "-Dgreenmail.users=[REDACTED]",
                        line.strip(),
)
                    if not message:
                        continue

                    payload = {
                        "streams": [{
                            "stream": {
                                "job": "docker",
                                "container": container,
                            },
                            "values": [
                                [str(time.time_ns()), message]
                            ],
                        }]
                    }

                    request = urllib.request.Request(
                        LOKI_URL,
                        data=json.dumps(payload).encode(),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )

                    try:
                        with urllib.request.urlopen(request, timeout=5) as response:
                            if response.status != 204:
                                print(f"{container}: HTTP {response.status}", flush=True)
                    except Exception as error:
                        print(f"{container}: {error}", flush=True)

        except Exception as error:
            print(f"{container}: {error}", flush=True)

        time.sleep(3)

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
