"""Caso de uso do Sessão VAS: o agregado completo da sessão, com as regras de exibição aplicadas.

As regras que se repetiam no BFF do site, no do aplicativo e no do totem ficam aqui, uma vez.
"""
from __future__ import annotations

import asyncio
from typing import Protocol


class Servicos(Protocol):
    async def sessao(self, sessao_id: str) -> dict | None: ...
    async def filme(self, filme_id: str) -> dict: ...
    async def assentos_livres(self, sessao_id: str) -> list[str]: ...
    async def preco(self, sessao_id: str, cliente) -> dict: ...


class SessaoIndisponivel(Exception):
    pass


class PreVendaRestrita(Exception):
    pass


# [livro:33]
class SessaoCompleta:
    # [omitir]
    def __init__(self, servicos: Servicos):
        self.servicos = servicos

    # [/omitir]
    async def executar(self, sessao_id: str, cliente) -> dict:
        s = self.servicos
        sessao = await s.sessao(sessao_id)
        if not sessao or sessao["situacao"] == "CANCELADA":
            raise SessaoIndisponivel(sessao_id)                                   # visibilidade
        if sessao["preVenda"] and not (cliente and cliente.pre_venda_liberada):
            raise PreVendaRestrita(sessao_id)                                     # autorização
        filme, assentos, preco = await asyncio.gather(
            s.filme(sessao["filmeId"]), s.assentos_livres(sessao_id),
            s.preco(sessao_id, cliente))                                          # meia-entrada
        return {**sessao, "filme": filme, "assentos": assentos, "preco": preco,
                "classificacao": filme["classificacao"]}
# [/livro:33]
