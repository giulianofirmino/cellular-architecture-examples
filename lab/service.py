from __future__ import annotations

import importlib
import inspect
import json
import os
import pathlib
import traceback

from common.web import Response, app, json as json_response

ROOT = pathlib.Path(__file__).resolve().parents[1]
ARCHITECTURE = os.environ.get("ARCHITECTURE", "monolithic")
SERVICE = os.environ.get("SERVICE", "monolith")
FOLDER = os.environ.get("FOLDER", ARCHITECTURE)
EXECUTABLE = os.environ.get("EXECUTABLE") or None
PORTAL = os.environ.get("PORTAL", "http://localhost:8080")


def import_modules() -> tuple[list[str], dict[str, str]]:
    loaded, failures = [], {}
    base = ROOT / FOLDER
    files = sorted(base.rglob("*.py")) if base.is_dir() else []
    for file in files:
        rel = file.relative_to(ROOT)
        if "tests" in rel.parts or file.name == "__main__.py":
            continue
        module = ".".join(rel.with_suffix("").parts).removesuffix(".__init__")
        try:
            importlib.import_module(module)
            loaded.append(module)
        except Exception as error:  # noqa: BLE001
            failures[module] = f"{type(error).__name__}: {error}"
    return loaded, failures


def contracts() -> tuple[dict | None, list[dict]]:
    folder = ROOT / "docs" / "api" / ARCHITECTURE
    openapi = folder / f"{SERVICE}.openapi.json"
    asyncapis = sorted(folder.glob(f"{SERVICE}.*asyncapi.json"))
    return (json.loads(openapi.read_text(encoding="utf-8")) if openapi.exists() else None,
            [json.loads(a.read_text(encoding="utf-8")) for a in asyncapis])


def record_contract(openapi: dict):
    for path, methods in openapi.get("paths", {}).items():
        for method, op in methods.items():
            verb = "query" if method == "x-query" else method
            if verb not in ("get", "post", "put", "patch", "delete", "query"):
                continue

            async def contract(req, op=op, path=path, verb=verb):
                return json_response({
                    "status": "contract",
                    "message": "Documented route; this application does not run in the lab yet.",
                    "operation": f"{verb.upper()} {path}",
                    "code": op.get("description", "").split("Code: ")[-1].strip(),
                    "received": {"params": req.params, "query": req.query,
                                 "body": req.json() if req.body else None},
                }, status=501)
            getattr(app, verb)(path)(contract)


async def build():
    loaded, failures = import_modules()
    openapi, asyncapis = contracts()
    status, composition_error = "contract", None

    if EXECUTABLE:
        try:
            result = importlib.import_module(EXECUTABLE).build()
            if inspect.isawaitable(result):
                await result
            status = "running"
        except Exception as error:  # noqa: BLE001
            traceback.print_exc()
            composition_error = f"{type(error).__name__}: {error}"
    if status == "contract":
        app.routes.clear()
        if openapi:
            record_contract(openapi)

    @app.get("/_health")
    async def health(req):
        return json_response({
            "service": SERVICE, "architecture": ARCHITECTURE, "folder": FOLDER, "status": status,
            "description": {"running": "the application really runs: the routes call the use cases",
                          "contract": "the service's container is running with its contract; the routes answer 501 "
                                      "with each one's file, until the application runs in the lab"}[status],
            "modules": {"loaded": len(loaded), "with_pending": failures},
            "composition_error": composition_error,
            "contracts": {"openapi": "/openapi.json" if openapi else None,
                          "asyncapi": [f"/asyncapi.json?n={i + 1}" for i in range(len(asyncapis))]},
            "docs": f"{PORTAL}/#{ARCHITECTURE}/{SERVICE}",
        })

    @app.get("/openapi.json")
    async def http_contract(req):
        return json_response(openapi) if openapi else json_response({"message": "this service has no HTTP routes"}, 404)

    @app.get("/asyncapi.json")
    async def message_contract(req):
        n = int(req.query.get("n", 1)) - 1
        if 0 <= n < len(asyncapis):
            return json_response(asyncapis[n])
        return json_response({"message": "this service neither publishes nor consumes messages"}, 404)

    @app.get("/docs")
    async def docs(req):
        return Response(302, None, {"Location": f"{PORTAL}/#{ARCHITECTURE}/{SERVICE}"})

    print(f"[{SERVICE}] {status}: {len(loaded)} modules loaded, {len(failures)} with pending issues", flush=True)
    for module, reason in failures.items():
        print(f"    pending issue in {module}: {reason}", flush=True)
    return app
