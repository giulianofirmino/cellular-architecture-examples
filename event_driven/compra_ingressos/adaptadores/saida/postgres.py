"""Repositório da Compra de Ingressos no PostgreSQL, com Outbox ou com CDC, e os prazos.

Com Outbox, o estado e os eventos pendentes vão na mesma transação, e um publicador separado
leva o outbox ao Kafka. Com CDC, o repositório só grava a tabela, e o Debezium lê o log do banco.
Nos dois casos, a porta Eventos dos casos de uso é SemPublicacao: a propagação já está garantida.
"""
from __future__ import annotations

from comum.eventos import envelope
from comum.kafka import producer
from comum.web import json_dumps, json_loads
from nosso_cinema.comum.portas import ConflitoDeVersao
from nosso_cinema.compra_ingressos.modelo import Compra

SOURCE = "compra-ingressos-msrv"


async def _gravar_compra(cx, compra: Compra) -> None:
    r = await cx.execute(
        "INSERT INTO compra (id, cliente_id, sessao_id, status, versao) VALUES ($1, $2, $3, $4, $5 + 1) "
        "ON CONFLICT (id) DO UPDATE SET status = $4, versao = $5 + 1 WHERE compra.versao = $5",
        compra.id, compra.cliente_id, compra.sessao_id, compra.situacao.value, compra.versao)
    if r.endswith(" 0"):
        raise ConflitoDeVersao(compra.id)


class ComprasComOutbox:
    def __init__(self, pool):
        self.pool = pool

    # [livro:69]
    # escritor: a compra e os seus eventos, nas duas tabelas, na mesma transação
    async def salvar(self, compra: Compra) -> None:
        async with self.pool.acquire() as cx, cx.transaction():          # os dois registros ou nenhum
            r = await cx.execute(                                         # 1. a tabela do negócio
                "INSERT INTO compra (id, cliente_id, sessao_id, status, versao) VALUES ($1, $2, $3, $4, $5 + 1) "
                "ON CONFLICT (id) DO UPDATE SET status = $4, versao = $5 + 1 WHERE compra.versao = $5",
                compra.id, compra.cliente_id, compra.sessao_id, compra.situacao.value, compra.versao)
            if r.endswith(" 0"):
                raise ConflitoDeVersao(compra.id)                         # outra transação mudou a compra antes
            for evento in compra.eventos_pendentes:                      # 2. a tabela dos eventos
                e = envelope(evento, SOURCE)
                await cx.execute(
                    "INSERT INTO outbox (id, agregado_id, tipo, topico, chave, payload) VALUES ($1, $2, $3, $4, $5, $6)",
                    e["id"], compra.id, e["type"], "compra-ingressos.outbound", compra.id, json_dumps(e))
        compra.versao += 1
    # [/livro:69]


class PublicadorDoOutbox:
    def __init__(self, pool):
        self.pool = pool

    # [livro:70]
    # publicador: processo separado, que lê os pendentes, publica e marca como enviados
    async def publicar_pendentes(self) -> int:
        pendentes = await self.pool.fetch(
            "SELECT * FROM outbox WHERE publicado_em IS NULL ORDER BY criado_em LIMIT 100")
        for e in pendentes:
            await producer.send_and_wait(e["topico"], key=e["chave"], value=json_loads(e["payload"]))
            await self.pool.execute("UPDATE outbox SET publicado_em = now() WHERE id = $1", e["id"])
        return len(pendentes)
    # [/livro:70]


class ComprasParaCdc:
    def __init__(self, pool):
        self.pool = pool

    # [livro:71]
    # aplicação: apenas a gravação no banco; o conector de CDC transforma as mudanças em eventos
    async def salvar(self, compra: Compra) -> None:
        async with self.pool.acquire() as cx:
            await _gravar_compra(cx, compra)     # INSERT na criação, UPDATE na confirmação
        compra.versao += 1
    # [/livro:71]


class PrazosPostgres:
    """Porta Agenda: o prazo de pagamento fica no banco, e o expirador o verifica."""

    def __init__(self, pool):
        self.pool = pool

    # [livro:118]
    async def agendar(self, correlacao: str, compra_id: str, em) -> None:
        await self.pool.execute("INSERT INTO prazo (compra_id, correlacao, expira_em) VALUES ($1, $2, now() + $3)",
                                compra_id, correlacao, em)                 # ex.: 10 minutos
    # [/livro:118]

    async def vencidos(self) -> list[dict]:
        return await self.pool.fetch(
            "SELECT p.compra_id, p.correlacao FROM prazo p JOIN compra c ON c.id = p.compra_id "
            "WHERE p.expira_em < now() AND c.status IN ('CRIADA', 'ASSENTOS_RESERVADOS')")
