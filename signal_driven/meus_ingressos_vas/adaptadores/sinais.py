"""Adaptadores do Meus Ingressos em Signal-Driven: a Projection que compõe a visão e a resposta às consultas."""
from __future__ import annotations

from signals import Cell, Signal, SignalClient

from ..modelo.visao import COMPRA_CONSOLIDADA, CONSULTAR_SESSAO, PARTES, resumo, sessao

# [livro:sd_vas_celula]
CELULA = (Cell.named("consulta-compras").in_group("Vendas")
              .emits(COMPRA_CONSOLIDADA, "ResumoCompra", CONSULTAR_SESSAO)   # o comando que enriquece a visão
              .interested_in(*PARTES)                      # Compra, Carrinho e Emissão, pela compra
              .interested_in("Sessao")                     # o resultado da consulta à Gestão de Filmes
              .interested_in("FraudeDetectada")            # Detecção de Fraudes, pelo CPF
              .interested_in("ConsultarResumoCompra"))     # quem consulta: o Checkout e Meus Ingressos
# [/livro:sd_vas_celula]


async def conectar() -> SignalClient:
    return await SignalClient.connect(CELULA)


def receber(signals: SignalClient, visao) -> None:
    # [livro:sd_vas_enriquecer]
    async def pedir_sessao(sessao_id: str, correlationid: str) -> None:   # Enricher: um comando de consulta
        await signals.emit(Signal.command("ConsultarSessao", correlationid=correlationid,
                                          data={"sessaoId": sessao_id}))

    async def receber_sessao(r: Signal) -> None:                        # o resultado é mais uma parte
        await visao.enriquecer(r.get("sessaoId"), sessao(r.data))

    signals.on("Sessao", receber_sessao)
    # [/livro:sd_vas_enriquecer]

    # [livro:sd_vas_compor]
    async def compor(s: Signal) -> None:
        chave, parte, campos = PARTES[s.type]
        await visao.compor(s.get(chave), parte, campos(s.data), s.time)   # cada sinal grava só a sua parte
        if s.type == "CompraCriada":
            await pedir_sessao(s.get("sessaoId"), s.correlationid)       # enriquece com a sessão

    for tipo in PARTES:
        signals.on(tipo, compor)
    signals.on("FraudeDetectada", lambda s: visao.marcar_suspeita(s.get("cpf")))
    # [/livro:sd_vas_compor]

    # [livro:sd_vas_consultar]
    async def consultar(c: Signal) -> None:
        await signals.emit(Signal.result("ResumoCompra", correlationid=c.correlationid,
                                         data=await visao.resumo(c.get("compraId")) or {"compraId": c.get("compraId")}))

    signals.on("ConsultarResumoCompra", consultar)
    # [/livro:sd_vas_consultar]
    signals.start()


# [livro:sd_propagar]
async def propagar(signals: SignalClient, visao) -> None:
    """Publicador: o banco avisa quando a compra tem todas as partes, e o evento complexo é emitido."""
    async for compra in visao.completas():
        await signals.emit(Signal.event("CompraConsolidada", correlationid=compra["_id"], data=resumo(compra)))
        await visao.marcar_emitida(compra["_id"])                       # só depois da emissão
# [/livro:sd_propagar]


async def montar(db):
    import asyncio
    from .mongo import VisaoMongo
    signals, visao = await conectar(), VisaoMongo(db)
    receber(signals, visao)
    asyncio.create_task(propagar(signals, visao))                       # processo à parte da Projection
    return signals
