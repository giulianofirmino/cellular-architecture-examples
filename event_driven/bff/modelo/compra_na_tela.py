"""Delivery Model do BFF em Event-Driven: a compra como a tela a acompanha.

A consistência eventual é assumida no próprio modelo: a tela mostra a situação e a hora da
última atualização, e "PROCESSANDO" é um estado legítimo.
"""
from __future__ import annotations

# [livro:novo_bff_projection]
SITUACAO = {"CompraConfirmada": "AGUARDANDO_INGRESSOS", "IngressosEmitidos": "CONCLUIDA",
            "EmissaoRecusada": "RECUSADA", "CompraCancelada": "CANCELADA"}
# [/livro:novo_bff_projection]
PROCESSANDO = "PROCESSANDO"
