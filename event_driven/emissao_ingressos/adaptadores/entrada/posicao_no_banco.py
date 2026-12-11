"""Application-Managed Offset: a Emissão de Ingressos guarda a posição no próprio banco, com o resultado."""
from __future__ import annotations

import json

from comum.kafka import KAFKA, AIOKafkaConsumer, ConsumerRebalanceListener

GRUPO = "emissao-ingressos"


class PosicaoNoBanco(ConsumerRebalanceListener):
    """Ao receber partições, a instância parte da posição que o banco guarda, e não da do broker."""

    def __init__(self, db):
        self.db, self.kafka = db, None

    # [livro:offset_no_banco]
    async def on_partitions_assigned(self, particoes):
        for tp in particoes:                                                  # retoma de onde o banco diz
            proximo = await self.db.fetchval(
                "SELECT proximo FROM posicao WHERE grupo = $1 AND topico = $2 AND particao = $3",
                GRUPO, tp.topic, tp.partition)
            if proximo is not None:
                self.kafka.seek(tp, proximo)
    # [/livro:offset_no_banco]

    async def on_partitions_revoked(self, particoes):
        pass


# [livro:offset_no_banco]

async def executar(db, guardar):
    posicao = PosicaoNoBanco(db)
    compras = AIOKafkaConsumer(group_id=GRUPO, enable_auto_commit=False,         # o broker só reparte as partições
                               value_deserializer=json.loads, **KAFKA)
    posicao.kafka = compras
    compras.subscribe(["compra-ingressos.outbound"], listener=posicao)
    await compras.start()
    async for msg in compras:
        e = msg.value
        async with db.transaction():                                          # o resultado e a posição juntos
            if e["type"] == "CompraCriada":
                await guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
            await db.execute(
                "INSERT INTO posicao (grupo, topico, particao, proximo) VALUES ($1, $2, $3, $4) "
                "ON CONFLICT (grupo, topico, particao) DO UPDATE SET proximo = EXCLUDED.proximo",
                GRUPO, msg.topic, msg.partition, msg.offset + 1)
# [/livro:offset_no_banco]
