"""O Kafka como Event Store: o tópico é o armazenamento, e gravar a compra é publicar os eventos.

O tópico guarda o histórico inteiro com a retenção infinita, e o Tiered Storage, pronto para
produção desde o Kafka 3.9, leva os segmentos antigos para um armazenamento de objetos.
Sem leitura por compra nem concorrência otimista: cada compra precisa de um único escritor
(os comandos são particionados pelo compraId), e quem precisa do estado relê o tópico.
"""
from __future__ import annotations

from comum.eventos import envelope
from comum.kafka import KAFKA, AIOKafkaProducer, NewTopic, admin, consumidor
from nosso_cinema.compra_ingressos.modelo import Compra

SOURCE = "compra-ingressos-msrv"


# [livro:kafka_store_topico]
# o tópico do Event Store: nada é apagado, e o histórico antigo vai para o armazenamento de objetos
async def criar_topico_do_store() -> None:
    await admin.create_topics([NewTopic(
        name="compra-ingressos.outbound", num_partitions=12, replication_factor=3,
        topic_configs={
            "retention.ms": "-1",               # retenção infinita: os eventos nunca expiram
            "retention.bytes": "-1",            # nem por tamanho
            "remote.storage.enable": "true",    # Tiered Storage: segmentos antigos no armazenamento de objetos
            "local.retention.ms": "604800000",  # nos discos dos brokers, só os últimos 7 dias
        })])
# [/livro:kafka_store_topico]


class ComprasNoTopico:
    def __init__(self):
        self.producer = AIOKafkaProducer(enable_idempotence=True, **KAFKA)
        self.estado: dict[str, Compra] = {}

    # [livro:77]
    # gravar a compra é publicar os eventos, com o compraId como chave
    async def salvar(self, compra: Compra) -> None:
        for evento in compra.eventos_pendentes:
            await self.producer.send_and_wait("compra-ingressos.outbound", key=compra.id, value=envelope(evento, SOURCE))
        compra.versao += 1
    # [/livro:77]

    # [livro:78]
    # reconstrutor: estado atual de cada compra a partir do tópico, relido desde o início
    async def reconstruir(self) -> None:
        async for msg in consumidor("compra-ingressos.outbound", grupo="reconstrutor-compras", desde_o_inicio=True):
            evento = msg.value
            compra_id = evento["data"]["compraId"]
            self.estado[compra_id] = Compra.aplicar(self.estado.get(compra_id), evento["type"], evento["data"])
    # [/livro:78]

    async def por_id(self, compra_id: str) -> Compra | None:
        return self.estado.get(compra_id)
