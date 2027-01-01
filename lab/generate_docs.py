from __future__ import annotations

import ast
import dataclasses
import importlib
import inspect
import json
import pathlib
import re
import sys
import typing
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROTO_SERVICE: dict[str, str] = {}
sys.path[:0] = [str(ROOT), str(ROOT / "signal_driven")]
OUTPUT = ROOT / "docs" / "api"
ARCHITECTURES = json.loads((ROOT / "lab" / "architectures.json").read_text(encoding="utf-8"))
METHODS = {"get", "post", "put", "patch", "delete", "query"}
AVAILABLE_TOPIC = re.compile(r"^[a-z][a-z0-9_]*(?:[._-][a-z0-9_]+)*$")
CHANNEL = re.compile(r"^[a-z][a-z0-9_-]*\.(outbound|inbound|dls|responses|signals)(\.[a-z0-9_.-]+)?$")
PUBLISHES = {"send_and_wait", "send", "publish", "publish", "EventsInKafka", "SuperStreamProducer", "NewTopic",
           "produce", "declare_exchange", "issue", "send"}
CONSUMES = {"consumer", "consume", "subscribe", "declare_queue", "SuperStreamConsumer", "shared_consumer",
           "AIOKafkaConsumer", "subscribe", "receive", "pull_subscribe"}
CONTEXTS = {"ticket-purchase": "ticket_purchase", "movie-management": "movie_management",
             "shopping-cart": "shopping_cart", "ticket-issuance": "ticket_issuance"}


def without_empty(amount):
    if isinstance(amount, dict):
        return {k: without_empty(v) for k, v in amount.items() if v is not None}
    if isinstance(amount, list):
        return [without_empty(v) for v in amount]
    return amount


def rel(p: pathlib.Path) -> str:
    return p.relative_to(ROOT).as_posix()


def application(file: pathlib.Path, architecture: str) -> str:
    rel_arch = rel(file)
    services = ARCHITECTURES.get(architecture, {}).get("services", {})
    owners = [(len(s["folder"]), name) for name, s in services.items()
             if rel_arch == s["folder"] or rel_arch.startswith(s["folder"] + "/")]
    if owners:
        return max(owners)[1]
    parts = file.relative_to(ROOT / architecture).parts
    return parts[0] if len(parts) > 1 else file.stem


def and_service(architecture: str, app: str) -> bool:
    return app in ARCHITECTURES.get(architecture, {}).get("services", {})


def title(name: str) -> str:
    name = name.replace("-", "_")
    accents = {"management": "management", "issuance": "issuance", "showtime": "showtime", "showtimes": "showtimes", "notification": "notification",
               "cell": "cell", "abstraction": "abstraction", "presentation": "presentation", "orchestration": "orchestration",
               "detection": "detection", "recommendation": "recommendation", "occupancy": "occupancy", "charge": "charge",
               "launch": "launch", "communication": "communication", "preparation": "preparation", "patterns": "patterns",
               "adaptation": "adaptation", "transactions": "transactions", "monolith": "monolith", "interactions": "interactions",
               "antipatterns": "antipatterns"}
    name = "_".join(accents.get(p, p) for p in name.split("_"))
    acronyms = {"bff": "BFF", "vas": "VAS", "mfe": "MFE", "agt": "AGT", "inf": "INF", "a2a": "A2A", "mcp": "MCP",
              "api": "API", "rag": "RAG", "grpc": "gRPC", "acl": "ACL", "sse": "SSE"}
    return " ".join(acronyms.get(p, p[:1].upper() + p[1:] if i == 0 else p) for i, p in enumerate(name.split("_")))


def function_name(no) -> str | None:
    if isinstance(no, ast.Name):
        return no.id
    if isinstance(no, ast.Attribute):
        return no.attr
    return None


def decorator_route(dec) -> tuple[str, str] | None:
    if (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr in METHODS
            and isinstance(dec.func.value, ast.Name) and dec.func.value.id == "app"
            and dec.args and isinstance(dec.args[0], ast.Constant) and isinstance(dec.args[0].value, str)):
        return dec.func.attr, dec.args[0].value
    return None


def literal(no):
    try:
        return ast.literal_eval(no)
    except Exception:  # noqa: BLE001
        return None


def json_type(no) -> dict:
    if isinstance(no, ast.Constant):
        return {bool: {"type": "boolean"}, int: {"type": "integer"}, float: {"type": "number"},
                str: {"type": "string"}}.get(type(no.value), {})
    if isinstance(no, (ast.List, ast.ListComp, ast.Tuple)):
        return {"type": "array", "items": {}}
    if isinstance(no, (ast.Dict, ast.DictComp)):
        return object(no) if isinstance(no, ast.Dict) else {"type": "object"}
    if isinstance(no, ast.JoinedStr):
        return {"type": "string"}
    if isinstance(no, ast.Attribute) and no.attr in ("id", "svc_state", "value", "code", "code"):
        return {"type": "string"}
    if isinstance(no, ast.Attribute) and no.attr in ("cents", "amount", "total", "quantity"):
        return {"type": "integer"}
    return {}


