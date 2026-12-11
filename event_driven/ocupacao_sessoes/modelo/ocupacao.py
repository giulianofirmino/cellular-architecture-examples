"""Modelo da Ocupação de Sessões (Event Reduction): a ocupação acumulada de uma sessão."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Ocupacao:
    ingressos: int = 0
    receita: int = 0                             # centavos


# [livro:91]
# redução: ocupação acumulada + evento da sessão = nova ocupação
def reduzir(ocupacao: Ocupacao, tipo: str, data: dict) -> Ocupacao:
    match tipo:
        case "IngressosEmitidos":  return Ocupacao(ocupacao.ingressos + len(data["ingressos"]),
                                                   ocupacao.receita + data.get("valor", 0))
        case "IngressoCancelado":  return Ocupacao(ocupacao.ingressos - 1, ocupacao.receita - data.get("valor", 0))
        case _:                    return ocupacao
# [/livro:91]
