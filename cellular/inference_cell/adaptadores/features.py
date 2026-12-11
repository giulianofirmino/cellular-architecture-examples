"""As features e o histórico de predições da Detecção de Fraudes no PostgreSQL."""
from __future__ import annotations

import json

# [livro:ic_features]
FEATURES_24H = """
SELECT count(*)                       AS compras_24h,
       coalesce(sum(assentos), 0)     AS assentos_24h,
       count(DISTINCT sessao_id)      AS sessoes_distintas_24h,
       count(*) FILTER (WHERE recusada) AS recusas_24h
  FROM compras
 WHERE cpf = $1 AND criada_em > now() - interval '24 hours'
"""

class FeaturesPostgres:
    def __init__(self, conexao):
        self.db = conexao

    async def de(self, cpf: str) -> dict:
        return dict(await self.db.fetchrow(FEATURES_24H, cpf))   # calculadas na hora, sempre atuais
# [/livro:ic_features]


class PredicoesPostgres:
    def __init__(self, conexao):
        self.db = conexao

    async def registrar(self, cpf, versao, features, score) -> None:
        await self.db.execute("INSERT INTO predicoes (cpf, versao, features, score) VALUES ($1, $2, $3, $4)",
                              cpf, versao, json.dumps(features), score)

    async def scores(self, versao: str, desde: str, ate: str) -> list[float]:
        linhas = await self.db.fetch("SELECT score FROM predicoes WHERE versao = $1 AND momento >= $2 AND momento < $3",
                                     versao, desde, ate)
        return [l["score"] for l in linhas]
