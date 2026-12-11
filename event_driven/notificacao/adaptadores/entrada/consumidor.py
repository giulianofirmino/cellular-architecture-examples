"""Entrada da Notificação: assina o canal da Compra com o seu próprio grupo de consumidores."""
from __future__ import annotations

from comum.kafka import consumidor

from ...aplicacao.notificar import NotificarCompraConfirmada


# [livro:108]
# [livro:novo_pubsub_notificacao]
# Notificação: outro grupo, que lê as mesmas mensagens de forma independente
async def executar(notificar: NotificarCompraConfirmada):
    async for msg in consumidor("compra-ingressos.outbound", grupo="notificacao"):
        e = msg.value
        if e["type"] == "CompraConfirmada":
            await notificar.executar(e["data"]["clienteId"], e["data"]["compraId"])
# [/livro:novo_pubsub_notificacao]
# [/livro:108]
