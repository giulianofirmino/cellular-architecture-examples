"""Modelo da Ocupação de Sessões: quanto cada sinal soma à ocupação e o evento de cada nova agregação."""
from __future__ import annotations

from dataclasses import dataclass

from signals import Signal


@dataclass(frozen=True)
class Ocupacao:
    lugares: int = 0                             # assentos ocupados
    compras: int = 0


# [livro:sd_lugares]
# quanto cada sinal soma aos lugares ocupados; a soma em si é do banco
LUGARES = {
    "IngressosEmitidos": lambda d: len(d["ingressos"]),
    "IngressoCancelado": lambda d: -1,
}
# [/livro:sd_lugares]

# [livro:sd_agregacao_evento]
# o evento complexo de cada nova agregação: a ocupação de uma sessão, resultado de muitos sinais
OCUPACAO_CALCULADA = Signal(
    "OcupacaoCalculada",
    "A ocupação de uma sessão mudou: lugares ocupados e compras com ingressos emitidos.",
    schemas={"V1": {"type": "object", "required": ["sessaoId", "lugares", "compras"],
                    "properties": {"sessaoId": {"type": "string"}, "lugares": {"type": "integer"},
                                   "compras": {"type": "integer"}}}},
)
# [/livro:sd_agregacao_evento]
