"""Casos de uso e portas da Gestão de Filmes."""
from __future__ import annotations

from datetime import datetime
from typing import Protocol

from nosso_cinema.comum.modelo import Dinheiro
from nosso_cinema.comum.portas import Eventos, Repositorio

from ..modelo import Filme, Sala, Sessao


class Filmes(Repositorio[Filme], Protocol):
    async def em_cartaz(self) -> list[Filme]: ...


class Sessoes(Repositorio[Sessao], Protocol):
    async def do_filme(self, filme_id: str) -> list[Sessao]: ...


class Salas(Protocol):
    async def por_id(self, id: str) -> Sala | None: ...


class _Publica:
    async def _gravar(self, repo, agregado, eventos: Eventos, correlacao=None):
        await repo.salvar(agregado)
        for e in agregado.retirar_eventos():
            await eventos.publicar(e, correlacao)


class CadastrarFilme(_Publica):
    def __init__(self, filmes: Filmes, eventos: Eventos):
        self.filmes, self.eventos = filmes, eventos

    async def executar(self, titulo: str, sinopse: str, duracao: int, classificacao: str) -> Filme:
        filme = Filme.cadastrar(titulo, sinopse, duracao, classificacao)
        await self._gravar(self.filmes, filme, self.eventos)
        return filme


class AlterarSinopse(_Publica):
    def __init__(self, filmes: Filmes, eventos: Eventos):
        self.filmes, self.eventos = filmes, eventos

    async def executar(self, filme_id: str, sinopse: str) -> Filme:
        filme = await self.filmes.por_id(filme_id)
        filme.alterar_sinopse(sinopse)
        await self._gravar(self.filmes, filme, self.eventos)
        return filme


class ProgramarSessao(_Publica):
    def __init__(self, filmes: Filmes, salas: Salas, sessoes: Sessoes, eventos: Eventos):
        self.filmes, self.salas, self.sessoes, self.eventos = filmes, salas, sessoes, eventos

    async def executar(self, filme_id: str, sala_id: str, inicio: datetime, preco: int) -> Sessao:
        sessao = Sessao.programar(await self.filmes.por_id(filme_id), await self.salas.por_id(sala_id),
                                  inicio, Dinheiro(preco))
        await self._gravar(self.sessoes, sessao, self.eventos)
        return sessao


class CancelarSessao(_Publica):
    def __init__(self, sessoes: Sessoes, eventos: Eventos):
        self.sessoes, self.eventos = sessoes, eventos

    async def executar(self, sessao_id: str, motivo: str) -> Sessao:
        sessao = await self.sessoes.por_id(sessao_id)
        sessao.cancelar(motivo)
        await self._gravar(self.sessoes, sessao, self.eventos)
        return sessao


class ConsultarFilme:
    def __init__(self, filmes: Filmes):
        self.filmes = filmes

    async def executar(self, filme_id: str) -> Filme | None:
        return await self.filmes.por_id(filme_id)


class ConsultarSessao:
    """A sessão com o filme: o que a Compra de Ingressos e as telas precisam saber dela."""

    def __init__(self, sessoes: Sessoes, filmes: Filmes):
        self.sessoes, self.filmes = sessoes, filmes

    async def executar(self, sessao_id: str) -> tuple[Sessao, Filme] | None:
        sessao = await self.sessoes.por_id(sessao_id)
        if sessao is None:
            return None
        return sessao, await self.filmes.por_id(sessao.filme_id)


class ConsultarSessoes:
    def __init__(self, sessoes: Sessoes):
        self.sessoes = sessoes

    async def executar(self, filme_id: str) -> list[Sessao]:
        return [s for s in await self.sessoes.do_filme(filme_id) if not s.cancelada]
