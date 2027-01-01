#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
ARCHITECTURES = json.loads((ROOT / "lab" / "architectures.json").read_text(encoding="utf-8"))
PORTS = {"postgres": "localhost:5432 (cinema/cinema)", "mongo": "localhost:27017", "redis": "localhost:6379",
          "kafka": "localhost:19092", "schema-registry": "http://localhost:8081",
          "eventstoredb": "http://localhost:2113", "rabbitmq": "localhost:5672 · dashboard http://localhost:15672 (guest/guest)",
          "nats": "localhost:4222 · monitoring http://localhost:8222", "mosquitto": "localhost:1883"}
BROKERS = ("nats", "kafka", "rabbit-stream")
COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def color(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def ok(t): print(color("✔ ", "32") + t)
def notice(t): print(color("! ", "33") + t)
def error(t): print(color("✘ ", "31") + t, file=sys.stderr)


def compose_base() -> list[str]:
    if shutil.which("docker") and subprocess.run(["docker", "compose", "version"], capture_output=True).returncode == 0:
        return ["docker", "compose"]
    if shutil.which("docker-compose"):
        return ["docker-compose"]
    error("Docker Compose not found. Install Docker Desktop (or Docker Engine with the compose plugin).")
    sys.exit(1)


def project(arch: str) -> str:
    return f"cinema-{arch.replace('_', '-')}"


def compose(arch: str, *args: str, broker: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if broker:
        env["SIGNAL_INBOX"] = broker
    command = compose_base() + ["-f", str((ROOT / arch / "compose.yaml").relative_to(ROOT)), *args]
    print(color("$ " + " ".join(command), "2"))
    r = subprocess.run(command, cwd=ROOT, env=env)
    if check and r.returncode != 0:
        error("The command above failed.")
        sys.exit(r.returncode)
    return r


def choose_architecture(amount: str | None) -> str:
    if amount in ARCHITECTURES:
        return amount
    if amount:
        similar = [a for a in ARCHITECTURES if amount.replace("-", "_") in a]
        if len(similar) == 1:
            return similar[0]
        error(f"Unknown architecture: {amount}. Use one of these: {', '.join(ARCHITECTURES)}")
        sys.exit(2)
    return menu_architecture()


def menu_architecture() -> str:
    print(color("\nOur Cinema architectures", "1"))
    names = list(ARCHITECTURES)
    for i, a in enumerate(names, 1):
        info = ARCHITECTURES[a]
        infra = ", ".join(info["infra"]) or "in memory"
        print(f"  {i:2}. {info['name']:<22} {color(infra, '2')}")
    while True:
        r = input("\nArchitecture number (or q to quit): ").strip().lower()
        if r in ("q", "leave", ""):
            sys.exit(0)
        if r.isdigit() and 1 <= int(r) <= len(names):
            return names[int(r) - 1]
        if r in ARCHITECTURES:
            return r


def running_projects() -> list[str]:
    r = subprocess.run(compose_base() + ["ls", "--format", "json"], capture_output=True, text=True)
    try:
        return [p["Name"] for p in json.loads(r.stdout or "[]") if p["Name"].startswith("cinema-")
                and "running" in p.get("Status", "")]
    except json.JSONDecodeError:
        return []


def cmd_list(_):
    for a, info in ARCHITECTURES.items():
        print(color(f"\n{info['name']}", "1") + color(f"  ({a}/compose.yaml)", "2"))
        print(f"  {info['description']}")
        print(f"  Infrastructure: {', '.join(info['infra']) or 'none'}")
        print(f"  Services ({len(info['services'])}, one container each):")
        for name, s in info["services"].items():
            print(f"    {name:<30} :{s['port']}  {'running' if s.get('executable') else 'contract'}  {color(s['folder'], '2')}")
        if info.get("notes"):
            print(f"  Note: {info['notes']}")
        print(color(f"  python cinema.py up {a}", "36"))


def cmd_up(a):
    arch = choose_architecture(a.architecture)
    info = ARCHITECTURES[arch]
    broker = a.broker or ("nats" if arch in ("signal_driven", "cellular") else None)
    for p in running_projects():
        if p != project(arch):
            notice(f"Stopping {p} to free the ports.")
            subprocess.run(compose_base() + ["-p", p, "down", "--remove-orphans"], cwd=ROOT)
    services = [] if not a.no_portal else info["infra"] + list(info["services"])
    compose(arch, "up", "-d", *([] if a.no_build else ["--build"]), "--remove-orphans", *services, broker=broker)
    print()
    ok(f"{info['name']} is up: {len(info['services'])} service(s), each in its own container (project {project(arch)}).")
    for name, s in info["services"].items():
        status = "running" if s.get("executable") else "contract: routes answer 501 with the path to the code"
        print(f"  {name:<30} http://localhost:{s['port']}/_health   {color(status, '2')}")
    if not a.no_portal:
        print(f"  {'docs':<30} http://localhost:8080/#{arch}")
    for s in info["infra"]:
        print(f"  {s:<30} {PORTS[s]}")
    if broker and arch in ("signal_driven", "cellular"):
        print(f"  Signal Stream: SIGNAL_INBOX={broker} (switch with --broker {'|'.join(BROKERS)})")
    if info.get("notes"):
        notice(info["notes"])
    print(f"\n  Tests: python cinema.py test {arch}    Logs: python cinema.py logs {arch} <service>")


def cmd_down(a):
    if a.all:
        targets = running_projects()
    elif a.architecture:
        targets = [project(choose_architecture(a.architecture))]
    else:
        targets = running_projects()
    if not targets:
        notice("Nothing from the lab is running.")
        return
    for p in targets:
        subprocess.run(compose_base() + ["-p", p, "down", "--remove-orphans"] + (["-v"] if a.clear else []), cwd=ROOT)
        ok(f"{p} stopped{' and its data deleted' if a.clear else ''}.")


def cmd_status(_):
    no_ar = running_projects()
    if not no_ar:
        notice("Nothing from the lab is running. Start an architecture: python cinema.py up <architecture>")
        return
    for p in no_ar:
        print(color(f"\n{p}", "1"))
        subprocess.run(compose_base() + ["-p", p, "ps", "--format", "table {{.Service}}\t{{.State}}\t{{.Ports}}"], cwd=ROOT)


def cmd_logs(a):
    arch = choose_architecture(a.architecture)
    compose(arch, "logs", "-f", "--tail", "200", *([a.service] if a.service else []), check=False)


def cmd_test(a):
    arch = choose_architecture(a.architecture)
    r = compose(arch, "--profile", "tests", "run", "--rm", "--build", "tests", check=False)
    (ok if r.returncode == 0 else error)("Checks and tests " + ("passed." if r.returncode == 0 else "failed."))
    sys.exit(r.returncode)


def cmd_shell(a):
    arch = choose_architecture(a.architecture)
    if a.service:
        compose(arch, "exec", a.service, "bash", check=False)
    else:
        compose(arch, "--profile", "tests", "run", "--rm", "--build", "tests", "bash", check=False)


def cmd_docs(a):
    r = subprocess.run([sys.executable, str(ROOT / "lab" / "generate_docs.py")], cwd=ROOT)
    if r.returncode != 0:
        notice("Could not generate with the local Python; generating inside the lab.")
        compose("monolithic", "--profile", "tests", "run", "--rm", "--build", "-v", f"{ROOT / 'docs'}:/examples/docs",
                "tests", "python", "lab/generate_docs.py")
    subprocess.run([sys.executable, str(ROOT / "lab" / "generate_compose.py")], cwd=ROOT, capture_output=True)
    ok("Documentation regenerated in docs/api (and the Dockerfiles, which copy each service's docs). "
       "With the portal running, just reload http://localhost:8080")


def cmd_generate(_):
    subprocess.run([sys.executable, str(ROOT / "lab" / "generate_compose.py")], cwd=ROOT, check=True)
    ok("compose.yaml and Dockerfile regenerated in each architecture folder.")


def cmd_portal(_):
    subprocess.run(compose_base() + ["-f", "infra/services.yaml", "-p", "cinema-docs", "up", "-d", "--build", "docs"],
                   cwd=ROOT, check=True)
    ok("Docs portal at http://localhost:8080")


def cmd_doctor(_):
    everything = True
    if not shutil.which("docker"):
        error("Docker not found: https://docs.docker.com/get-docker/")
        sys.exit(1)
    r = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True)
    if r.returncode == 0:
        ok(f"Docker {r.stdout.strip()} is running")
    else:
        error("Docker is installed, but it is not running (open Docker Desktop).")
        everything = False
    r = subprocess.run(["docker", "compose", "version", "--short"], capture_output=True, text=True)
    version = r.stdout.strip().lstrip("v")
    if r.returncode == 0:
        parts = [int(x) for x in version.split("-")[0].split(".")[:2] if x.isdigit()]
        if parts >= [2, 20]:
            ok(f"Docker Compose {version}")
        else:
            error(f"Docker Compose {version}: version 2.20 or newer is required.")
            everything = False
    else:
        error("Docker Compose v2 not found.")
        everything = False
    ok(f"Python {sys.version.split()[0]}")
    for port in (8080, 8101):
        import socket
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                notice(f"Port {port} is already in use (it may be the lab itself running).")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        notice("ANTHROPIC_API_KEY not set: only the agent examples (agentic, signal_driven, cellular) need it.")
    sys.exit(0 if everything else 1)


def menu():
    arch = menu_architecture()
    actions = [("up", "up (infrastructure + one container per service + docs)"), ("logs", "see the logs"),
             ("test", "run the checks and tests"), ("shell", "open a terminal in the tests container"),
             ("down", "stop")]
    print(color(f"\n{ARCHITECTURES[arch]['name']}", "1"))
    for i, (_, label) in enumerate(actions, 1):
        print(f"  {i}. {label}")
    r = input("What to do? [1] ").strip() or "1"
    action = actions[int(r) - 1][0] if r.isdigit() and 1 <= int(r) <= len(actions) else "up"
    broker = None
    if action == "up" and arch in ("signal_driven", "cellular"):
        b = input(f"Signal Stream broker ({'/'.join(BROKERS)}) [nats]: ").strip() or "nats"
        broker = b if b in BROKERS else "nats"
    ns = argparse.Namespace(architecture=arch, broker=broker, no_build=False, no_portal=False, service=None,
                            all=False, clear=False)
    {"up": cmd_up, "logs": cmd_logs, "test": cmd_test, "shell": cmd_shell, "down": cmd_down}[action](ns)


def main():
    p = argparse.ArgumentParser(prog="cinema", description="Our Cinema lab: starts each architecture in the book.",
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="Architectures: " + ", ".join(ARCHITECTURES))
    sub = p.add_subparsers(dest="command")
    sub.add_parser("list", help="the architectures and what each one starts").set_defaults(f=cmd_list)
    s = sub.add_parser("up", help="starts the infrastructure, one container per service and the docs portal")
    s.add_argument("architecture", nargs="?")
    s.add_argument("--broker", choices=BROKERS, help="Signal Stream broker (signal_driven and cellular); default: nats")
    s.add_argument("--no-build", action="store_true", help="does not rebuild the images")
    s.add_argument("--no-portal", action="store_true", help="does not start the docs portal")
    s.set_defaults(f=cmd_up)
    s = sub.add_parser("down", help="stops the architecture (or all of them)")
    s.add_argument("architecture", nargs="?")
    s.add_argument("--all", action="store_true")
    s.add_argument("--clear", action="store_true", help="also deletes the volumes (data)")
    s.set_defaults(f=cmd_down)
    sub.add_parser("status", help="what is running").set_defaults(f=cmd_status)
    s = sub.add_parser("logs", help="follows the logs (of all services, or of one)")
    s.add_argument("architecture", nargs="?")
    s.add_argument("service", nargs="?", help="ex.: ticket-purchase, kafka, nats; default: all")
    s.set_defaults(f=cmd_logs)
    s = sub.add_parser("test", help="checks the examples and runs the tests, in the tests container")
    s.add_argument("architecture", nargs="?")
    s.set_defaults(f=cmd_test)
    s = sub.add_parser("shell", help="opens a terminal in the tests container (or in a service)")
    s.add_argument("architecture", nargs="?")
    s.add_argument("service", nargs="?", help="a running service, e.g.: ticket-purchase")
    s.set_defaults(f=cmd_shell)
    sub.add_parser("docs", help="regenerates the API documentation (docs/api)").set_defaults(f=cmd_docs)
    sub.add_parser("generate", help="regenerates the architectures' compose.yaml and Dockerfile").set_defaults(f=cmd_generate)
    sub.add_parser("portal", help="starts only the docs portal at :8080").set_defaults(f=cmd_portal)
    sub.add_parser("doctor", help="checks whether Docker and Compose are ready").set_defaults(f=cmd_doctor)
    a = p.parse_args()
    if not a.command:
        try:
            menu()
        except (KeyboardInterrupt, EOFError):
            print()
        return
    a.f(a)


if __name__ == "__main__":
    main()
