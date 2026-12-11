"""Sinal: descrito na declaração e emitido como um objeto imutável que espelha o envelope CloudEvents.

A mesma classe serve aos dois momentos. Na declaração, Signal(tipo, descrição, schemas=...) descreve o sinal,
com um JSON Schema por versão ("V1", "V2"...). Na emissão, Signal.event, Signal.command e as demais fábricas
criam o sinal pela sua natureza, que define o kind.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Mapping

KINDS = frozenset({"event", "command", "result", "error", "failure", "question", "answer", "alert"})
VERSAO = re.compile(r"V[1-9][0-9]*")
TIPOS = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


def numero(versao: str) -> int:
    return int(versao[1:])


@dataclass(frozen=True)
class Signal:
    type: str
    descricao: str | None = None                 # declaração: o que o sinal significa
    schemas: Mapping[str, Mapping[str, Any]] = field(default_factory=lambda: MappingProxyType({}))   # "V1": {...}
    produz: tuple[str, ...] = ()                 # declaração de um comando: o evento, o resultado ou o erro que produz;
                                                 # um comando descrito por quem o emite, com produz, é uma ação
    kind: str | None = None                      # extensão kind: event, command, result, error, failure,
                                                 # question, answer, alert; definido pela fábrica
    data: dict[str, Any] = field(default_factory=dict)
    correlationid: str | None = None             # preenchidos pela aplicação
    key: str | None = None              # o id da entidade: a ordem vale por entidade, como em Event-Driven
    id: str | None = None                        # preenchidos pela biblioteca
    source: str | None = None
    time: datetime | None = None
    specversion: str = "1.0"                     # versão do CloudEvents
    dataschema: str | None = None                # schema da versão do sinal, preenchido pela biblioteca
    contextgroup: str | None = None              # grupo de contextos do sinal; por padrão, o da célula
    priority: str | None = None                  # extensão priority: high ou, por padrão, normal

    def __post_init__(self):
        if self.kind is not None and self.kind not in KINDS:
            raise ValueError(f"kind desconhecido: {self.kind}")
        invalidas = [v for v in self.schemas if not isinstance(v, str) or not VERSAO.fullmatch(v)]
        if invalidas:
            raise ValueError(f'{self.type}: versões devem seguir o formato "V1", "V2"...: {invalidas}')
        object.__setattr__(self, "schemas", MappingProxyType(dict(self.schemas)))
        object.__setattr__(self, "produz", tuple(self.produz))
        object.__setattr__(self, "data", dict(self.data))   # cópia: o sinal não muda depois de criado

    # a célula cria o sinal pela sua natureza
    @classmethod
    def event(cls, type: str, **campos) -> "Signal":    return cls(type, kind="event", **campos)
    @classmethod
    def command(cls, type: str, **campos) -> "Signal":  return cls(type, kind="command", **campos)
    @classmethod
    def result(cls, type: str, **campos) -> "Signal":   return cls(type, kind="result", **campos)
    @classmethod
    def error(cls, type: str, **campos) -> "Signal":    return cls(type, kind="error", **campos)
    @classmethod
    def failure(cls, type: str, **campos) -> "Signal":  return cls(type, kind="failure", **campos)
    @classmethod
    def question(cls, type: str, **campos) -> "Signal": return cls(type, kind="question", **campos)
    @classmethod
    def answer(cls, type: str, **campos) -> "Signal":   return cls(type, kind="answer", **campos)
    @classmethod
    def alert(cls, type: str, **campos) -> "Signal":    return cls(type, kind="alert", **campos)

    def get(self, chave: str) -> Any:
        return self.data.get(chave)

    # ---- declaração: descrição e schemas por versão

    @property
    def atual(self) -> str:
        """Quem emite usa sempre a versão mais recente."""
        return max(self.schemas, key=numero) if self.schemas else "V1"

    def validar(self, data: Mapping[str, Any], versao: str | None = None) -> None:
        """Verificação mínima do schema: campos obrigatórios, tipos e valores permitidos."""
        schema = self.schemas.get(versao or self.atual)
        if not schema:
            return
        faltando = [c for c in schema.get("required", []) if c not in data]
        if faltando:
            raise ValueError(f"{self.type} {versao or self.atual}: campos obrigatórios ausentes {faltando}")
        for campo, regra in schema.get("properties", {}).items():
            if campo not in data:
                continue
            if "enum" in regra and data[campo] not in regra["enum"]:
                raise ValueError(f"{self.type}: {campo} deve ser um de {regra['enum']}")
            if "type" in regra and not isinstance(data[campo], TIPOS[regra["type"]]):
                raise ValueError(f"{self.type}: {campo} deve ser {regra['type']}")

    def declaracao(self) -> dict[str, Any]:
        declaracao = {"type": self.type}
        if self.descricao:
            declaracao["description"] = self.descricao
        if self.schemas:
            declaracao["schemas"] = {v: dict(s) for v, s in sorted(self.schemas.items(), key=lambda i: numero(i[0]))}
        if self.produz:
            declaracao["produces"] = list(self.produz)
        if self.contextgroup:
            declaracao["contextGroup"] = self.contextgroup   # um comando de outro grupo, como Vendas
        return declaracao


def para_dict(signal: Signal) -> dict[str, Any]:
    """Modo estruturado do CloudEvents, com o correlationId na extensão correlationid."""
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
