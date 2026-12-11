"""O passo de pagamento da Compra de Ingressos depois da migração para Event-Driven.

Em Request-Driven, o comando AprovarPagamento é uma chamada ao endpoint do Carrinho de Compras
(PagamentosPorCallback), e o resultado chega pelo webhook /callbacks/pagamento. Em Event-Driven, o
comando desaparece: a Compra publica AssentosReservados no seu tópico de saída e o Carrinho reage a
ele; o webhook vira um handler dos eventos que o Carrinho publica no tópico de saída dele.
"""
from __future__ import annotations

from comum.canais import consumir, publicar
from nosso_cinema.comum.modelo import novo_id

SOURCE = "compra-ingressos-msrv"


# [livro:rd_prep_ed_comando]
class EventosNoTopico:
    """Porta Eventos: a reserva vai para o tópico de saída, e o Carrinho de Compras reage a ela."""

    async def publicar(self, evento, correlacao=None):
        # antes: uma chamada POST /pagamentos ao Carrinho de Compras
        await publicar("compra-ingressos.outbound", {
            "id": novo_id(), "type": evento.tipo, "source": SOURCE,      # AssentosReservados, um fato
            "correlationid": correlacao, "data": evento.dados(),
        }, chave=evento.compra_id)
# [/livro:rd_prep_ed_comando]


def handler_de_pagamentos(conduzir, processados):
    # [livro:rd_prep_ed_handler]
    @consumir("carrinho-compras.outbound")          # antes: o webhook POST /callbacks/pagamento
    async def ao_pagamento(e):
        if e["type"] not in ("PagamentoAprovado", "PagamentoRecusado"):
            return
        if await processados.ja_processado(e["id"]):
            return                                  # idempotência, como no webhook
        await conduzir.executar(e["type"], "event" if e["type"] == "PagamentoAprovado" else "error",
                                e["data"], correlacao=e["correlationid"], mensagem_id=e["id"])
        await processados.registrar(e["id"])
    # [/livro:rd_prep_ed_handler]
    return ao_pagamento
