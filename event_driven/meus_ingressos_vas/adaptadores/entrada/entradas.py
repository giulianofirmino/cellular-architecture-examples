"""Entradas do VAS Meus Ingressos: o consumidor dos eventos e a API para os BFFs."""
from __future__ import annotations

from comum.kafka import consumidor
from comum.web import app, json, json_loads

from ...aplicacao.consolidar import ComprasDoCliente, Consolidar


# [livro:novo_vas]
async def consumir(consolidar: Consolidar):
    async for msg in consumidor(["compra-ingressos.outbound", "emissao-ingressos.outbound"], grupo="meus-ingressos-vas"):
        await consolidar.executar(msg.value)
# [/livro:novo_vas]


def rotas(compras: ComprasDoCliente):
    # [livro:novo_vas_api]
    @app.get("/clientes/{id}/compras")
    async def compras_do_cliente(req):
        return json(await compras.do_cliente(req.params["id"]))       # o agregado pronto
    # [/livro:novo_vas_api]


# [livro:topic_rabbitmq]
async def assinar(canal, consolidar: Consolidar):                     # Durable Subscriber no RabbitMQ
    compras = await canal.declare_exchange("compra-ingressos.outbound", type="topic", durable=True)
    pagamentos = await canal.declare_exchange("carrinho-compras.outbound", type="topic", durable=True)
    fila = await canal.declare_queue("meus-ingressos.inbound", durable=True)   # durável: guarda o que chega fora do ar
    await fila.bind(compras, routing_key="compra-ingressos.#")                  # todos os eventos da compra
    await fila.bind(pagamentos, routing_key="carrinho-compras.PagamentoAprovado")  # dos pagamentos, só os aprovados
    async with fila.iterator() as mensagens:                                   # as instâncias disputam a fila
        async for m in mensagens:
            async with m.process():                                            # ack ao final
                await consolidar.executar(json_loads(m.body))                  # decide pelo type do envelope
# [/livro:topic_rabbitmq]