def object(no: ast.Dict) -> dict:
    props = {}
    for k, v in zip(no.keys, no.values):
        if isinstance(k, ast.Constant) and isinstance(k.value, str):
            props[k.value] = json_type(v)
    return {"type": "object", "properties": props} if props else {"type": "object"}


class ReaderHandler(ast.NodeVisitor):
    def __init__(self):
        self.body, self.whole_body = {}, False
        self.headers, self.query = {}, {}
        self.responses: dict[int, dict] = {}
        self.json_vars: set[str] = set()
        self.forwarded: list[str] = []

    def _e_req_json(self, no) -> bool:
        return (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr == "json"
                and isinstance(no.func.value, ast.Name) and no.func.value.id in ("req", "request"))

    def _e_json_de_req(self, no) -> bool:
        if isinstance(no, ast.BoolOp):
            return any(self._e_json_de_req(v) for v in no.values)
        return self._e_req_json(no) or (isinstance(no, ast.Name) and no.id in self.json_vars)

    def visit_Assign(self, no):
        targets = no.targets[0].elts if isinstance(no.targets[0], ast.Tuple) else no.targets
        amounts = no.value.elts if isinstance(no.value, ast.Tuple) else [no.value]
        for target, amount in zip(targets, amounts):
            if isinstance(target, ast.Name) and self._e_json_de_req(amount):
                self.json_vars.add(target.id)
        self.generic_visit(no)

    def _field(self, target, key: str, required: bool):
        if self._e_json_de_req(target):
            self.body.setdefault(key, required)
        elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id in ("req",):
            if target.attr == "headers":
                self.headers.setdefault(key, required)
            elif target.attr == "query":
                self.query.setdefault(key, required)

    def visit_Subscript(self, no):
        key = literal(no.slice)
        if isinstance(key, str):
            self._field(no.value, key, True)
        self.generic_visit(no)

    def visit_Call(self, no):
        f = no.func
        if isinstance(f, ast.Attribute) and f.attr == "get" and no.args:
            key = literal(no.args[0])
            if isinstance(key, str):
                self._field(f.value, key, False)
        if (isinstance(f, ast.Name) and f.id in ("dict",)) or self._e_req_json(no):
            pass
        if any(self._e_json_de_req(a) for a in no.args) and not self._e_req_json(no):
            try:
                self.forwarded.append(ast.unparse(f))
            except Exception:  # noqa: BLE001
                pass
        name = function_name(f)
        if name == "json" and not (isinstance(f, ast.Attribute)) and no.args:
            status = 200
            for kw in no.keywords:
                if kw.arg == "status" and isinstance(literal(kw.value), int):
                    status = literal(kw.value)
            if len(no.args) > 1 and isinstance(literal(no.args[1]), int):
                status = literal(no.args[1])
            self.responses[status] = json_type(no.args[0]) or {"type": "object"}
        elif name in ("response", "Response") and no.args and isinstance(literal(no.args[0]), int):
            body = json_type(no.args[1]) if len(no.args) > 1 else None
            self.responses.setdefault(literal(no.args[0]), body)
        elif name == "html":
            self.responses.setdefault(200, {"type": "string", "x-type": "text/html"})
        self.generic_visit(no)

    def visit_Name(self, no):
        if no.id in self.json_vars:
            pass
        self.generic_visit(no)


