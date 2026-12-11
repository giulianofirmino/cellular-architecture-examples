"""Confirmar depois ou antes de processar: as garantias de entrega no Kafka e no EventStoreDB."""
from __future__ import annotations

from comum.eventstore import dados
from comum.kafka import TopicPartition, consumidor

from nosso_cinema.emissao_ingressos.aplicacao.coreografia import GuardarReserva


# [livro:confirma_depois]
async def confirmar_depois(guardar: GuardarReserva):                  # pelo menos uma vez
    compras = consumidor("compra-ingressos.outbound", grupo="emissao-ingressos", auto_commit=False)
    async for msg in compras:
        e = msg.value
        if e["type"] == "CompraCriada":
            await guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])  # se falhar...
        await compras.commit({TopicPartition(msg.topic, msg.partition): msg.offset + 1})  # ...não chega aqui: a mensagem volta
# [/livro:confirma_depois]


# [livro:confirma_antes]
async def confirmar_antes(guardar: GuardarReserva):                   # no máximo uma vez
    compras = consumidor("compra-ingressos.outbound", grupo="emissao-ingressos", auto_commit=False)
    async for msg in compras:
        await compras.commit({TopicPartition(msg.topic, msg.partition): msg.offset + 1})  # confirma primeiro
        e = msg.value
        if e["type"] == "CompraCriada":
            await guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])  # se falhar, a mensagem se perde
# [/livro:confirma_antes]


# [livro:confirma_esdb]
async def confirmar_depois_esdb(eventstore, guardar: GuardarReserva):  # persistent subscription: por mensagem
    assinatura = await eventstore.read_subscription_to_stream("emissao-ingressos", "$ce-compra")
    async for evento in assinatura:
        try:
            if evento.type == "CompraCriada":
                d = dados(evento)
                await guardar.executar(d["compraId"], d["sessaoId"], d["assentos"])
            await assinatura.ack(evento)                                # depois de processar: pelo menos uma vez
        except Exception:
            await assinatura.nack(evento, action="retry")               # o servidor entrega de novo; "park" a estaciona
# [/livro:confirma_esdb]
