"""Repositório da Compra de Ingressos no EventStoreDB (Event Sourcing).

Gravar a compra é acrescentar os seus eventos pendentes ao stream `compra-<id>`, com a versão
lida (concorrência otimista); carregar é reaplicar os eventos, a partir do último snapshot.
O modelo (Compra.aplicar) sabe como cada evento muda o estado; este adaptador sabe onde estão.
"""
from __future__ import annotations

from datetime import datetime, timezone

from comum.eventstore import NotFoundError, StreamState, WrongCurrentVersion, dados, novo_evento
from comum.kafka import producer
from nosso_cinema.comum.modelo import Dinheiro
from nosso_cinema.comum.portas import ConflitoDeVersao
from nosso_cinema.compra_ingressos.modelo import Compra, ItemDaCompra, Situacao, TipoDeIngresso

INTERVALO_SNAPSHOT = 50
VERSAO_PROJECAO = 3          # muda sempre que Compra.aplicar muda


class ComprasNoEventStore:
    def __init__(self, eventstore):
        self.eventstore = eventstore

    # [livro:60]
    # [livro:63]
    # [livro:74]
    # [livro:102]
    async def salvar(self, compra: Compra) -> None:
        eventos = [novo_evento(e.tipo, e.dados()) for e in compra.eventos_pendentes]   # gravar é gravar os eventos
        # [sem:63]
        # a compra nasce: o stream ainda não pode existir; depois, só grava se ninguém gravou após a versão lida
        # [/sem]
        esperada = StreamState.NO_STREAM if compra.versao == 0 else compra.versao - 1
        try:
            await self.eventstore.append_to_stream(f"compra-{compra.id}", current_version=esperada, events=eventos)
        except WrongCurrentVersion:
            raise ConflitoDeVersao(compra.id)          # outra operação gravou antes
        compra.versao += len(eventos)
        # [so:63]
        # nenhuma configuração de partições: a categoria $ce-compra reúne todos os streams compra-*
        # [/so]
    # [/livro:102]
    # [/livro:74]
    # [/livro:63]
    # [/livro:60]

    # [livro:61]
    # [livro:75]
    # [livro:100]
    async def por_id(self, compra_id: str) -> Compra | None:
        # [omitir@61,75: em streams longos, parte do último snapshot]
        snapshot = await self.ultimo_snapshot(compra_id)
        compra = self._de_estado(snapshot["estado"], snapshot["revisao"]) if snapshot else None
        inicio = snapshot["revisao"] if snapshot else -1
        # [/omitir]
        eventos, revisao = [], inicio
        try:
            # apenas os eventos posteriores ao snapshot (sem snapshot: o stream inteiro)
            for evento in await self.eventstore.get_stream(f"compra-{compra_id}",
                                                           stream_position=inicio + 1 if snapshot else None):
                eventos.append((evento.type, dados(evento)))
                revisao = evento.stream_position
        except NotFoundError:
            return compra
        for tipo, d in eventos:
            compra = Compra.aplicar(compra, tipo, d)           # o modelo diz como cada evento muda o estado
        # [omitir@61,75]
        if revisao - inicio >= INTERVALO_SNAPSHOT:             # novo snapshot a cada INTERVALO_SNAPSHOT eventos
            await self.eventstore.append_to_stream(f"compra-{compra_id}-snapshot", current_version=StreamState.ANY,
                events=novo_evento("CompraSnapshot", {"estado": self._para_estado(compra), "revisao": revisao,
                                                      "versaoProjecao": VERSAO_PROJECAO,
                                                      "criadoEm": datetime.now(timezone.utc).isoformat()}))
        # [/omitir]
        return compra

    async def ultimo_snapshot(self, compra_id: str) -> dict | None:
        try:
            for evento in await self.eventstore.get_stream(f"compra-{compra_id}-snapshot", backwards=True, limit=1):
                snapshot = dados(evento)
                if snapshot["versaoProjecao"] == VERSAO_PROJECAO:      # snapshot de outra versão é descartado
                    return snapshot                                    # {estado, revisao, ...}
        except NotFoundError:
            pass                                                       # compra ainda sem snapshot
        return None
    # [/livro:100]
    # [/livro:75]
    # [/livro:61]

    # [livro:101]
    async def limitar_snapshots(self, compra_id: str) -> None:
        """Só os snapshots recentes importam: a retenção fica nos metadados do stream."""
        await self.eventstore.set_stream_metadata(f"compra-{compra_id}-snapshot", metadata={"$maxCount": 3})
    # [/livro:101]

    # mapeamento do agregado para o snapshot (persistência: fica no adaptador, não no modelo)
    @staticmethod
    def _para_estado(c: Compra) -> dict:
        return {"id": c.id, "clienteId": c.cliente_id, "sessaoId": c.sessao_id, "cpf": c.cpf,
                "situacao": c.situacao.value,
                "itens": [{"assento": i.assento, "tipo": i.tipo.value, "valor": i.valor.centavos} for i in c.itens]}

    @staticmethod
    def _de_estado(d: dict, revisao: int) -> Compra:
        return Compra(id=d["id"], cliente_id=d["clienteId"], sessao_id=d["sessaoId"], cpf=d["cpf"],
                      situacao=Situacao(d["situacao"]), versao=revisao + 1,
                      itens=[ItemDaCompra(Dinheiro(i["valor"]), i["assento"], TipoDeIngresso(i["tipo"])) for i in d["itens"]])


class PublicadorDoEventStore:
    """A propagação, com Event Sourcing: uma assinatura entrega os eventos gravados ao Kafka."""

    def __init__(self, eventstore, checkpoints):
        self.eventstore, self.checkpoints = eventstore, checkpoints

    # [livro:76]
    async def executar(self):
        async for evento in await self.eventstore.subscribe_to_all(
                commit_position=await self.checkpoints.ler("publicador-compras"),
                filter_include=[r"compra-\d.*"], filter_by_stream_name=True):
            data = dados(evento)
            await producer.send_and_wait("compra-ingressos.outbound", key=data["compraId"],
                                         value={"type": evento.type, "id": str(evento.id), "data": data})
            await self.checkpoints.salvar("publicador-compras", evento.commit_position)   # só depois de publicar
    # [/livro:76]
