"""ACL da Compra de Ingressos para a Gestão de Filmes, no mesmo processo (monólito modular).

O adaptador chama a camada de aplicação do outro módulo, nunca as suas tabelas ou o seu
modelo, e traduz a Sessão e o Filme dele para o modelo da Compra (SessaoParaCompra).
"""
from __future__ import annotations

from nosso_cinema.compra_ingressos.aplicacao import GestaoFilmes, SessaoParaCompra  # noqa: F401
from nosso_cinema.gestao_filmes.aplicacao import ConsultarSessao


# [livro:1]
# monólito modular: chamada local, no mesmo processo
class GestaoFilmesLocal:
    def __init__(self, consultar_sessao: ConsultarSessao):              # caso de uso do outro módulo
        self.consultar_sessao = consultar_sessao

    async def sessao(self, sessao_id: str) -> SessaoParaCompra | None:
        encontrada = await self.consultar_sessao.executar(sessao_id)
        if encontrada is None:
            return None
        sessao, filme = encontrada
        return SessaoParaCompra(sessao.id, sessao.preco, frozenset(sessao.ocupados), filme.classificacao)
# [/livro:1]
