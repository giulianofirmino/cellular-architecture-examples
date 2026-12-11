"""Adaptadores da Ocupação de Sessões em Signal-Driven: guarda os sinais, responde às consultas e propaga as reduções."""
from __future__ import annotations

from signals import Cell, Signal, SignalClient

from ..aplicacao import OcupacaoAtual
from ..modelo.ocupacao import OCUPACAO_CALCULADA

# [livro:sd_ocupacao_celula]
CELULA = (Cell.named("ocupacao-sessoes").in_group("Programação")
              .emits("OcupacaoSessoes", OCUPACAO_CALCULADA)
              .interested_in("IngressosEmitidos", "IngressoCancelado")   # o que muda a ocupação
              .interested_in("ConsultarOcupacaoSessoes"))                # quem consulta: a Programação de Sessões
# [/livro:sd_ocupacao_celula]


async def conectar() -> SignalClient:
    return await SignalClient.connect(CELULA)


def receber(signals: SignalClient, sinais, ocupacao_atual: OcupacaoAtual) -> None:
    # [livro:sd_ocupacao_receber]
    async def guardar(s: Signal) -> None:
        sessao = s.get("sessaoId") or await sinais.sessao_da_compra(s.get("compraId"))   # o cancelamento só traz a compra
        await sinais.guardar(s, sessao)

    signals.on("IngressosEmitidos", guardar)
    signals.on("IngressoCancelado", guardar)

    async def consultar(c: Signal) -> None:
        ocupacao = await ocupacao_atual.executar(c.get("sessaoId"))             # a última agregação do banco
        await signals.emit(Signal.result("OcupacaoSessoes", correlationid=c.correlationid,
                                         data={"sessaoId": c.get("sessaoId"), "lugares": ocupacao.lugares,
                                               "compras": ocupacao.compras}))

    signals.on("ConsultarOcupacaoSessoes", consultar)
    # [/livro:sd_ocupacao_receber]
    signals.start()


# [livro:sd_propagar_agregacao]
async def propagar(signals: SignalClient, sinais) -> None:
    """Publicador: o banco avisa cada nova agregação, e o evento complexo é emitido."""
    async for r in sinais.novas_agregacoes():
        await signals.emit(Signal.event("OcupacaoCalculada", correlationid=r["_id"],
                                        data={"sessaoId": r["_id"], "lugares": r["lugares"], "compras": r["compras"]}))
        await sinais.marcar_emitida(r["_id"], r["agregadaEm"])             # só depois da emissão
# [/livro:sd_propagar_agregacao]


async def montar(db):
    import asyncio
    from .mongo import SinaisMongo
    signals, sinais = await conectar(), SinaisMongo(db)
    receber(signals, sinais, OcupacaoAtual(sinais))
    asyncio.create_task(propagar(signals, sinais))                       # dentro da célula, ao lado da Projection
    return signals
