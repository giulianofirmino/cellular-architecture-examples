"""Conduzir a compra: o caso de uso da orquestração (Orchestration Control, SAGA).

Recebe cada resultado do fluxo, pergunta ao modelo (ProcessoDeCompra) o que fazer e envia os
comandos pela porta Comandos. O mesmo código serve à orquestração por HTTP, por comandos num
canal ou por sinais: só o adaptador da porta muda.
"""
from __future__ import annotations

from ..modelo import PRAZO_DA_ETAPA, ProcessoDeCompra
from .compra import CancelarCompra, ConcluirCompra, ConfirmarCompra
from .portas import Agenda, Comandos, Compras, Processos


class ConduzirCompra:
    def __init__(self, processos: Processos, compras: Compras, comandos: Comandos, agenda: Agenda,
                 confirmar: ConfirmarCompra, concluir: ConcluirCompra, cancelar: CancelarCompra):
        self.processos, self.compras, self.comandos, self.agenda = processos, compras, comandos, agenda
        self.confirmar, self.concluir, self.cancelar = confirmar, concluir, cancelar

    # [livro:conduzir_compra]
    async def executar(self, tipo: str, kind: str, dados: dict, correlacao: str,
                       mensagem_id: str | None = None) -> None:
        compra_id = dados["compraId"]
        processo = await self.processos.por_id(correlacao) or ProcessoDeCompra(id=correlacao, compra_id=compra_id)
        decisao = processo.avancar(tipo, kind, mensagem_id)
        await self.processos.salvar(processo)                              # estado do fluxo persistido
        if decisao.cancelar:
            await self.cancelar.executar(compra_id, motivo=tipo, correlacao=correlacao)
        if decisao.confirmar:
            await self.confirmar.executar(compra_id, correlacao=correlacao)
        if decisao.concluir:
            await self.concluir.executar(compra_id, correlacao=correlacao)
        compra = await self.compras.por_id(compra_id)
        for passo in decisao.passos:
            await self.comandos.enviar(passo.contexto, passo.comando,
                                       {"compraId": compra_id, "sessaoId": compra.sessao_id,
                                        "assentos": compra.assentos, "valor": compra.valor.centavos},
                                       correlacao)
            await self.agenda.agendar(correlacao, compra_id, em=PRAZO_DA_ETAPA)   # prazo da etapa
    # [/livro:conduzir_compra]
