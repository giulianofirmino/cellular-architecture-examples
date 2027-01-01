from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Mapping

KINDS = frozenset({"event", "command", "result", "error", "failure", "question", "answer", "alert"})
VERSION = re.compile(r"V[1-9][0-9]*")
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


def number(version: str) -> int:
    return int(version[1:])


@dataclass(frozen=True)
class Signal:
    type: str
    description: str | None = None
    schemas: Mapping[str, Mapping[str, Any]] = field(default_factory=lambda: MappingProxyType({}))
    produces: tuple[str, ...] = ()
    kind: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    correlationid: str | None = None
    key: str | None = None
    id: str | None = None
    source: str | None = None
    time: datetime | None = None
    specversion: str = "1.0"
    dataschema: str | None = None
    contextgroup: str | None = None
    priority: str | None = None

    def __post_init__(self):
        if self.kind is not None and self.kind not in KINDS:
            raise ValueError(f"unknown kind: {self.kind}")
        invalid = [v for v in self.schemas if not isinstance(v, str) or not VERSION.fullmatch(v)]
        if invalid:
            raise ValueError(f'{self.type}: versions must follow the format "V1", "V2"...: {invalid}')
        object.__setattr__(self, "schemas", MappingProxyType(dict(self.schemas)))
        object.__setattr__(self, "produces", tuple(self.produces))
        object.__setattr__(self, "data", dict(self.data))

    @classmethod
    def event(cls, type: str, **fields) -> "Signal":    return cls(type, kind="event", **fields)
    @classmethod
    def command(cls, type: str, **fields) -> "Signal":  return cls(type, kind="command", **fields)
    @classmethod
    def result(cls, type: str, **fields) -> "Signal":   return cls(type, kind="result", **fields)
    @classmethod
    def error(cls, type: str, **fields) -> "Signal":    return cls(type, kind="error", **fields)
    @classmethod
    def failure(cls, type: str, **fields) -> "Signal":  return cls(type, kind="failure", **fields)
    @classmethod
    def question(cls, type: str, **fields) -> "Signal": return cls(type, kind="question", **fields)
    @classmethod
    def answer(cls, type: str, **fields) -> "Signal":   return cls(type, kind="answer", **fields)
    @classmethod
    def alert(cls, type: str, **fields) -> "Signal":    return cls(type, kind="alert", **fields)

    def get(self, key: str) -> Any:
        return self.data.get(key)


    @property
    def current(self) -> str:
        return max(self.schemas, key=number) if self.schemas else "V1"

    def validate(self, data: Mapping[str, Any], version: str | None = None) -> None:
        schema = self.schemas.get(version or self.current)
        if not schema:
            return
        missing = [c for c in schema.get("required", []) if c not in data]
        if missing:
            raise ValueError(f"{self.type} {version or self.current}: required fields missing {missing}")
        for field, rule in schema.get("properties", {}).items():
            if field not in data:
                continue
            if "enum" in rule and data[field] not in rule["enum"]:
                raise ValueError(f"{self.type}: {field} must be one of {rule['enum']}")
            if "type" in rule and not isinstance(data[field], TYPES[rule["type"]]):
                raise ValueError(f"{self.type}: {field} must be {rule['type']}")

    def declaration(self) -> dict[str, Any]:
        declaration = {"type": self.type}
        if self.description:
            declaration["description"] = self.description
        if self.schemas:
            declaration["schemas"] = {v: dict(s) for v, s in sorted(self.schemas.items(), key=lambda i: number(i[0]))}
        if self.produces:
            declaration["produces"] = list(self.produces)
        if self.contextgroup:
            declaration["contextGroup"] = self.contextgroup
        return declaration


def para_dict(signal: Signal) -> dict[str, Any]:
    envelope = {"specversion": signal.specversion, "kind": signal.kind, "type": signal.type,
                "id": signal.id, "source": signal.source,
                "time": signal.time.isoformat() if signal.time else None,
                "correlationid": signal.correlationid, "key": signal.key,
                "dataschema": signal.dataschema,
                "contextgroup": signal.contextgroup, "priority": signal.priority,
                "datacontenttype": "application/json", "data": signal.data}
    return {k: v for k, v in envelope.items() if v is not None}


def para_json(signal: Signal) -> str:
    return json.dumps(para_dict(signal), ensure_ascii=False)


def de_json(raw: str | bytes) -> Signal:
    e = json.loads(raw)
    return Signal(e["type"], kind=e["kind"], data=e.get("data", {}), correlationid=e.get("correlationid"),
                  key=e.get("key"), id=e.get("id"), source=e.get("source"),
                  time=datetime.fromisoformat(e["time"]) if e.get("time") else None,
                  specversion=e.get("specversion", "1.0"), dataschema=e.get("dataschema"),
                  contextgroup=e.get("contextgroup"), priority=e.get("priority"))
