"""Adaptador do Merge: junta dois canais em um, sem transformar. Não há modelo: o padrão é só o fluxo."""
from comum.kafka import consumidor, producer


# [livro:173]
async def executar():
    async for msg in consumidor(["filmes_outbound", "produtos_outbound"], grupo="merge-vitrine"):
        await producer.send_and_wait("vitrine", key=msg.key, value=msg.value)
# [/livro:173]
