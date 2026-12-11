"""Outras entradas da Emissão de Ingressos: a fila do RabbitMQ e do Kafka, a cópia das sessões e o endpoint gRPC."""
from __future__ import annotations

import asyncio

from comum.kafka import KAFKA, AcknowledgeType, ShareConsumer, consumidor, consumidor_compartilhado
from comum.web import json_dumps, json_loads

try:                                                   # pip install aio-pika
    from aio_pika import DeliveryMode, Message
except ImportError:
    DeliveryMode = Message = None

from nosso_cinema.emissao_ingressos.aplicacao.coreografia import GuardarReserva
from ..saida.sessoes import CopiaDasSessoes


class FilaDeCompras:
    """O mesmo evento numa fila: as instâncias disputam as mensagens, e cada uma some após o ack."""

    def __init__(self, canal, guardar: GuardarReserva):
        self.canal, self.guardar = canal, guardar

    # [livro:novo_fila]
    async def executar(self):
        fila = await self.canal.declare_queue("compra-ingressos.outbound", durable=True)
        async with fila.iterator() as mensagens:
            async for m in mensagens:
                async with m.process():                      # ack ao final: a mensagem sai da fila
                    e = json_loads(m.body)
                    await self.guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
    # [/livro:novo_fila]


class FilaDeComprasIdempotente:
    """Entrega e confirmação: o ack só sai depois de processar, e uma reentrega não repete o efeito."""

    def __init__(self, canal, guardar: GuardarReserva, processadas):
        self.canal, self.guardar, self.processadas = canal, guardar, processadas

    # [livro:fila_idempotente]
    async def executar(self):
        fila = await self.canal.declare_queue("compra-ingressos.outbound", durable=True)
        async with fila.iterator() as mensagens:
            async for m in mensagens:
                async with m.process(requeue=True):                 # sem ack, a mensagem volta para a fila
                    e = json_loads(m.body)
                    if await self.processadas.contem(e["id"]):     # reentregue depois de processada
                        continue                                    # só confirma, sem repetir o efeito
                    await self.guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
                    await self.processadas.registrar(e["id"])
    # [/livro:fila_idempotente]


# [livro:fila_prefetch]
async def fair_dispatch(canal):                         # RabbitMQ: no máximo uma mensagem sem ack por consumidor
    await canal.set_qos(prefetch_count=1)               # a próxima vai para quem terminou primeiro


def lotes_pequenos() -> ShareConsumer:                  # Kafka: o tamanho do lote faz o papel do prefetch
    return ShareConsumer({"bootstrap.servers": KAFKA["bootstrap_servers"], "group.id": "emissao-ingressos",
                          "share.acknowledgement.mode": "explicit", "max.poll.records": 5})
# [/livro:fila_prefetch]


# [livro:fila_prioridade]
async def fila_de_emissoes(canal):                      # uma fila com prioridades de 0 a 10
    return await canal.declare_queue("emissoes", durable=True, arguments={"x-max-priority": 10})


async def pedir_emissao(canal, pedido: dict, balcao: bool = False):
    await canal.default_exchange.publish(
        Message(json_dumps(pedido).encode(), delivery_mode=DeliveryMode.PERSISTENT,
                priority=9 if balcao else 1),           # a reemissão do balcão passa à frente das do site
        routing_key="emissoes")
# [/livro:fila_prioridade]


class FilaDeComprasComRecusa:
    """A fila que recusa: devolve o que falhou por um motivo passageiro e manda para a dead letter o que não tem conserto."""

    def __init__(self, canal, guardar: GuardarReserva):
        self.canal, self.guardar = canal, guardar

    # [livro:fila_recusa]
    async def executar(self):
        fila = await self.canal.declare_queue("compra-ingressos.outbound", durable=True, arguments={
            "x-queue-type": "quorum",
            "x-dead-letter-exchange": "compra-ingressos.outbound.dlx",       # para onde vão as recusadas sem volta
            "x-delivery-limit": 5})                                 # e as devolvidas vezes demais
        async with fila.iterator() as mensagens:
            async for m in mensagens:
                try:
                    e = json_loads(m.body)
                    await self.guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
                    await m.ack()                                   # processada: sai da fila
                except (KeyError, ValueError):
                    await m.reject(requeue=False)                   # malformada: tentar de novo não adianta
                except Exception:
                    await m.nack(requeue=True)                      # falha passageira: volta para a fila
    # [/livro:fila_recusa]


class FilaDeComprasKafka:
    """A mesma fila no Kafka, com um share group: as instâncias dividem os registros do tópico."""

    def __init__(self, guardar: GuardarReserva):
        self.guardar = guardar

    # [livro:novo_fila_kafka]
    async def executar(self):
        fila = consumidor_compartilhado("compra-ingressos.outbound", grupo="emissao-ingressos")   # o share group
        while True:
            for m in await asyncio.to_thread(fila.poll, 1.0):                            # um lote de registros
                if m.error():
                    continue
                e = json_loads(m.value())
                try:
                    await self.guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
                    fila.acknowledge(m, AcknowledgeType.ACCEPT)     # processado: não é entregue a mais ninguém
                except (KeyError, ValueError):
                    fila.acknowledge(m, AcknowledgeType.REJECT)     # malformado: recusado de vez, não volta
                except Exception:
                    fila.acknowledge(m, AcknowledgeType.RELEASE)    # devolvido: outra instância tenta de novo
            await asyncio.to_thread(fila.commit_sync)                                    # envia as confirmações do lote
    # [/livro:novo_fila_kafka]


class AssinaturaDeCompras:
    """O mesmo evento num Topic (publish-fanout) do RabbitMQ: o exchange copia a mensagem para a fila de cada assinante."""

    def __init__(self, canal, guardar: GuardarReserva):
        self.canal, self.guardar = canal, guardar

    # [livro:novo_topico]
    async def executar(self):
        compras = await self.canal.declare_exchange("compra-ingressos.outbound", type="topic", durable=True)
        fila = await self.canal.declare_queue("emissao-ingressos.inbound", durable=True)   # durável: guarda o que chega fora do ar
        await fila.bind(compras, routing_key="compras.CompraCriada")       # aceita curingas: "compras.#"
        async with fila.iterator() as mensagens:                                 # as instâncias disputam a fila
            async for m in mensagens:
                async with m.process():
                    e = json_loads(m.body)
                    await self.guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
    # [/livro:novo_topico]


class ConsumidorDeFilmes:
    """Database per Service: a Emissão mantém a sua cópia das sessões a partir dos eventos."""

    def __init__(self, sessoes: CopiaDasSessoes):
        self.sessoes = sessoes

    # [livro:novo_dbps]
    async def executar(self):
        async for msg in consumidor("gestao-filmes.outbound", grupo="emissao-sessoes"):
            e = msg.value
            if e["type"] in ("SessaoProgramada", "SessaoAlterada"):
                await self.sessoes.guardar(e["data"]["sessaoId"], e["data"]["sala"], e["data"]["inicio"])
            elif e["type"] == "SessaoCancelada":
                await self.sessoes.remover(e["data"]["sessaoId"])
    # [/livro:novo_dbps]


class EmissaoGrpc:
    """O endpoint que o Event Subscriber chama: a Emissão não conhece o Kafka."""

    def __init__(self, emitir):
        self.emitir = emitir

    async def EmitirIngressos(self, request, context):
        ingressos = await self.emitir.executar(request.compra_id, request.correlation_id)
        return {"ingressos": ingressos}
