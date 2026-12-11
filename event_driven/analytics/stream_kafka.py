"""Analytics: um consumidor que chega depois e relê o histórico do stream. Só adaptador."""
from comum.kafka import consumidor


# [livro:novo_stream]
async def executar(analytics):
    async for msg in consumidor("compra-ingressos.outbound", grupo="analytics", desde_o_inicio=True):
        await analytics.registrar(msg.value)             # cada grupo guarda a sua posição
# [/livro:novo_stream]
