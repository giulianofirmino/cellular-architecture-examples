"""Modelo do Enricher: o que a compra ganha com os dados do cliente."""


# [livro:170]
def enriquecer(compra: dict, cliente: dict) -> dict:
    return {**compra, "nome": cliente.get("nome"), "email": cliente.get("email")}
# [/livro:170]
