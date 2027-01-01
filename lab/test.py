from __future__ import annotations

import json
import os
import pathlib
import socket
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
ARCHITECTURES = json.loads((ROOT / "lab" / "architectures.json").read_text(encoding="utf-8"))
PORTS = {"postgres": 5432, "mongo": 27017, "redis": 6379, "kafka": 9092, "schema-registry": 8081,
          "eventstoredb": 2113, "rabbitmq": 5672, "nats": 4222, "mosquitto": 1883}
GENERATED = ROOT / ".generated"


def title(text: str):
    print(f"\n== {text}", flush=True)


def wait(services: list[str], limit: float = 180):
    for service in services:
        port, start = PORTS[service], time.time()
        while True:
            try:
                socket.create_connection((service, port), timeout=2).close()
                print(f"  ok · {service}:{port}", flush=True)
                break
            except OSError:
                if time.time() - start > limit:
                    print(f"  !! {service}:{port} did not answer within {limit:.0f}s", flush=True)
                    break
                time.sleep(2)


def generate_grpc():
    GENERATED.mkdir(exist_ok=True)
    for proto in sorted(ROOT.glob("*/proto/*.proto")):
        r = subprocess.run([sys.executable, "-m", "grpc_tools.protoc", f"-I{proto.parent}",
                            f"--python_out={GENERATED}", f"--grpc_python_out={GENERATED}", proto.name],
                           capture_output=True, text=True)
        print(f"  {'ok' if r.returncode == 0 else '!!'} · {proto.relative_to(ROOT)}"
              + ("" if r.returncode == 0 else f": {r.stderr.strip()}"), flush=True)


def run(command: list[str]) -> bool:
    print("  $", " ".join(command), flush=True)
    return subprocess.run(command, cwd=ROOT).returncode == 0


def main():
    name = os.environ.get("ARCHITECTURE") or (sys.argv[1] if len(sys.argv) > 1 else "monolithic")
    arch = ARCHITECTURES[name]
    print(f"Our Cinema tests · {arch['name']}", flush=True)
    if arch["infra"] and os.environ.get("WAIT_INFRA", "1") == "1":
        title("Infrastructure")
        wait(arch["infra"])
    title("Stubs gRPC")
    generate_grpc()
    title("Checking the examples")
    results = {"verify.py": run([sys.executable, "verify.py", name])}
    title("Tests")
    for test in arch["tests"]:
        results[test] = run([sys.executable, test])
    title("Summary")
    for test_name, passed in results.items():
        print(f"  {'ok' if passed else 'FAILED'} · {test_name}", flush=True)
    sys.exit(0 if all(results.values()) else 1)


if __name__ == "__main__":
    main()