def http_operations(file: pathlib.Path) -> list[dict]:
    try:
        tree = ast.parse(file.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    found = []
    for no in ast.walk(tree):
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in no.decorator_list:
                r = decorator_route(dec)
                if r:
                    found.append((r, no, dec.lineno))
        if (isinstance(no, ast.Call) and isinstance(no.func, ast.Call) and decorator_route(no.func)
                and no.args and isinstance(no.args[0], ast.Name) and no.args[0].id in functions):
            found.append((decorator_route(no.func), functions[no.args[0].id], no.lineno))

    ops = []
    for no in ast.walk(tree):
        if isinstance(no, ast.Dict) and no.keys:
            for k, v in zip(no.keys, no.values):
                key, amount = literal(k), literal(v)
                if (isinstance(key, tuple) and len(key) == 2 and str(key[0]).lower() in METHODS
                        and str(key[1]).startswith("/")):
                    destination = f"becomes the signal {amount[0]} `{amount[1]}`" if isinstance(amount, tuple) and len(amount) == 2 else repr(amount)
                    ops.append({"method": key[0].lower(), "path": key[1], "function": f"{key[0].lower()}_{re.sub(r'\W+', '_', key[1]).strip('_')}",
                                "line": k.lineno, "doc": f"Route of the screen that {destination}.", "comment": "",
                                "params": re.findall(r"\{(\w+)\}", key[1]), "body": {}, "headers": {}, "query": {},
                                "responses": {}, "forwarded": [], "file": rel(file)})
    for (method, path), fn, line in found:
        reader = ReaderHandler()
        for body in fn.body:
            reader.visit(body)
        params = re.findall(r"\{(\w+)\}", path)
        doc = ast.get_docstring(fn) or ""
        comment = ""
        source_lines = file.read_text(encoding="utf-8").splitlines()
        if 0 < line <= len(source_lines) and "#" in source_lines[line - 1]:
            comment = source_lines[line - 1].split("#", 1)[1].strip()
        ops.append({"method": method, "path": path, "function": fn.name, "line": line, "doc": doc,
                    "comment": comment, "params": params, "body": reader.body,
                    "headers": reader.headers, "query": reader.query, "responses": reader.responses,
                    "forwarded": reader.forwarded,
                    "file": rel(file)})
    return ops


def openapi(architecture: str, app: str, ops: list[dict], executable: bool, port: int | None) -> dict:
    arch = ARCHITECTURES.get(architecture, {"name": title(architecture)})
    paths = defaultdict(dict)
    names_used = set()
    for op in ops:
        method = op["method"]
        parameters = [{"name": p, "in": "path", "required": True, "schema": {"type": "string"}} for p in op["params"]]
        parameters += [{"name": h, "in": "header", "required": req, "schema": {"type": "string"}}
                       for h, req in op["headers"].items() if h.lower() != "content-type"]
        parameters += [{"name": q, "in": "query", "required": req, "schema": {"type": "string"}}
                       for q, req in op["query"].items()]
        summary = op["comment"] or (op["doc"].split("\n")[0] if op["doc"] else title(op["function"]))
        description = (op["doc"] + "\n\n" if op["doc"] else "") + f"Code: `{op['file']}`, line {op['line']} (`{op['function']}`)."
        if method == "query":
            description = ("**QUERY** method (RFC 10008): safe and idempotent, with the query in the body. "
                         "Swagger UI does not send QUERY yet; use curl or the equivalent POST route, when there is one.\n\n" + description)
        operation_id = op["function"]
        while operation_id in names_used:
            operation_id += "_"
        names_used.add(operation_id)
        operation = {"summary": summary, "description": description, "operationId": operation_id,
                    "tags": [op["file"].removeprefix(architecture + "/")], "parameters": parameters, "responses": {}}
        if op["body"] or method in ("post", "put", "patch", "query"):
            schema = {"type": "object", "properties": {c: {} for c in op["body"]},
                      "required": sorted(c for c, o in op["body"].items() if o)}
            if not schema["required"]:
                del schema["required"]
            if op["forwarded"] and not op["body"]:
                schema["description"] = ("The whole body goes to " + ", ".join(f"`{r}`" for r in op["forwarded"])
                                         + ": see the fields in the use case.")
            operation["requestBody"] = {"required": bool(op["body"] or op["forwarded"]),
                                       "content": {"application/json": {"schema": schema}}}
        for status, schema in sorted(op["responses"].items()):
            resp = {"description": {200: "OK", 201: "Created", 202: "Accepted: the work continues after the response",
                                    204: "No content", 400: "Invalid request", 404: "Not found",
                                    409: "Conflict", 415: "Format not accepted", 422: "Business refusal",
                                    503: "Unavailable"}.get(status, "Response")}
            if schema:
                type = "text/html" if schema.get("x-type") == "text/html" else "application/json"
                resp["content"] = {type: {"schema": {k: v for k, v in schema.items() if k != "x-type"}}}
            operation["responses"][str(status)] = resp
        if not operation["responses"]:
            operation["responses"]["200"] = {"description": "OK"}
        target = "x-query" if method == "query" else method
        paths[op["path"]][target] = operation

    if executable:
        svc_state = (f"This service runs in the lab: start it with `python cinema.py up {architecture}` and use "
                    f"**Try it out** (http://localhost:{port}).")
    elif port:
        svc_state = (f"This service starts in its own container (http://localhost:{port}) with this contract; until the "
                    "application really runs, each route answers 501 with the file and line where it is.")
    else:
        svc_state = "A pattern snippet from the book, not a deployable service: the page shows the contract and each route's file."
    doc = {
        "openapi": "3.1.0",
        "info": {"title": f"{title(app)} · {arch['name']}", "version": "1.0.0",
                 "description": f"HTTP routes of `{architecture}` · {'service' if port else 'example'} `{app}`, generated from the "
                                f"code by `lab/generate_docs.py`.\n\n{svc_state}"},
        "paths": dict(sorted(paths.items())),
        "x-executable": executable,
    }
    if port:
        doc["servers"] = [{"url": f"http://localhost:{port}",
                           "description": f"container {app}" + ("" if executable else " (answers 501 until the application runs)")}]
    return doc


def bindings(file: pathlib.Path) -> dict:
    text = file.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {}
    offers, consumes, http_outputs = set(), set(), []
    for no in ast.walk(tree):
        if isinstance(no, ast.ClassDef):
            for base in no.bases:
                name = function_name(base) or ""
                if name.endswith("Servicer") and name != "Servicer":
                    offers.add((name.removesuffix("Servicer"), rel(file), no.lineno))
        if isinstance(no, ast.Call):
            name = function_name(no.func) or ""
            if name.endswith("Stub") and name != "Stub":
                consumes.add((name.removesuffix("Stub"), rel(file), no.lineno))
            if (isinstance(no.func, ast.Attribute) and isinstance(no.func.value, ast.Name) and no.func.value.id == "http"
                    and no.func.attr in ("get", "post", "put", "patch", "delete") and no.args):
                try:
                    target = ast.unparse(no.args[0])
                except Exception:  # noqa: BLE001
                    target = "?"
                target = re.sub(r"^f?['\"]|['\"]$", "", target)
                http_outputs.append({"method": no.func.attr.upper(), "url": target, "code": f"{rel(file)}:{no.lineno}"})
    return {"grpc_offers": sorted(offers), "grpc_consumes": sorted(consumes), "http_outputs": http_outputs}


def type_schema(t) -> dict:
    origin, args = typing.get_origin(t), typing.get_args(t)
    if isinstance(t, str):
        t = {"str": str, "int": int, "float": float, "bool": bool, "datetime": "datetime"}.get(t.split("|")[0].strip(), t)
        if isinstance(t, str) and t.startswith("list"):
            return {"type": "array"}
    if t is str:
        return {"type": "string"}
    if t is int:
        return {"type": "integer"}
    if t is float:
        return {"type": "number"}
    if t is bool:
        return {"type": "boolean"}
    if t == "datetime" or getattr(t, "__name__", "") == "datetime":
        return {"type": "string", "format": "date-time"}
    if origin in (list, tuple, set, frozenset):
        return {"type": "array", "items": type_schema(args[0]) if args else {}}
    if origin is dict or t is dict:
        return {"type": "object"}
    return {}


def camel(name: str) -> str:
    p = name.split("_")
    return p[0] + "".join(x.capitalize() for x in p[1:])


def domain_events() -> dict[str, dict[str, dict]]:
    from our_cinema.common.model import DomainEvent
    result = {}
    for channel, package in CONTEXTS.items():
        module = importlib.import_module(f"our_cinema.{package}.model")
        events = {}
        for name, class_ in vars(module).items():
            if inspect.isclass(class_) and issubclass(class_, DomainEvent) and class_ is not DomainEvent \
                    and dataclasses.is_dataclass(class_) and dataclasses.fields(class_):
                tips = typing.get_type_hints(class_) if hasattr(class_, "__annotations__") else {}
                props = {camel(f.name): type_schema(tips.get(f.name, f.type)) for f in dataclasses.fields(class_)}
                events[name] = {"kind": getattr(class_, "kind", "event"), "data": {"type": "object", "properties": props},
                                 "description": (class_.__doc__ or "").strip().split("\n")[0]}
        result[channel] = events
    return result


def envelope(type: str, kind: str, data: dict) -> dict:
    return {"type": "object", "description": "Envelope CloudEvents",
            "properties": {"specversion": {"type": "string", "const": "1.0"}, "id": {"type": "string"},
                           "source": {"type": "string"}, "type": {"type": "string", "const": type},
                           "kind": {"type": "string", "const": kind}, "time": {"type": "string", "format": "date-time"},
                           "correlationid": {"type": "string"}, "datacontenttype": {"type": "string"}, "data": data},
            "required": ["specversion", "id", "source", "type", "data"]}


def protocol(call: str, text: str) -> str:
    if "SuperStream" in call or "rabbitmq_stream" in text:
        return "rabbitmq-stream"
    if call in ("declare_queue", "declare_exchange") or "aio_pika" in text or "pika" in text:
        return "amqp"
    if "nats" in text.lower() or "jetstream" in text.lower():
        return "nats"
    return "kafka"


def file_channels(file: pathlib.Path) -> list[dict]:
    text = file.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    uses = []
    input = "/input/" in rel(file) or "consumer" in file.stem

    types = []
    for no in ast.walk(tree):
        if isinstance(no, ast.Dict):
            d = {literal(k): v for k, v in zip(no.keys, no.values) if k is not None}
            if "type" in d and isinstance(literal(d["type"]), str) and re.fullmatch(r"[A-Z]\w+", literal(d["type"]) or ""):
                types.append((literal(d["type"]), literal(d.get("kind")) if "kind" in d else None, no))

    def visit(no, call: str | None):
        if isinstance(no, ast.Call):
            call = function_name(no.func) or call
            if call in PUBLISHES | CONSUMES and no.args:
                first = no.args[0]
                targets = first.elts if isinstance(first, (ast.List, ast.Tuple)) else [first]
                for target in targets:
                    if (isinstance(target, ast.Constant) and isinstance(target.value, str)
                            and AVAILABLE_TOPIC.match(target.value) and not CHANNEL.match(target.value)):
                        uses.append({"channel": target.value, "action": "send" if call in PUBLISHES else "receive",
                                     "line": target.lineno, "call": call, "protocol": protocol(call, text)})
            for child in list(no.args) + [k.value for k in no.keywords]:
                visit(child, call)
            return
        if isinstance(no, ast.Constant) and isinstance(no.value, str) and CHANNEL.match(no.value):
            action = "send" if call in PUBLISHES else "receive" if call in CONSUMES else ("receive" if input else "send")
            uses.append({"channel": no.value, "action": action, "line": no.lineno, "call": call or "",
                         "protocol": protocol(call or "", text)})
            return
        for child in ast.iter_child_nodes(no):
            visit(child, call)

    for no in tree.body:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in no.decorator_list:
                visit(dec, None)
            for body in no.body:
                visit(body, None)
        else:
            visit(no, None)

    for u in uses:
        u["file"] = rel(file)
        near = [t for t in types if abs(t[2].lineno - u["line"]) <= 3]
        u["types"] = [(t, k) for t, k, _ in near]
    return uses


def asyncapi_channels(architecture: str, app: str, uses: list[dict], domain: dict) -> dict:
    arch = ARCHITECTURES.get(architecture, {"name": title(architecture)})
    channels, operations, messages = {}, {}, {}
    servers = {}
    hosts = {"kafka": "kafka:9092", "amqp": "rabbitmq:5672", "rabbitmq-stream": "rabbitmq:5552", "nats": "nats:4222"}
    by_channel = defaultdict(list)
    for u in uses:
        by_channel[u["channel"]].append(u)
    for address, items in sorted(by_channel.items()):
        key = re.sub(r"\W", "_", address)
        context = address.split(".")[0]
        names = []
        if address.endswith(".outbound") and context in domain:
            for type, ev in domain[context].items():
                messages.setdefault(type, {"name": type, "title": type, "summary": ev["description"] or None,
                                            "payload": envelope(type, ev["kind"], ev["data"])})
                names.append(type)
        for u in items:
            for type, kind in u["types"]:
                if type not in messages:
                    messages[type] = {"name": type, "title": type,
                                       "payload": envelope(type, kind or ("command" if address.endswith(".inbound") else "event"),
                                                           {"type": "object"})}
                if type not in names:
                    names.append(type)
        if not names:
            names = ["Envelope"]
            messages.setdefault("Envelope", {"name": "Envelope", "title": "Channel message",
                                              "summary": "The message type goes in the envelope's type field.",
                                              "payload": envelope("<type>", "event", {"type": "object"})})
        for u in items:
            servers.setdefault(u["protocol"], {"host": hosts[u["protocol"]], "protocol": u["protocol"],
                                                   "description": "in the lab (compose network)"})
        channels[key] = {"address": address,
                         "messages": {n: {"$ref": f"#/components/messages/{n}"} for n in names},
                         "description": {"outbound": "Output channel: what the context publishes.",
                                         "inbound": "Input channel: commands and responses for the context.",
                                         "dls": "The application's own Dead Letter Stream."}.get((address.split(".") + [""])[1],
                                                                                 "Message flow topic.")}
        seen = set()
        for u in items:
            id_op = f"{u['action']}_{key}"
            if (id_op, u["file"]) in seen:
                continue
            seen.add((id_op, u["file"]))
            while id_op in operations:
                id_op += "_"
            operations[id_op] = {"action": u["action"], "channel": {"$ref": f"#/channels/{key}"},
                                "summary": f"{'Publishes to' if u['action'] == 'send' else 'Consumes from'} {address}",
                                "description": f"Code: `{u['file']}`, line {u['line']}"
                                               + (f" (`{u['call']}`)" if u["call"] else "") + ".",
                                "messages": [{"$ref": f"#/channels/{key}/messages/{n}"} for n in names]}
    return {"asyncapi": "3.0.0",
            "info": {"title": f"{title(app)} · {arch['name']}", "version": "1.0.0",
                     "description": f"Channels of `{architecture}/{app}`, generated from the code by `lab/generate_docs.py`. "
                                    "The output channels' events come from our_cinema's domain model."},
            "servers": servers, "channels": channels, "operations": operations,
            "components": {"messages": messages}}


def cells(architecture: str) -> tuple[dict, dict]:
    from signals import Cell, Signal
    found, described = {}, {}
    for file in sorted((ROOT / architecture).rglob("*.py")):
        if "tests" in file.parts or file.name.startswith("_"):
            continue
        module = ".".join(file.relative_to(ROOT).with_suffix("").parts)
        try:
            m = importlib.import_module(module)
        except Exception:  # noqa: BLE001
            continue
        amounts = list(vars(m).values())
        try:
            tree = ast.parse(file.read_text(encoding="utf-8"))
            for no in ast.walk(tree):
                if (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute)
                        and "Cell.named(" in (ast.get_source_segment(file.read_text(encoding="utf-8"), no) or "")):
                    passage = ast.get_source_segment(file.read_text(encoding="utf-8"), no)
                    if passage.startswith("Cell.named(") or passage.startswith("(Cell.named("):
                        try:
                            amount = eval(compile(ast.Expression(no), str(file), "eval"), vars(m))   # noqa: S307
                            if isinstance(amount, Cell):
                                amounts.append(amount)
                        except Exception:  # noqa: BLE001
                            pass
        except SyntaxError:
            pass
        for amount in amounts:
            if isinstance(amount, Cell):
                current = found.get(amount.name)
                if current is None or len(amount.emitted | amount.interests) > len(current[0].emitted | current[0].interests):
                    found[amount.name] = (amount, rel(file))
                for s in amount.messages.values():
                    described.setdefault(s.type, s)
            elif isinstance(amount, Signal) and amount.schemas:
                described.setdefault(amount.type, amount)
    return found, described


