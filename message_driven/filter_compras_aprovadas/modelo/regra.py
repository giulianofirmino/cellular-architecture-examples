"""Modelo do Filter: a regra do que segue adiante. Uma função pura, testável sem broker."""


# [livro:160]
def interessa(compra: dict) -> bool:
    return compra["status"] == "APROVADA"
# [/livro:160]
