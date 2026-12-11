"""Adaptadores da porta Eventos para os canais: o evento do domínio vira um envelope CloudEvents.

Ficam em comum/ porque toda aplicação que publica num canal faz o mesmo: monta o envelope,
escolhe a chave (o identificador do agregado, para manter a ordem) e grava.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

CHAVES = ("compra_id", "pagamento_id", "sessao_id", "filme_id")


# [livro:120]
def chave(evento) -> str:
    """A chave da mensagem é o agregado: os eventos de uma mesma compra ficam na mesma partição."""
    return next(str(getattr(evento, c)) for c in CHAVES if hasattr(evento, c))
# [/livro:120]


def envelope(evento, source: str, correlacao: str | None = None) -> dict:
    return {
        "specversion": "1.0", "kind": evento.kind, "type": evento.tipo, "id": str(uuid4()),
        "source": source, "time": datetime.now(timezone.utc).isoformat(),
        "correlationid": correlacao or chave(evento), "datacontenttype": "application/json", "data": evento.dados(),
    }


class EventosNoKafka:
    """Porta Eventos sobre um tópico do Kafka: o canal de saída da aplicação (`<contexto>.outbound`)."""

    def __init__(self, producer, topico: str, source: str):
        self.producer, self.topico, self.source = producer, topico, source

    # [livro:eventos_no_kafka]
    # [livro:120]
    async def publicar(self, evento, correlacao: str | None = None) -> None:
        await self.producer.send_and_wait(self.topico, key=chave(evento),           # mesma compra, mesma partição
                                          value=envelope(evento, self.source, correlacao))
    # [/livro:120]
    # [/livro:eventos_no_kafka]


class EventosNoCanal:
    """Porta Eventos sobre `publicar(canal, mensagem)` de comum.canais (qualquer broker)."""

    def __init__(self, publicar, canal: str, source: str):
        self.publicar_no_canal, self.canal, self.source = publicar, canal, source

    async def publicar(self, evento, correlacao: str | None = None) -> None:
        await self.publicar_no_canal(self.canal, envelope(evento, self.source, correlacao), chave=chave(evento))


class SemPublicacao:
    """Porta Eventos quando outro mecanismo já leva os eventos: Outbox, CDC ou Event Sourcing."""

    async def publicar(self, evento, correlacao: str | None = None) -> None:
        return None
