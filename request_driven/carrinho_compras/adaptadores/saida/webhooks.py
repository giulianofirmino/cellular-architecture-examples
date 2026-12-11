"""Porta Eventos do Carrinho de Compras em Request-Driven: sem canais, os resultados saem por HTTP.

Cada resultado vai à URL de retorno de quem pediu o pagamento (callback) e às URLs registradas
para o evento (webhooks), sempre assinado e com novas tentativas.
"""
from __future__ import annotations

import hmac
from datetime import datetime, timezone
from uuid import uuid4

from comum.web import json_dumps
from nosso_cinema.comum.modelo import EventoDeDominio


class NotificadorDeWebhooks:
    def __init__(self, webhooks, entregas, pagamentos, segredo_callback: bytes):
        self.webhooks, self.entregas, self.pagamentos = webhooks, entregas, pagamentos
        self.segredo_callback = segredo_callback

    async def publicar(self, evento: EventoDeDominio, correlacao: str | None = None) -> None:
        pagamento = await self.pagamentos.por_id(evento.pagamento_id)
        if pagamento and pagamento.callback:                     # quem pediu e informou a URL de retorno
            corpo = json_dumps({"pagamentoId": pagamento.id, "compraId": pagamento.compra_id,
                                "situacao": pagamento.situacao.value})
            await self._entregar(pagamento.callback, corpo, self.segredo_callback, correlacao)
        await self.notificar(evento.tipo, evento.kind, evento.dados(), correlacao)

    # [livro:22]
    # notificação de cada URL registrada
    async def notificar(self, evento, kind, dados, correlacao):
        for w in await self.webhooks.do_evento(evento):
            corpo = json_dumps({                      # mensagem no formato CloudEvents
                "specversion": "1.0", "kind": kind, "type": evento, "id": str(uuid4()),
                "source": "carrinho-compras-msrv", "correlationid": correlacao,
                "time": datetime.now(timezone.utc).isoformat(), "datacontenttype": "application/json", "data": dados,
            })
            await self._entregar(w.url, corpo, w.segredo.encode(), correlacao)

    async def _entregar(self, url, corpo, segredo: bytes, correlacao):
        assinatura = hmac.new(segredo, corpo.encode(), "sha256").hexdigest()
        await self.entregas.agendar(url=url, corpo=corpo,
                                    headers={"X-Signature": assinatura,
                                             "X-Correlation-Id": correlacao})   # com novas tentativas
    # [/livro:22]
