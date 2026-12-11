"""Delivery Model do BFF do site: as telas, no formato em que a interface as mostra.

Não é dono de nenhum estado: compõe, a cada requisição, o que os Domain Models devolvem.
"""
from __future__ import annotations


# [livro:24]
def minhas_compras(compras: list[dict], pagamentos: list[dict], ingressos: list[dict]) -> list[dict]:
    """Junção em memória: cada compra com o seu pagamento e os seus ingressos."""
    return [{
        **c,
        "pagamento": next((p for p in pagamentos if p["compraId"] == c["id"]), None),
        "ingressos": [i for i in ingressos if i["compraId"] == c["id"]],
    } for c in compras]
# [/livro:24]


def tela_inicio(filmes, sessoes, ingressos, combos, recomendacoes, banners) -> dict:
    """O que é opcional e falhou vira None: a tela esconde o bloco, sem erro."""
    valor = lambda r: None if isinstance(r, BaseException) else r      # noqa: E731
    return {"filmes": filmes, "sessoes": sessoes, "ingressos": valor(ingressos), "combos": valor(combos),
            "recomendacoes": valor(recomendacoes), "banners": valor(banners)}
