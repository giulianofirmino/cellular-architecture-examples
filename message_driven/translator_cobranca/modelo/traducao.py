"""Modelo do Translator: da compra aprovada (linguagem da Compra) ao formato do Carrinho de Compras."""


# [livro:164]
def para_cobranca(compra: dict) -> dict:
    return {"orderId": compra["compraId"], "amount": compra["valor"], "eventType": "CompraAprovada"}
# [/livro:164]
