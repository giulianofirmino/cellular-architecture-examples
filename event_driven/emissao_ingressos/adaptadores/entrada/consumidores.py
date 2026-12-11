"""Entradas da Emissão de Ingressos: os consumidores dos canais de saída de outros contextos.

Os consumidores são adaptadores: leem o canal, controlam o offset, descartam repetições e
desviam as falhas técnicas para o Dead Letter Stream. A decisão é sempre do caso de uso.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from comum.kafka import TopicPartition, consumidor, producer

from nosso_cinema.emissao_ingressos.aplicacao.coreografia import CancelarAposEstorno, EmitirAposPagamento, GuardarReserva

SOURCE = "emissao-ingressos-msrv"


# [livro:79]
# elo 1: idempotência — não conhece o domínio
def idempotente(processados, proximo):
    async def elo(evento):
        anterior = await processados.buscar(evento["id"])
        if anterior:
            return anterior.resultado                   # repetição: devolve o que já foi feito
        resultado = await proximo(evento)
        await processados.salvar(id=evento["id"], resultado=resultado, em=datetime.now(timezone.utc))
        return resultado
    return elo
# [/livro:79]


class ConsumidorDePagamentos:
    def __init__(self, emitir: EmitirAposPagamento, cancelar: CancelarAposEstorno, processados):
        self.emitir, self.cancelar = emitir, cancelar
        self.cadeia = idempotente(processados, self.tratar)           # elo 1 -> elo 2

    # [livro:116]
    # [livro:79]
    # [so:79]
    # elo 2: o handler entrega ao caso de uso — não sabe que repetições existem
    # [/so]
    async def pagamento_aprovado(self, e):
        return await self.emitir.executar(e["data"]["compraId"], e["correlationid"])   # regra no modelo
    # [/livro:79]

    async def pagamento_estornado(self, e):
        return await self.cancelar.executar(e["data"]["compraId"], e["correlationid"])

    async def tratar(self, e):
        handlers = {"PagamentoAprovado": self.pagamento_aprovado, "PagamentoEstornado": self.pagamento_estornado}
        handler = handlers.get(e["type"])
        if handler:                                      # tipos sem handler são ignorados
            return await handler(e)
    # [/livro:116]

    # [livro:84]
    # [livro:116]
    async def executar(self):
        async for msg in consumidor("carrinho-compras.outbound", grupo="emissao-ingressos"):   # um único canal de eventos
            # [sem:116]
            evento = msg.value
            try:
                await self.cadeia(evento)
            except Exception as falha:
                await desviar_para_dls(msg, falha)
            # em ambos os casos o offset avança: o fluxo principal não fica bloqueado
            # [/sem]
            # [so:116]
            await self.cadeia(msg.value)
            # [/so]
    # [/livro:116]
    # [/livro:84]


# [livro:84]
async def desviar_para_dls(msg, falha):
    evento = msg.value
    await producer.send_and_wait("emissao-ingressos.outbound.dls", key=msg.key, value={    # o DLS é da própria Emissão
        "specversion": "1.0",
        "kind": "failure",
        "type": f"{evento['type']}NaoProcessado",
        "id": str(uuid4()),
        "source": SOURCE,
        "time": datetime.now(timezone.utc).isoformat(),
        "correlationid": evento["correlationid"],
        "datacontenttype": "application/json",
        "data": {
            "failureDetails": {
                "code": getattr(falha, "code", "ERRO_INTERNO"), "message": str(falha),
                "exception": type(falha).__name__,
                "retryable": getattr(falha, "temporaria", False),
                "attempts": 1,
                "origin": {"topic": msg.topic, "partition": msg.partition, "offset": msg.offset},   # para rastrear
            },
            "originalEvent": evento,                  # evento original, intacto
        }})
# [/livro:84]


class ConsumidorDeCompras:
    """Guarda as reservas da Compra: é daqui que a emissão tira a sessão e os assentos."""

    def __init__(self, guardar: GuardarReserva):
        self.guardar = guardar

    # [livro:59]
    # [livro:64]
    # [livro:108]
    # [livro:109]
    # [livro:novo_pubsub_emissao]
    async def executar(self):
        # [so:59,64,108]
        # cada contexto lê o tópico com o seu próprio grupo; as instâncias do grupo dividem as partições
        # [/so]
        compras = consumidor("compra-ingressos.outbound", grupo="emissao-ingressos", auto_commit=False)
        async for msg in compras:
            e = msg.value
            if e["type"] == "CompraCriada":
                await self.guardar.executar(e["data"]["compraId"], e["data"]["sessaoId"], e["data"]["assentos"])
            # [sem:novo_pubsub_emissao,59,64,108]
            # confirma a próxima posição a ler somente depois de processar
            await compras.commit({TopicPartition(msg.topic, msg.partition): msg.offset + 1})
            # [/sem]
    # [/livro:novo_pubsub_emissao]
    # [/livro:109]
    # [/livro:108]
    # [/livro:64]
    # [/livro:59]
