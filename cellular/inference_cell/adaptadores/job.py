"""Rotinas periódicas da Inference Cell: o desvio do modelo em produção."""
from __future__ import annotations

from datetime import date, timedelta

from ..aplicacao.desvio import DESVIO, psi


# [livro:ic_job]
async def verificar_desvio(predicoes, versao: str, referencia: list[float], metricas) -> float:
    """Job diário: compara os scores de ontem com os da validação do modelo, guardados com a versão."""
    hoje = date.today()
    ontem = await predicoes.scores(versao, (hoje - timedelta(days=1)).isoformat(), hoje.isoformat())
    indice = psi(referencia, ontem)
    metricas.registrar("fraudes_psi", indice, versao=versao)
    if indice > DESVIO:                                   # o comportamento mudou: hora de retreinar
        metricas.alertar("modelo de fraudes desviado", versao=versao, psi=round(indice, 3))
    return indice
# [/livro:ic_job]
