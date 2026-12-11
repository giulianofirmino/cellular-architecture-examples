"""Composição da Compra de Ingressos (Command-Driven).

O mesmo núcleo dos outros estilos: só as portas mudam. Comandos vão para as caixas de entrada de
quem os executa, com a caixa de entrada da Compra no `replyto`; os eventos voltam para
`compra-ingressos.inbound`; e a resposta da própria Compra vai só para a caixa de entrada de quem a pediu.
"""
from __future__ import annotations

from comum.caixas import AgendaNaCaixa, Caixas, ComandosNasCaixas, Remetentes, RespostasAoRemetente
from nosso_cinema.compra_ingressos.aplicacao import (CancelarCompra, ConcluirCompra, ConduzirCompra,
                                                        ConfirmarCompra, CriarCompra, ReservarAssentos)

from .adaptadores.entrada.caixa import RESPOSTAS, SOURCE, CaixaDaCompra


def montar(canal, compras, processos, gestao_filmes):
    caixas, remetentes = Caixas(canal), Remetentes()
    respostas = RespostasAoRemetente(caixas, remetentes, SOURCE)        # a quem pediu a compra, e só a ele
    conduzir = ConduzirCompra(processos, compras, ComandosNasCaixas(caixas, SOURCE, RESPOSTAS),
                              AgendaNaCaixa(caixas, RESPOSTAS, SOURCE),
                              ConfirmarCompra(compras, respostas), ConcluirCompra(compras, respostas),
                              CancelarCompra(compras, respostas))
    return CaixaDaCompra(CriarCompra(compras, respostas, gestao_filmes),
                         ReservarAssentos(compras, respostas, gestao_filmes), conduzir, caixas, remetentes)
