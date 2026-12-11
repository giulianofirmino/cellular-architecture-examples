"""Saídas da Ocupação de Sessões no EventStoreDB: os eventos da sessão, os snapshots e a publicação."""
from __future__ import annotations

from datetime import datetime, timezone

from comum.eventstore import NotFoundError, StreamState, dados, novo_evento
from comum.kafka import producer

from ...modelo.ocupacao import Ocupacao


class EventosDaSessaoNoEventStore:
    def __init__(self, eventstore):
        self.eventstore = eventstore

    # [livro:91]
    async def ultimo_snapshot(self, sessao_id):
        try:
            for evento in await self.eventstore.get_stream(f"sessao-{sessao_id}-ocupacao", backwards=True, limit=1):
                d = dados(evento)                              # {sessaoId, ocupacao, revisao, ...}
                return Ocupacao(**d["ocupacao"]), d["revisao"]
        except NotFoundError:
            pass                                               # sessão ainda sem snapshot
        return None

    async def desde(self, sessao_id, revisao):
        # [omitir]
        try:
            eventos = await self.eventstore.get_stream(f"sessao-{sessao_id}",
                                                       stream_position=revisao + 1 if revisao >= 0 else None)
        except NotFoundError:
            return []
        # [/omitir]
        return [(e.type, dados(e), e.stream_position) for e in eventos]

    async def gravar_snapshot(self, sessao_id, ocupacao, revisao):
        await self.eventstore.append_to_stream(f"sessao-{sessao_id}-ocupacao", current_version=StreamState.ANY,
            events=novo_evento("OcupacaoCalculada", {"sessaoId": sessao_id, "ocupacao": ocupacao.__dict__,
                                                     "revisao": revisao,
                                                     "calculadaEm": datetime.now(timezone.utc).isoformat()}))
    # [/livro:91]


# [livro:92]
# publicador: assina todos os snapshots de ocupação e os emite no Kafka
async def publicar_ocupacoes(eventstore, checkpoints):
    ultimo = await checkpoints.find_one({"_id": "publicador-ocupacao"})
    snapshots = await eventstore.subscribe_to_all(
        commit_position=ultimo["posicao"] if ultimo else None,
        filter_include=[r"OcupacaoCalculada"])

    async for evento in snapshots:
        data = dados(evento)
        await producer.send_and_wait("ocupacao-sessoes.outbound", key=str(data["sessaoId"]), value=data)
        # avança o checkpoint somente depois de publicar
        await checkpoints.update_one({"_id": "publicador-ocupacao"},
                                     {"$set": {"posicao": evento.commit_position}}, upsert=True)
# [/livro:92]
