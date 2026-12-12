"""Geolocation Routing: cada cliente vai à região mais próxima que estiver no ar.

As regiões são as mesmas de Microdatabase Architecture (sul, sudeste e nordeste). A escrita de
uma compra continua indo à região dona da linha, a do cinema (microservice/bancos/escala.py).
"""
from __future__ import annotations


class SemRegiaoDisponivel(Exception):
    """Nenhuma região passou no health check."""


# [livro:geolocation_routing]
PREFERENCIAS = {
    "sul":      ["sul", "sudeste", "nordeste"],
    "sudeste":  ["sudeste", "sul", "nordeste"],
    "nordeste": ["nordeste", "sudeste", "sul"],
}

class PorRegiao:
    def __init__(self, localizar, saude):
        self.localizar = localizar                # IP do cliente -> região mais próxima
        self.saude = saude                        # health check de cada região

    def escolher(self, ip_do_cliente: str) -> str:
        for regiao in PREFERENCIAS[self.localizar(ip_do_cliente)]:
            if self.saude.no_ar(regiao):
                return regiao
        raise SemRegiaoDisponivel()
# [/livro:geolocation_routing]