def asyncapi_cell(architecture: str, cell, file: str, described: dict, domain: dict) -> dict:
    arch = ARCHITECTURES[architecture]
    channels, operations, messages = {}, {}, {}

    def message(type: str) -> str:
        s = described.get(type)
        data = {"type": "object"}
        kind = "event"
        summary = None
        from_domain = {t: ev for evs in domain.values() for t, ev in evs.items()}
        if type in from_domain:
            data, kind, summary = from_domain[type]["data"], from_domain[type]["kind"], from_domain[type]["description"] or None
        elif re.match(r"[A-Z][a-z]+(ar|er|ir)(?=[A-Z]|$)", type):
            kind = "command"
        if s is not None:
            if s.schemas:
                version = sorted(s.schemas, key=lambda v: int(v[1:]))[-1]
                data = dict(s.schemas[version]) | {"description": f"version {version} (of {', '.join(sorted(s.schemas))})"}
            summary = s.description
            kind = s.kind or ("command" if s.produces else kind)
        messages.setdefault(type, {"name": type, "title": type, "summary": summary,
                                    "payload": envelope(type, kind, data) | {"properties": envelope(type, kind, data)["properties"]
                                                                             | {"priority": {"type": "string", "enum": ["high", "normal"]},
                                                                                "key": {"type": "string"},
                                                                                "contextgroup": {"type": "string"}}}})
        return type

    for action, types in (("send", sorted(cell.emitted)), ("receive", sorted(cell.interests))):
        for type in types:
            key = f"signal_{type}"
            channels.setdefault(key, {"address": "sdf.signals.{priority}.{kind}." + type,
                                      "parameters": {"priority": {"enum": ["high", "normal"], "default": "normal",
                                                                    "description": "signal priority"},
                                                     "kind": {"description": "signal nature: event, command, result, error..."}},
                                      "messages": {type: {"$ref": f"#/components/messages/{message(type)}"}}})
            filter = dict(cell.filters.get(type, {})) if action == "receive" else {}
            operations[f"{action}_{type}"] = {
                "action": action, "channel": {"$ref": f"#/channels/{key}"},
                "summary": ("Emits " if action == "send" else "Receives ") + type,
                "description": (f"Interest filter: `{json.dumps(filter, ensure_ascii=False)}`. " if filter else "")
                               + (f"Version read: {cell.versions.get(type)}. " if action == "receive" else "")
                               + f"Declared in `{file}`.",
                "messages": [{"$ref": f"#/channels/{key}/messages/{type}"}]}
    for w in cell.wildcards:
        operations[f"receive_wildcard_{len(operations)}"] = {
            "action": "receive", "channel": {"$ref": "#/channels/wildcard"},
            "summary": f"Receives the signals of the {w.get('contextGroup', '')} group ({w.get('kind', 'all')})",
            "description": f"Interest \\\"*\\\" declared in `{file}`."}
        channels.setdefault("wildcard", {"address": "sdf.signals.{priority}.{kind}.*",
                                      "parameters": {"priority": {}, "kind": {}}})
    return {"asyncapi": "3.0.0",
            "info": {"title": f"{cell.title or title(cell.name.replace('-', '_'))} · {arch['name']}", "version": "1.0.0",
                     "description": f"Cell `{cell.name}`" + (f" of the {cell.context_group} group" if cell.context_group else "")
                                    + f": the signals it emits and those it receives, as declared in `{file}` and "
                                    "registered in the Signal Registry. The address follows the Signal Stream ingress "
                                    "(sdf.signals.{priority}.{kind}.{type}), the same as the example "
                                    "signal_driven/nats_jetstream."},
            "servers": {"nats": {"host": "nats:4222", "protocol": "nats", "description": "NATS JetStream (SIGNAL_INBOX=nats)"},
                        "kafka": {"host": "kafka:9092", "protocol": "kafka", "description": "Kafka (SIGNAL_INBOX=kafka)"},
                        "rabbit-stream": {"host": "rabbitmq:5552", "protocol": "rabbitmq-stream",
                                          "description": "RabbitMQ Streams (SIGNAL_INBOX=rabbit-stream)"}},
            "channels": channels, "operations": operations, "components": {"messages": messages}}


