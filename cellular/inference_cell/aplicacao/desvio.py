"""Monitoramento do modelo em produção: o desvio da distribuição dos scores (PSI)."""
from __future__ import annotations

import bisect
import math

DESVIO = 0.2                                              # acima disso, a distribuição mudou de forma relevante


# [livro:ic_psi]
def psi(referencia: list[float], atual: list[float], faixas: int = 10) -> float:
    """Population Stability Index: o quanto os scores de hoje se afastaram dos da validação do modelo."""
    limites = [i / faixas for i in range(1, faixas)]
    def proporcoes(valores):
        contagem = [0] * faixas
        for v in valores:
            contagem[bisect.bisect_right(limites, v)] += 1
        return [max(c / len(valores), 1e-4) for c in contagem]   # evita log de zero
    r, a = proporcoes(referencia), proporcoes(atual)
    return sum((x - y) * math.log(x / y) for x, y in zip(a, r))
# [/livro:ic_psi]
