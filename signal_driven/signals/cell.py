from __future__ import annotations

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Mapping

from signals.signal import VERSION, Signal

LATEST = "latest"


@dataclass(frozen=True)
class Cell:
    name: str
    emitted: frozenset[str] = frozenset()
    interests: frozenset[str] = frozenset()
    filters: Mapping[str, Mapping[str, Any]] = field(default_factory=lambda: MappingProxyType({}))
    messages: Mapping[str, Signal] = field(default_factory=lambda: MappingProxyType({}))
    title: str | None = None
    context_group: str | None = None
    wildcards: tuple[Mapping[str, str], ...] = ()
    versions: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))

    @classmethod
    def named(cls, name: str, title: str | None = None) -> "Cell":
        return cls(name, title=title)

    def emits(self, *messages: str | Signal) -> "Cell":
        described = {m.type: m for m in messages if isinstance(m, Signal)}
        names = {m.type if isinstance(m, Signal) else m for m in messages}
        return replace(self, emitted=self.emitted | names,
                       messages=MappingProxyType({**self.messages, **described}))

    def in_group(self, context_group: str) -> "Cell":
        return replace(self, context_group=context_group)

    def interested_in(self, *messages: str, where: Mapping[str, Any] | None = None,
                      context_group: str | None = None, kind: str | None = None,
                      version: str = LATEST) -> "Cell":
        if "*" in messages:
            wildcard = MappingProxyType({k: v for k, v in (("contextGroup", context_group), ("kind", kind)) if v})
            self = replace(self, wildcards=self.wildcards + (wildcard,))
            messages = tuple(m for m in messages if m != "*")
        if any(isinstance(m, Signal) for m in messages):
            raise ValueError("The interest declares only the signal's name: the schema is declared by whoever emits it")
        types = set(messages)
        if version != LATEST and not VERSION.fullmatch(version):
            raise ValueError(f'version must be "latest" or follow the format "V1", "V2"...: {version}')
        filters, versions = dict(self.filters), dict(self.versions)
        for t in types:
            filters[t] = MappingProxyType(dict(where or {}))
            versions[t] = version
        return replace(self, interests=self.interests | types, filters=MappingProxyType(filters),
                       versions=MappingProxyType(versions))

    def declaration(self) -> dict[str, Any]:
        return {"app_id": self.name, "title": self.title, "contextGroup": self.context_group,
                "emits": [self.messages[t].declaration() if t in self.messages else {"type": t}
                          for t in sorted(self.emitted)],
                "consumes": [{"type": t, "filter": dict(self.filters.get(t, {})), "version": self.versions.get(t, LATEST)}
                             for t in sorted(self.interests)]
                            + [{"type": "*", **w} for w in self.wildcards]}