def read_proto(file: pathlib.Path) -> dict:
    text = file.read_text(encoding="utf-8")
    package = re.search(r"^\s*package\s+([\w.]+);", text, re.M)
    services, messages = [], []
    comment = []
    service = message = None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("//"):
            if not re.match(r"//\s*\[/?(book|omit|so|sem)\b", s):
                comment.append(s[2:].strip())
            continue
        if m := re.match(r"service\s+(\w+)\s*\{", s):
            service = {"name": m.group(1), "description": " ".join(comment), "rpcs": []}
            services.append(service)
        elif m := re.match(r"rpc\s+(\w+)\s*\(\s*(stream\s+)?([\w.]+)\s*\)\s*returns\s*\(\s*(stream\s+)?([\w.]+)\s*\)", s):
            service["rpcs"].append({"name": m.group(1), "input": m.group(3), "stream_input": bool(m.group(2)),
                                    "output": m.group(5), "stream_output": bool(m.group(4)),
                                    "description": " ".join(comment + ([s.split("//", 1)[1].strip()] if "//" in s else []))})
        elif m := re.match(r"message\s+(\w+)\s*\{", s):
            message = {"name": m.group(1), "description": " ".join(comment), "fields": []}
            messages.append(message)
            if s.endswith("}"):
                message = None
        elif message is not None and (m := re.match(r"(repeated\s+|optional\s+)?([\w.]+)\s+(\w+)\s*=\s*(\d+)", s)):
            message["fields"].append({"type": ("repeated " if m.group(1) and "repeated" in m.group(1) else "") + m.group(2),
                                       "name": m.group(3), "number": int(m.group(4)),
                                       "description": s.split("//", 1)[1].strip() if "//" in s else ""})
        elif s == "}":
            if message is not None:
                message = None
            elif service is not None:
                service = None
        if not s.startswith("//"):
            comment = []
    return {"file": rel(file), "package": package.group(1) if package else "", "services": services,
            "messages": messages}


