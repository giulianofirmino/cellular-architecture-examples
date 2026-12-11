"""Saída do shell: busca o fragmento de HTML que cada equipe renderiza no seu servidor."""
from __future__ import annotations

import os

from comum.web import http

EQUIPES = {"programacao": os.environ.get("PROGRAMACAO", "http://programacao.nossocinema.internal"),
           "checkout": os.environ.get("CHECKOUT", "http://checkout.nossocinema.internal")}


# [livro:7]
class FragmentosHttp:
    async def buscar(self, equipe: str, nome: str, **parametros) -> str:
        resposta = await http.get(f"{EQUIPES[equipe]}/fragmentos/{nome}", params=parametros,
                                  timeout=0.3)                              # prazo curto por fragmento
        return resposta.text
# [/livro:7]
