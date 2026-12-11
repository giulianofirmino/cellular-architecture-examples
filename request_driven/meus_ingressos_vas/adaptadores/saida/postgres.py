"""Saída do VAS Meus Ingressos: a view no banco do próprio VAS.

As tabelas da Compra, da Gestão de Filmes e da Emissão chegam por foreign tables (postgres_fdw),
com permissão só de leitura e só para o VAS; a view meus_ingressos faz a junção no banco.
"""
from __future__ import annotations


class MeusIngressosPostgres:
    def __init__(self, db):
        self.db = db                                     # pool asyncpg do banco do VAS

    # [livro:36]
    # meus-ingressos-vas: uma única consulta, sem junção em memória
    async def emitidas_do_cliente(self, cliente_id: str) -> list[dict]:
        linhas = await self.db.fetch(
            "SELECT * FROM meus_ingressos WHERE cliente_id = $1 AND situacao = 'EMITIDO' "
            "ORDER BY sessao_inicio DESC", cliente_id)
        return [dict(linha) for linha in linhas]
    # [/livro:36]
