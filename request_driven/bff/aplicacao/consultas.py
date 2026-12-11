"""Casos de uso do BFF do site: compor as telas a partir dos serviços de domínio (API Composition)."""
from __future__ import annotations

import asyncio

from comum.resiliencia import DataLoader, com_prazo, com_reserva

from ..modelo import telas
from .portas import Cache, CarrinhoDeCompras, CompraIngressos, EmissaoDeIngressos, GestaoFilmes, Opcionais


class MinhasCompras:
    def __init__(self, compras: CompraIngressos, carrinho: CarrinhoDeCompras, emissao: EmissaoDeIngressos):
        self.compras, self.carrinho, self.emissao = compras, carrinho, emissao

    # [livro:24]
    async def executar(self, cliente_id: str) -> list[dict]:
        compras = await self.compras.do_cliente(cliente_id)      # [{id, filme, sessao, assentos, total}]
        compra_ids = [c["id"] for c in compras]
        pagamentos, ingressos = await asyncio.gather(
            self.carrinho.pagamentos_das_compras(compra_ids),     # em lote
            self.emissao.ingressos_das_compras(compra_ids))
        return telas.minhas_compras(compras, pagamentos, ingressos)
    # [/livro:24]


class RelatorioDoDia:
    def __init__(self, compras: CompraIngressos, filmes: GestaoFilmes):
        self.compras, self.filmes = compras, filmes

    # [livro:26]
    async def executar(self, cinema_id: str, data: str) -> list[dict]:
        # 2 chamadas, independentemente do número de compras
        compras = await self.compras.do_dia(cinema_id, data)
        ids = {c["filmeId"] for c in compras}                                # filmes distintos
        filmes = {f["id"]: f for f in await self.filmes.filmes(ids=ids)}     # GET /filmes?ids=...
        for compra in compras:
            compra["filme"] = filmes.get(compra["filmeId"])
        return compras
    # [/livro:26]


# [livro:27]
def carregador_de_filmes(gestao_filmes: GestaoFilmes) -> DataLoader:
    """Um por requisição: os resolvers pedem filmes em qualquer ponto, e a busca sai em lote."""
    async def carregar_filmes(ids):
        filmes = {f["id"]: f for f in await gestao_filmes.filmes(ids=set(ids))}
        return [filmes.get(id) for id in ids]                  # mesma ordem dos ids
    return DataLoader(carregar_filmes)
# [/livro:27]


class FilmesEmCartaz:
    def __init__(self, filmes: GestaoFilmes, cache: Cache):
        self.filmes, self.cache = filmes, cache

    # [livro:40]
    async def executar(self, cinema_id: str) -> dict:
        try:
            filmes = await self.filmes.em_cartaz(cinema_id, timeout=0.8)
            await self.cache.set(f"em-cartaz:{cinema_id}", filmes, ttl=86400)
            return {"filmes": filmes, "atualizado": True}
        except Exception:
            anterior = await self.cache.get(f"em-cartaz:{cinema_id}")
            if anterior:
                return {"filmes": anterior, "atualizado": False}   # fallback: última versão conhecida
            return {"filmes": [], "atualizado": False}             # a tela mostra um aviso
    # [/livro:40]


class TelaInicio:
    def __init__(self, filmes: GestaoFilmes, opcionais: Opcionais):
        self.filmes, self.opcionais = filmes, opcionais

    # [livro:46]
    async def executar(self, cinema_id: str, usuario_id: str) -> dict:
        # obrigatórios: sem eles a tela não faz sentido
        filmes, sessoes = await asyncio.gather(
            com_reserva(lambda: self.filmes.em_cartaz(cinema_id), 0.12),      # hedged request após 120 ms
            self.filmes.sessoes_de_hoje(cinema_id))
        # opcionais: cada um tem um prazo curto e não derruba a tela
        o = self.opcionais
        opcionais = await asyncio.gather(
            com_prazo(o.ingressos_do_usuario(usuario_id), 0.3),
            com_prazo(o.combos(cinema_id), 0.2),
            com_prazo(o.recomendacoes(usuario_id), 0.25),
            com_prazo(o.banners(cinema_id), 0.15),
            return_exceptions=True)
        return telas.tela_inicio(filmes, sessoes, *opcionais)
    # [/livro:46]


class Comprar:
    """O fluxo de negócio, redefinido em etapas: primeiro a compra, depois o pagamento."""

    def __init__(self, compras: CompraIngressos, carrinho: CarrinhoDeCompras):
        self.compras, self.carrinho = compras, carrinho

    # [livro:44]
    async def executar(self, pedido: dict) -> dict:
        # [so:47]
        # BFF: a compra inteira tem 2 segundos
        # [/so:47]
        # [livro:47]
        compra = await self.compras.criar(pedido, prazo=2.0)
        # [/livro:47]
        pagamento = await self.carrinho.autorizar(compra_id=compra["id"], valor=compra["total"])
        return {**compra, "pagamento": pagamento}
    # [/livro:44]
