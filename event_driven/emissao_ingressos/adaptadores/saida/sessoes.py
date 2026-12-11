"""Saídas da Emissão de Ingressos no seu PostgreSQL: a cópia das sessões e as reservas conhecidas."""
from __future__ import annotations

from comum.web import json_dumps, json_loads


class CopiaDasSessoes:
    def __init__(self, db):
        self.db = db

    # [livro:novo_dbps]
    async def guardar(self, sessao_id, sala, inicio):
        await self.db.execute("INSERT INTO sessao (id, sala, inicio) VALUES ($1, $2, $3) "
                              "ON CONFLICT (id) DO UPDATE SET sala = $2, inicio = $3", sessao_id, sala, inicio)

    async def remover(self, sessao_id):
        await self.db.execute("DELETE FROM sessao WHERE id = $1", sessao_id)
    # [/livro:novo_dbps]

    # [livro:novo_dbps_consulta]
    async def da_sessao(self, sessao_id):
        # a consulta é local: a Emissão funciona mesmo com a Gestão de Filmes fora do ar
        return await self.db.fetchrow("SELECT sala, inicio FROM sessao WHERE id = $1", sessao_id)
    # [/livro:novo_dbps_consulta]


class ReservasPostgres:
    """Porta Reservas: o que a Emissão sabe das compras, guardado a partir da CompraCriada, que já traz os assentos."""

    def __init__(self, db):
        self.db = db

    async def guardar(self, compra_id, sessao_id, assentos):
        await self.db.execute("INSERT INTO reserva (compra_id, sessao_id, assentos) VALUES ($1, $2, $3) "
                              "ON CONFLICT (compra_id) DO NOTHING", compra_id, sessao_id, json_dumps(assentos))

    async def da_compra(self, compra_id):
        r = await self.db.fetchrow("SELECT sessao_id, assentos FROM reserva WHERE compra_id = $1", compra_id)
        return r and {"sessaoId": r["sessao_id"], "assentos": json_loads(r["assentos"])}
