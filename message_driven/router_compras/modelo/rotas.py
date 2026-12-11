"""Modelo do Router: para onde vai cada tipo de evento da compra."""

# [livro:167]
DESTINOS = {"CompraAprovada": "emissao-ingressos.inbound", "CompraCancelada": "carrinho-compras.inbound"}


def destino(evento: dict) -> str:
    return DESTINOS.get(evento["tipo"], "compras_nao_roteadas")   # tipo desconhecido não se perde
# [/livro:167]
