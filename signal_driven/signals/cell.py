"""Declaração do contexto: nome físico, sinais emitidos, interesses e grupo de contextos.
Na Signal-Driven, quem se declara é o contexto, e não a aplicação que o implementa."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Mapping

from signals.signal import VERSAO, Signal

LATEST = "latest"                                # sem versão: a célula lê sempre a mais recente


@dataclass(frozen=True)
class Cell:
    name: str                                    # nome físico do contexto, ex.: emissao-ingressos
    emitted: frozenset[str] = frozenset()        # sinais que o contexto emite
    interests: frozenset[str] = frozenset()      # sinais que interessam ao contexto
    filters: Mapping[str, Mapping[str, Any]] = field(default_factory=lambda: MappingProxyType({}))
    messages: Mapping[str, Signal] = field(default_factory=lambda: MappingProxyType({}))   # descrição e versões
    title: str | None = None                     # nome lógico, ex.: Emissão de Ingressos
    context_group: str | None = None             # grupo de contextos, ex.: Vendas
    wildcards: tuple[Mapping[str, str], ...] = ()  # interesse "*", filtrado pelo grupo de contextos e pelo kind
    versions: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))   # versão lida de cada sinal

    @classmethod
    def named(cls, name: str, title: str | None = None) -> "Cell":
        return cls(name, title=title)

    def emits(self, *mensagens: str | Signal) -> "Cell":
        # cada sinal pode ser só o nome ou a descrição completa, com os schemas de cada versão:
        # quem emite é o dono do contrato, e só ele descreve o sinal
        descritas = {m.type: m for m in mensagens if isinstance(m, Signal)}
        nomes = {m.type if isinstance(m, Signal) else m for m in mensagens}
        return replace(self, emitted=self.emitted | nomes,
                       messages=MappingProxyType({**self.messages, **descritas}))

    def in_group(self, context_group: str) -> "Cell":
        return replace(self, context_group=context_group)

    def interested_in(self, *mensagens: str, where: Mapping[str, Any] | None = None,
                      context_group: str | None = None, kind: str | None = None,
                      version: str = LATEST) -> "Cell":
        # version: a versão do schema que a célula lê, como "V1"; sem ela, vale a mais recente ("latest")
        # where restringe o interesse pelo conteúdo do sinal, ex.: where={"canal": "aplicativo"}
        # o interesse declara só o nome: o schema é de quem emite, e o registry o serve na versão lida
        # "*": os sinais de um grupo de contextos, filtrados pelo kind. Com kind="command", as ações do grupo,
        # que a aplicação pode acionar, e o que elas produzem; com outro kind, os sinais dessa natureza do grupo.
        # O filtro usa atributos do próprio sinal, e não a origem: quem recebe continua sem conhecer quem emite
        if "*" in mensagens:
            curinga = MappingProxyType({k: v for k, v in (("contextGroup", context_group), ("kind", kind)) if v})
            self = replace(self, wildcards=self.wildcards + (curinga,))
            mensagens = tuple(m for m in mensagens if m != "*")
        if any(isinstance(m, Signal) for m in mensagens):
            raise ValueError("O interesse declara só o nome do sinal: o schema é declarado por quem o emite")
        types = set(mensagens)
        if version != LATEST and not VERSAO.fullmatch(version):
            raise ValueError(f'version deve ser "latest" ou seguir o formato "V1", "V2"...: {version}')
        filtros, versoes = dict(self.filters), dict(self.versions)
        for t in types:
            filtros[t] = MappingProxyType(dict(where or {}))
            versoes[t] = version
        return replace(self, interests=self.interests | types, filters=MappingProxyType(filtros),
                       versions=MappingProxyType(versoes))

    def declaration(self) -> dict[str, Any]:
        """Declaração enviada ao Signal Registry na conexão."""
        return {"app_id": self.name, "title": self.title, "contextGroup": self.context_group,
                "emits": [self.messages[t].declaracao() if t in self.messages else {"type": t}
                          for t in sorted(self.emitted)],
                "consumes": [{"type": t, "filter": dict(self.filters.get(t, {})), "version": self.versions.get(t, LATEST)}
                             for t in sorted(self.interests)]
                            + [{"type": "*", **w} for w in self.wildcards]}
