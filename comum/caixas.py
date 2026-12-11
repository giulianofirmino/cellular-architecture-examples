"""Adaptadores do estilo Command-Driven: as caixas de entrada (RabbitMQ).

Cada aplicação tem uma caixa de entrada, `<contexto>.inbound`, por onde chegam os comandos e também
os eventos dos comandos que ela enviou. Quem envia um comando informa a sua caixa de entrada no
atributo `replyto`. O que o comando produz, um evento ou um erro, volta só para essa caixa: não há
Event Store nem eventos publicados para outros interessados. Só os comandos de consulta voltam com um
`result`, com os dados pedidos.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid4, uuid5

from comum.eventos import envelope
from comum.web import http, json_dumps

try:                                                   # pip install aio-pika
    from aio_pika import DeliveryMode, Message
except ImportError:
    DeliveryMode = Message = None


def comando(tipo: str, dados: dict, correlacao: str | None, source: str, responder_a: str | None = None) -> dict:
    """O comando, com a `key` e o `replyto`: a caixa de entrada de quem pediu."""
    c = {"specversion": "1.0", "kind": "command", "type": tipo, "id": str(uuid4()), "source": source,
         "key": str(uuid5(NAMESPACE_URL, f"{correlacao}:{tipo}")),
         "time": datetime.now(timezone.utc).isoformat(), "correlationid": correlacao,
         "datacontenttype": "application/json", "data": dados}
    if responder_a:
        c["replyto"] = responder_a
    return c


class Caixas:
    """Publica nas caixas de entrada."""

    def __init__(self, canal):
        self.canal = canal                                # canal AMQP (aio-pika)

    # [livro:139b]
    async def enviar(self, caixa: str, mensagem: dict, prioridade: int = 0, atraso: float = 0) -> None:
        await self.canal.default_exchange.publish(
            Message(json_dumps(mensagem).encode(), priority=prioridade, delivery_mode=DeliveryMode.PERSISTENT,
                    headers={"x-delay": int(atraso * 1000)} if atraso else None),
            routing_key=caixa)
    # [/livro:139b]


class ComandosNasCaixas:
    """Porta Comandos: o comando vai para a caixa de entrada de quem executa, com a caixa de entrada de quem pede."""

    def __init__(self, caixas: Caixas, source: str, respostas: str):
        self.caixas, self.source, self.respostas = caixas, source, respostas

    async def enviar(self, destino: str, tipo: str, dados: dict, correlacao: str | None = None) -> None:
        await self.caixas.enviar(f"{destino}.inbound", comando(tipo, dados, correlacao, self.source, self.respostas))


class AgendaNaCaixa:
    """Porta Agenda: o aviso de prazo é uma mensagem atrasada para a própria caixa de entrada."""

    def __init__(self, caixas: Caixas, caixa: str, source: str):
        self.caixas, self.caixa, self.source = caixas, caixa, source

    async def agendar(self, correlacao: str, compra_id: str, em) -> None:
        aviso = {**comando("PrazoExpirado", {"compraId": compra_id}, correlacao, self.source), "kind": "event"}
        await self.caixas.enviar(self.caixa, aviso, atraso=em.total_seconds())


# [livro:cd_reply_inbox]
class Remetentes:
    """Guarda, por correlationid, a caixa de entrada de quem pediu (em produção, no banco da aplicação)."""

    def __init__(self):
        self._pedidos: dict[str, tuple[str, str]] = {}

    def guardar(self, comando: dict) -> None:
        if comando.get("replyto"):
            self._pedidos[comando["correlationid"]] = (comando["replyto"], comando["id"])

    def pedido(self, correlacao: str) -> tuple[str, str] | None:
        return self._pedidos.get(correlacao)              # (caixa de entrada, id do comando)


class RespostasAoRemetente:
    """Porta Eventos: o evento produzido por um comando volta só para quem o pediu: à caixa de entrada de
    uma aplicação de domínio ou, quando quem pediu é um BFF, que só tem canal de saída, ao seu webhook."""

    def __init__(self, caixas: Caixas, remetentes: Remetentes, source: str):
        self.caixas, self.remetentes, self.source = caixas, remetentes, source

    async def publicar(self, evento, correlacao: str | None = None) -> None:
        pedido = self.remetentes.pedido(correlacao)
        if pedido is None:
            return                                        # ninguém pediu: não há a quem responder
        caixa, comando_id = pedido
        r = {**envelope(evento, self.source, correlacao), "inreplyto": comando_id}   # kind: event ou error
        if caixa.startswith("http"):                      # o BFF não tem caixa de entrada: envia ao webhook
            await http.post(caixa, json=r, headers={"X-Correlation-Id": correlacao})
        else:
            await self.caixas.enviar(caixa, r, prioridade=1)    # o evento passa à frente dos comandos
# [/livro:cd_reply_inbox]


def mensagem_de_falha(cmd: dict, falha: Exception, source: str) -> dict:
    """kind: failure, com os detalhes técnicos e o comando original (ver "Como diferenciar pela mensagem")."""
    return {"specversion": "1.0", "kind": "failure", "type": f"{cmd['type']}Falhou", "id": str(uuid4()),
            "source": source, "time": datetime.now(timezone.utc).isoformat(), "correlationid": cmd["correlationid"],
            "datacontenttype": "application/json", "data": {"failureDetails": {"code": getattr(falha, "codigo", type(falha).__name__), "message": str(falha),
                                        "retryable": getattr(falha, "temporaria", False)},
                     "originalCommand": cmd}}
