"""Composição do monólito modular: os módulos do Nosso Cinema num único processo e num único deploy.

Cada módulo tem as suas camadas (adaptadores, aplicação e modelo) e fala com o outro só pela
ACL. Os repositórios aqui são os de memória; num deploy real, são adaptadores de um único banco,
com um esquema por módulo, para que ninguém leia as tabelas do outro.
"""
from __future__ import annotations

from comum.web import app
from monolithic.compra_ingressos.adaptadores.entrada.http import rotas
from monolithic.compra_ingressos.adaptadores.saida.gestao_filmes import GestaoFilmesLocal
from nosso_cinema.compra_ingressos.aplicacao import ConsultarCompra, CriarCompra, ReservarAssentos
from nosso_cinema.gestao_filmes.aplicacao import ConsultarSessao
from nosso_cinema.memoria import ComprasEmMemoria, EventosEmMemoria, FilmesEmMemoria, SessoesEmMemoria


def montar():
    filmes, sessoes, compras, eventos = FilmesEmMemoria(), SessoesEmMemoria(), ComprasEmMemoria(), EventosEmMemoria()
    acl = GestaoFilmesLocal(ConsultarSessao(sessoes, filmes))        # módulo Gestão de Filmes, local
    rotas(CriarCompra(compras, eventos, acl), ReservarAssentos(compras, eventos, acl), ConsultarCompra(compras))
    return app
