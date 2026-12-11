"""Modelo de domínio da Gestão de Filmes: filmes, salas e a programação de sessões."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from nosso_cinema.comum.modelo import Agregado, Dinheiro, EventoDeDominio, RegraDeNegocio, novo_id

CLASSIFICACOES = ("L", "10", "12", "14", "16", "18")


@dataclass(frozen=True)
class FilmeCadastrado(EventoDeDominio):
    filme_id: str
    titulo: str
    sinopse: str
    duracao: int
    classificacao: str


@dataclass(frozen=True)
class SinopseAlterada(EventoDeDominio):
    filme_id: str
    sinopse: str


@dataclass(frozen=True)
class SessaoProgramada(EventoDeDominio):
    sessao_id: str
    filme_id: str
    sala: str
    inicio: datetime
    preco: int


@dataclass(frozen=True)
class SessaoAlterada(EventoDeDominio):
    sessao_id: str
    filme_id: str
    sala: str
    inicio: datetime
    preco: int


@dataclass(frozen=True)
class SessaoCancelada(EventoDeDominio):
    sessao_id: str
    filme_id: str
    motivo: str


class ClassificacaoInvalida(RegraDeNegocio):
    codigo = "CLASSIFICACAO_INVALIDA"


class SessaoEncerrada(RegraDeNegocio):
    codigo = "SESSAO_ENCERRADA"


@dataclass
class Filme(Agregado):
    id: str
    titulo: str
    sinopse: str
    duracao: int                                 # minutos
    classificacao: str

    @staticmethod
    def cadastrar(titulo: str, sinopse: str, duracao: int, classificacao: str) -> Filme:
        if classificacao not in CLASSIFICACOES:
            raise ClassificacaoInvalida(classificacao)
        filme = Filme(id=novo_id(), titulo=titulo, sinopse=sinopse, duracao=duracao, classificacao=classificacao)
        filme.registrar(FilmeCadastrado(filme.id, titulo, sinopse, duracao, classificacao))
        return filme

    def alterar_sinopse(self, sinopse: str) -> SinopseAlterada:
        self.sinopse = sinopse
        return self.registrar(SinopseAlterada(self.id, sinopse))


@dataclass(frozen=True)
class Sala:
    id: str
    capacidade: int
    assentos: tuple[str, ...]                    # mapa da sala: "A1", "A2"...


@dataclass
class Sessao(Agregado):
    id: str
    filme_id: str
    sala: str
    inicio: datetime
    preco: Dinheiro
    cancelada: bool = False
    ocupados: set[str] = field(default_factory=set)       # assentos já vendidos, vindos da Emissão

    @staticmethod
    def programar(filme: Filme, sala: Sala, inicio: datetime, preco: Dinheiro) -> Sessao:
        sessao = Sessao(id=novo_id(), filme_id=filme.id, sala=sala.id, inicio=inicio, preco=preco)
        sessao.registrar(SessaoProgramada(sessao.id, filme.id, sala.id, inicio, preco.centavos))
        return sessao

    def alterar(self, inicio: datetime | None = None, preco: Dinheiro | None = None) -> SessaoAlterada:
        self._aberta()
        self.inicio, self.preco = inicio or self.inicio, preco or self.preco
        return self.registrar(SessaoAlterada(self.id, self.filme_id, self.sala, self.inicio, self.preco.centavos))

    def cancelar(self, motivo: str) -> SessaoCancelada:
        self._aberta()
        self.cancelada = True
        return self.registrar(SessaoCancelada(self.id, self.filme_id, motivo))

    def termina(self, filme: Filme) -> datetime:
        return self.inicio + timedelta(minutes=filme.duracao)

    def _aberta(self) -> None:
        if self.cancelada:
            raise SessaoEncerrada(self.id)
