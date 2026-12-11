"""Repositórios da Gestão de Filmes no MongoDB, o banco exclusivo do serviço (Database per Service)."""
from __future__ import annotations

import os
from datetime import datetime

from nosso_cinema.comum.modelo import Dinheiro
from nosso_cinema.comum.portas import ConflitoDeVersao
from nosso_cinema.gestao_filmes.modelo import Filme, Sessao

try:
    from motor.motor_asyncio import AsyncIOMotorClient
except ImportError:                                    # pip install motor
    AsyncIOMotorClient = None

DATABASE_URL = os.environ.get("DATABASE_URL", "mongodb://gestao_filmes_app@db-gestao-filmes:27017/gestao_filmes")


def banco():
    return AsyncIOMotorClient(DATABASE_URL).get_default_database()


class _Mongo:
    colecao = ""

    def __init__(self, db):
        self.c = db[self.colecao]

    async def salvar(self, agregado) -> None:
        doc = self.para_documento(agregado)
        r = await self.c.replace_one({"_id": agregado.id, "versao": agregado.versao}, {**doc, "versao": agregado.versao + 1},
                                     upsert=agregado.versao == 0)
        if r.matched_count == 0 and r.upserted_id is None:
            raise ConflitoDeVersao(agregado.id)                        # outro gravou antes
        agregado.versao += 1


class FilmesMongo(_Mongo):
    colecao = "filmes"

    async def por_id(self, id):
        d = await self.c.find_one({"_id": id})
        return d and Filme(id=d["_id"], titulo=d["titulo"], sinopse=d["sinopse"], duracao=d["duracao"],
                           classificacao=d["classificacao"], versao=d["versao"])

    async def em_cartaz(self):
        return [await self.por_id(d["_id"]) async for d in self.c.find({}, {"_id": 1})]

    def para_documento(self, f):
        return {"_id": f.id, "titulo": f.titulo, "sinopse": f.sinopse, "duracao": f.duracao,
                "classificacao": f.classificacao}


class SessoesMongo(_Mongo):
    colecao = "sessoes"

    async def por_id(self, id):
        d = await self.c.find_one({"_id": id})
        return d and Sessao(id=d["_id"], filme_id=d["filmeId"], sala=d["sala"], inicio=datetime.fromisoformat(d["inicio"]),
                            preco=Dinheiro(d["preco"]), cancelada=d["cancelada"], ocupados=set(d["ocupados"]),
                            versao=d["versao"])

    async def do_filme(self, filme_id):
        return [await self.por_id(d["_id"]) async for d in self.c.find({"filmeId": filme_id}, {"_id": 1})]

    def para_documento(self, s):
        return {"_id": s.id, "filmeId": s.filme_id, "sala": s.sala, "inicio": s.inicio.isoformat(),
                "preco": s.preco.centavos, "cancelada": s.cancelada, "ocupados": sorted(s.ocupados)}