def proto_em_markdown(p: dict) -> str:
    lines = [f"# gRPC · `{p['file']}`", "", f"Package: `{p['package']}`. Generated by `lab/generate_docs.py`.", "",
              "To call a running service, use grpcurl or Postman, with this .proto. "
              "In the lab, the Python stubs are in `.generated/` (our_cinema_pb2, streaming_pb2...).", ""]
    for s in p["services"]:
        lines += [f"## Service {s['name']}", "", s["description"], "", "| RPC | Input | Output | Description |", "|---|---|---|---|"]
        for r in s["rpcs"]:
            e = ("stream " if r["stream_input"] else "") + r["input"]
            o = ("stream " if r["stream_output"] else "") + r["output"]
            lines.append(f"| `{r['name']}` | `{e}` | `{o}` | {r['description']} |")
        lines.append("")
    lines += ["## Messages", ""]
    for m in p["messages"]:
        lines += [f"### {m['name']}", "", m["description"], "", "| Field | Type | Nº | Description |", "|---|---|---|---|"]
        lines += [f"| `{c['name']}` | `{c['type']}` | {c['number']} | {c['description']} |" for c in m["fields"]]
        lines.append("")
    return "\n".join(lines)


def main():
    import shutil
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir(parents=True)
    domain = domain_events()
    index = {"architectures": [], "grpc": []}
    global PROTO_SERVICE
    PROTO_SERVICE = {}
    for proto in sorted(ROOT.glob("*/proto/*.proto")):
        for sv in read_proto(proto)["services"]:
            PROTO_SERVICE.setdefault(sv["name"], f"api/grpc/{proto.stem}.json")

    for name, arch in ARCHITECTURES.items():
        folder = ROOT / name
        http, messages, links = defaultdict(list), defaultdict(list), defaultdict(lambda: defaultdict(list))
        for file in sorted(folder.rglob("*.py")):
            if "tests" in file.parts:
                continue
            app = application(file, name)
            http[app] += http_operations(file)
            messages[app] += file_channels(file)
            for k, v in bindings(file).items():
                links[app][k] += v
        if name == "monolithic":
            http["monolith"] += http_operations(ROOT / "lab" / "apps" / "monolithic.py")

        apps = {s: {"name": title(s), "type": "service", "port": d["port"], "folder": d["folder"],
                    "executable": bool(d.get("executable"))} for s, d in arch.get("services", {}).items()}
        for app, ops in http.items():
            if ops:
                service = arch.get("services", {}).get(app, {})
                doc = openapi(name, app, ops, executable=bool(service.get("executable")), port=service.get("port"))
                path = OUTPUT / name / f"{app}.openapi.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(without_empty(doc), ensure_ascii=False, indent=2), encoding="utf-8")
                apps.setdefault(app, {"name": title(app), "type": "example"})["openapi"] = rel(path).removeprefix("docs/")
                apps[app]["routes"] = len(ops)
        if name in ("signal_driven", "cellular"):
            found, described = cells(name)
            for cell_name, (cell, file) in sorted(found.items()):
                app = application(ROOT / file, name)
                doc = asyncapi_cell(name, cell, file, described, domain)
                path = OUTPUT / name / f"{app}.{cell_name}.asyncapi.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(without_empty(doc), ensure_ascii=False, indent=2), encoding="utf-8")
                input = apps.setdefault(app, {"name": title(app), "type": "example"})
                input.setdefault("asyncapi", []).append({"title": cell.title or cell_name,
                                                           "file": rel(path).removeprefix("docs/"),
                                                           "signals": len(cell.emitted | cell.interests)})
        for app, uses in messages.items():
            if uses and not (name in ("signal_driven", "cellular") and app in apps and "asyncapi" in apps[app]):
                doc = asyncapi_channels(name, app, uses, domain)
                path = OUTPUT / name / f"{app}.asyncapi.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(without_empty(doc), ensure_ascii=False, indent=2), encoding="utf-8")
                apps.setdefault(app, {"name": title(app), "type": "example"}).setdefault("asyncapi", []).append(
                    {"title": title(app), "file": rel(path).removeprefix("docs/"),
                     "channels": len(doc["channels"])})
        for app, l in links.items():
            input = apps.get(app)
            if input is None:
                if not any(l.values()):
                    continue
                input = apps.setdefault(app, {"name": title(app), "type": "example"})
            if l["grpc_offers"] or l["grpc_consumes"]:
                input["grpc"] = {"offers": [{"service": s_, "proto": PROTO_SERVICE.get(s_), "code": f"{a_}:{n_}"}
                                               for s_, a_, n_ in sorted(set(l["grpc_offers"]))],
                                   "consumes": [{"service": s_, "proto": PROTO_SERVICE.get(s_), "code": f"{a_}:{n_}"}
                                               for s_, a_, n_ in sorted(set(l["grpc_consumes"]))]}
            if l["http_outputs"]:
                input["http_outputs"] = l["http_outputs"]
        index["architectures"].append({"id": name, "name": arch["name"], "description": arch["description"],
                                       "infra": arch["infra"],
                                       "applications": dict(sorted(apps.items(), key=lambda kv: (kv[1]["type"] != "service",
                                                                                          kv[1].get("port") or 0, kv[0])))})

    for proto in sorted(ROOT.glob("*/proto/*.proto")):
        p = read_proto(proto)
        base = OUTPUT / "grpc" / proto.stem
        base.parent.mkdir(parents=True, exist_ok=True)
        base.with_suffix(".json").write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        base.with_suffix(".md").write_text(proto_em_markdown(p), encoding="utf-8")
        index["grpc"].append({"file": p["file"], "json": rel(base.with_suffix(".json")).removeprefix("docs/"),
                               "markdown": rel(base.with_suffix(".md")).removeprefix("docs/"),
                               "services": [s["name"] for s in p["services"]]})

    (OUTPUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUTPUT / "README.md").write_text(readme(index), encoding="utf-8")
    total_http = sum(a.get("routes", 0) for arch in index["architectures"] for a in arch["applications"].values())
    total_async = sum(len(a.get("asyncapi", [])) for arch in index["architectures"] for a in arch["applications"].values())
    print(f"docs/api: {total_http} HTTP routes, {total_async} AsyncAPI documents, {len(index['grpc'])} gRPC protos")


def readme(index: dict) -> str:
    lines = ["# API documentation", "",
              "Generated from the code by `python cinema.py docs` (`lab/generate_docs.py`). To browse with "
              "Swagger UI and AsyncAPI, start the portal: `python cinema.py portal` and open http://localhost:8080.", ""]
    for arch in index["architectures"]:
        if not arch["applications"]:
            continue
        lines += [f"## {arch['name']}", "", "| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |", "|---|---|---|"]
        for app_id, app in arch["applications"].items():
            http = f"[{app['routes']} routes]({pathlib.Path(app['openapi']).relative_to('api').as_posix()})" if "openapi" in app else ""
            asy = ", ".join(f"[{a['title']}]({pathlib.Path(a['file']).relative_to('api').as_posix()})"
                            for a in app.get("asyncapi", []))
            where = (f" · :{app['port']}" + (" (runs)" if app.get("executable") else "")) if app.get("type") == "service" else " · example"
            lines.append(f"| {app['name']}{where} | {http} | {asy} |")
        lines.append("")
    lines += ["## gRPC", ""] + [f"- [{g['file']}]({pathlib.Path(g['markdown']).relative_to('api').as_posix()}): "
                                 + ", ".join(g["services"]) for g in index["grpc"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
