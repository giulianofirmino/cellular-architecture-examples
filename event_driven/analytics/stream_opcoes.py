"""Stream na prática: onde o consumo começa, retenção e compactação e lag, no Kafka, no RabbitMQ e no EventStoreDB."""
from __future__ import annotations

import json
from datetime import datetime

from comum.eventstore import dados, eventstore
from comum.kafka import KAFKA, AIOKafkaConsumer, NewTopic, TopicPartition, admin, consumidor, producer
from comum.rabbitmq_stream import (RABBIT, AMQPMessage, ConsumerOffsetSpecification, MessageContext, OffsetType,
                                   SuperStreamConsumer, amqp_decoder)

try:                                                   # pip install aio-pika
    from aio_pika import Message
except ImportError:
    Message = None


# [livro:stream_inicio]
async def reprocessar_desde(analytics, instante: datetime):          # Timestamp: "desde as 10h de ontem"
    c = AIOKafkaConsumer(group_id="analytics-reprocesso", enable_auto_commit=False,
                         value_deserializer=json.loads, **KAFKA)
    await c.start()
    particoes = [TopicPartition("compra-ingressos.outbound", p) for p in range(4)]
    c.assign(particoes)
    posicoes = await c.offsets_for_times({tp: int(instante.timestamp() * 1000) for tp in particoes})
    for tp, pos in posicoes.items():
        if pos: c.seek(tp, pos.offset)                                # a primeira mensagem a partir do instante
        else: await c.seek_to_end(tp)                                 # nada depois do instante: só as novas
    async for msg in c:
        await analytics.registrar(msg.value)
# [/livro:stream_inicio]


# [livro:stream_inicio_rabbit]
async def reprocessar_desde_rabbit(analytics, instante: datetime):    # no RabbitMQ Stream, o Timestamp é um tipo de offset
    async def receber(msg: AMQPMessage, contexto: MessageContext):
        await analytics.registrar(json.loads(msg.body))

    consumidor = SuperStreamConsumer(**RABBIT, super_stream="compra-ingressos.outbound")
    await consumidor.start()
    await consumidor.subscribe(callback=receber, decoder=amqp_decoder,      # em todas as partições
                               offset_specification=ConsumerOffsetSpecification(
                                   OffsetType.TIMESTAMP, int(instante.timestamp() * 1000)))
    await consumidor.run()
# [/livro:stream_inicio_rabbit]


# [livro:stream_inicio_esdb]
async def reprocessar_desde_esdb(analytics, instante: datetime):      # o EventStoreDB não parte de um instante
    async for evento in await eventstore.subscribe_to_all(filter_include=[r"compra-.*"], filter_by_stream_name=True):
        if evento.recorded_at < instante:                             # lê do início e descarta o que é anterior
            continue
        await analytics.registrar(dados(evento))
# [/livro:stream_inicio_esdb]


# [livro:stream_retencao]
async def criar_topicos():
    await admin.create_topics([
        NewTopic("compra-ingressos.outbound", num_partitions=4, replication_factor=3,
                 topic_configs={"retention.ms": str(7 * 24 * 60 * 60 * 1000)}),   # apaga o que tem mais de 7 dias
        NewTopic("gestao-filmes.outbound", num_partitions=4, replication_factor=3,
                 topic_configs={"cleanup.policy": "compact"}),                     # guarda o último registro de cada chave
    ])


async def publicar_sessao(sessao: dict):                              # a chave é a sessão: fica o estado mais recente
    await producer.send_and_wait("gestao-filmes.outbound", key=sessao["sessaoId"], value=sessao)
# [/livro:stream_retencao]


# [livro:stream_retencao_esdb]
async def reter_carrinho(carrinho_id: str):                           # a retenção vai nos metadados de cada stream
    await eventstore.set_stream_metadata(f"carrinho-{carrinho_id}",
                                         metadata={"$maxAge": 7 * 24 * 60 * 60})   # apaga o que tem mais de 7 dias
# [/livro:stream_retencao_esdb]


# [livro:stream_lag]
async def lag(c: AIOKafkaConsumer) -> dict[int, int]:                  # quanto o grupo está atrasado em cada partição
    particoes = list(c.assignment())
    fim = await c.end_offsets(particoes)
    return {tp.partition: fim[tp] - (await c.committed(tp) or 0) for tp in particoes}
# [/livro:stream_lag]


# [livro:stream_lag_esdb]
async def atraso(grupo: str = "emissao-ingressos", origem: str = "$ce-compra") -> dict:
    info = await eventstore.get_subscription_info(grupo, origem)       # o servidor acompanha cada grupo
    return {"confirmado": info.last_checkpointed_event_position,      # até onde o grupo confirmou
            "gravado": info.last_known_event_position,                # o último evento da origem
            "em_espera": info.live_buffer_count + info.read_buffer_count,
            "estacionados": info.parked_message_count}                # os que falharam além do limite
# [/livro:stream_lag_esdb]


# [livro:stream_filtro]
async def publicar(canal, evento: dict):                              # o produtor marca o valor de filtro
    await canal.default_exchange.publish(
        Message(json.dumps(evento).encode(), headers={"x-stream-filter-value": evento["type"]}),
        routing_key="compra-ingressos.outbound")


async def consumir_confirmadas(canal, processar):                     # o consumidor pede só um tipo
    await canal.set_qos(prefetch_count=100)                           # o consumo de um stream exige prefetch
    stream = await canal.declare_queue("compra-ingressos.outbound", durable=True, arguments={"x-queue-type": "stream"})
    async with stream.iterator(arguments={"x-stream-filter": "CompraConfirmada", "x-stream-offset": "first"}) as msgs:
        async for m in msgs:
            if m.headers.get("x-stream-filter-value") == "CompraConfirmada":   # o filtro é aproximado: confere cada uma
                await processar(json.loads(m.body))
            await m.ack()
# [/livro:stream_filtro]


# [livro:stream_como_queue_topic]
def como_queue():                    # o mesmo grupo: as instâncias dividem as partições, como numa queue
    instancia_1 = consumidor("compra-ingressos.outbound", grupo="emissao-ingressos")
    instancia_2 = consumidor("compra-ingressos.outbound", grupo="emissao-ingressos")
    return instancia_1, instancia_2


def como_topic():                    # grupos diferentes: cada um recebe todas as mensagens, como num topic
    emissao = consumidor("compra-ingressos.outbound", grupo="emissao-ingressos")
    meus_ingressos = consumidor("compra-ingressos.outbound", grupo="meus-ingressos")
    return emissao, meus_ingressos


def relendo():                       # um grupo novo começa do início: a retenção guardou o histórico
    return consumidor("compra-ingressos.outbound", grupo="vendas-por-sessao", desde_o_inicio=True)
# [/livro:stream_como_queue_topic]
