"""Casos de uso da Compra de Ingressos.

Cada caso de uso carrega o agregado pela porta, chama o modelo, grava e publica os eventos.
Uma regra de negócio violada vira uma recusa (kind: error), publicada para onde vão os eventos;
uma falha técnica não é tratada aqui: sobe para o adaptador, que a leva à DLQ ou ao DLS.
"""
from __future__ import annotations

from nosso_cinema.comum.modelo import RegraDeNegocio

from ..modelo import Compra, ReservaRecusada, verificar_classificacao
from .portas import Compras, Eventos, GestaoFilmes


class CompraNaoEncontrada(Exception):
    pass


class SessaoNaoEncontrada(RegraDeNegocio):
    codigo = "SESSAO_NAO_ENCONTRADA"


class _CasoDeUso:
    def __init__(self, compras: Compras, eventos: Eventos):
        self.compras, self.eventos = compras, eventos

    async def _carregar(self, compra_id: str) -> Compra:
        compra = await self.compras.por_id(compra_id)
        if compra is None:
            raise CompraNaoEncontrada(compra_id)
        return compra

    async def _gravar_e_publicar(self, compra: Compra, correlacao: str | None) -> None:
        await self.compras.salvar(compra)                  # com Outbox ou Event Sourcing, grava também os eventos
        for evento in compra.retirar_eventos():
            await self.eventos.publicar(evento, correlacao)


# [livro:criar_compra]
class CriarCompra(_CasoDeUso):
    # [omitir]
    def __init__(self, compras: Compras, eventos: Eventos, filmes: GestaoFilmes):
        super().__init__(compras, eventos)
        self.filmes = filmes

    # [/omitir]
    async def executar(self, cliente_id: str, sessao_id: str, cpf: str | None = None, idade: int | None = None,
                       correlacao: str | None = None, compra_id: str | None = None) -> Compra:
        sessao = await self.filmes.sessao(sessao_id)                    # pela ACL, nunca pelo banco dela
        if sessao is None:
            raise SessaoNaoEncontrada(sessao_id)
        verificar_classificacao(idade, sessao.classificacao)            # regra do modelo
        compra = Compra.criar(cliente_id, sessao_id, cpf, id=compra_id)
        await self._gravar_e_publicar(compra, correlacao)
        return compra
# [/livro:criar_compra]


# [livro:reservar_assentos]
class ReservarAssentos(_CasoDeUso):
    # [omitir]
    def __init__(self, compras: Compras, eventos: Eventos, filmes: GestaoFilmes):
        super().__init__(compras, eventos)
        self.filmes = filmes

    # [/omitir]
    async def executar(self, compra_id: str, assentos: list[str], meias: int = 0,
                       correlacao: str | None = None) -> Compra:
        compra = await self._carregar(compra_id)
        sessao = await self.filmes.sessao(compra.sessao_id)
        try:
            compra.reservar_assentos(assentos, sessao.preco, meias, sessao.ocupados)
        except RegraDeNegocio as recusa:                                    # recusa de negócio
            await self.eventos.publicar(ReservaRecusada(compra.id, recusa.codigo, str(recusa)), correlacao)
            return compra
        await self._gravar_e_publicar(compra, correlacao)
        return compra
# [/livro:reservar_assentos]


# [livro:confirmar_compra]
class ConfirmarCompra(_CasoDeUso):
    async def executar(self, compra_id: str, correlacao: str | None = None) -> Compra:
        compra = await self._carregar(compra_id)               # o estado e a revisão, pelo repositório
        compra.confirmar()                                     # a regra: só confirma com assentos reservados
        await self._gravar_e_publicar(compra, correlacao)      # grava com a revisão lida
        return compra
# [/livro:confirmar_compra]


class ConcluirCompra(_CasoDeUso):
    async def executar(self, compra_id: str, correlacao: str | None = None) -> Compra:
        compra = await self._carregar(compra_id)
        compra.concluir()
        await self._gravar_e_publicar(compra, correlacao)
        return compra


class CancelarCompra(_CasoDeUso):
    async def executar(self, compra_id: str, motivo: str, correlacao: str | None = None) -> Compra:
        compra = await self._carregar(compra_id)
        compra.cancelar(motivo)
        await self._gravar_e_publicar(compra, correlacao)
        return compra


class ExpirarCompra(_CasoDeUso):
    """Acionado pelo prazo de negócio: só expira o que ainda não foi concluído."""
    async def executar(self, compra_id: str, correlacao: str | None = None) -> Compra:
        compra = await self._carregar(compra_id)
        if compra.situacao.value in ("CRIADA", "ASSENTOS_RESERVADOS"):            # já concluída: nada a fazer
            compra.expirar()
            await self._gravar_e_publicar(compra, correlacao)
        return compra


class CancelarComprasSessao(_CasoDeUso):
    """Reação ao SessaoCancelada da Gestão de Filmes."""
    async def executar(self, sessao_id: str, correlacao: str | None = None) -> int:
        canceladas = 0
        for compra in await self.compras.da_sessao(sessao_id):
            if compra.situacao.value not in ("CANCELADA", "EXPIRADA", "CONCLUIDA"):
                compra.cancelar("SESSAO_CANCELADA")
                await self._gravar_e_publicar(compra, correlacao)
                canceladas += 1
        return canceladas


class SuspenderCompra(_CasoDeUso):
    """Reação a um risco alto: a compra fica suspensa até a análise."""
    async def executar(self, compra_id: str, motivo: str, correlacao: str | None = None) -> Compra:
        compra = await self._carregar(compra_id)
        compra.suspender(motivo)
        await self._gravar_e_publicar(compra, correlacao)
        return compra


class SuspenderComprasDoCpf(_CasoDeUso):
    """Reação ao alerta de fraude: as compras em andamento do CPF ficam suspensas."""
    async def executar(self, cpf: str, correlacao: str | None = None) -> int:
        suspensas = 0
        for compra in await self.compras.do_cpf(cpf):
            if compra.situacao.value in ("CRIADA", "ASSENTOS_RESERVADOS"):
                compra.suspender("FRAUDE_DETECTADA")
                await self._gravar_e_publicar(compra, correlacao)
                suspensas += 1
        return suspensas


class ConsultarCompra:
    def __init__(self, compras: Compras):
        self.compras = compras

    async def executar(self, compra_id: str) -> Compra | None:
        return await self.compras.por_id(compra_id)
