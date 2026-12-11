"""ACL da Compra de Ingressos para a Gestão de Filmes, agora em outro serviço.

O contrato (GestaoFilmes) e o restante da Compra não mudam: só este adaptador, que passa a
fazer uma chamada remota e traz o que ela tem a mais: latência, timeout e falha parcial.
"""
from __future__ import annotations

from comum.web import http
from nosso_cinema.comum.modelo import Dinheiro
from nosso_cinema.compra_ingressos.aplicacao import SessaoParaCompra

GESTAO_DE_FILMES = "http://gestao-filmes.nossocinema.internal"


class GestaoFilmesIndisponivel(Exception):
    """Falha técnica: a Gestão de Filmes não respondeu ou respondeu com erro."""


# [livro:1]
# [livro:3]
# microsserviços: chamada remota, pela rede
class GestaoFilmesRemota:
    async def sessao(self, sessao_id: str) -> SessaoParaCompra | None:
        # [so:3]
        # errado: ler a coleção da Gestão de Filmes (gestao_filmes_db.sessoes.find_one(...)) prende
        #         a Compra ao esquema interno e ao banco de outro serviço
        # certo: a API é o contrato público; o esquema pode mudar sem afetar quem consulta
        # [/so:3]
        resposta = await http.get(f"{GESTAO_DE_FILMES}/sessoes/{sessao_id}", timeout=0.3)
        # [omitir]
        if resposta.status == 404:
            return None
        if not resposta.ok:
            raise GestaoFilmesIndisponivel(resposta.status)
        # [/omitir]
        s = resposta.json()
        return SessaoParaCompra(s["id"], Dinheiro(s["preco"]), frozenset(s["ocupados"]), s["classificacao"])
# [/livro:3]
# [/livro:1]
