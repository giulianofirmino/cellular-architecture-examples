"""Antipadrão: falsa autonomia. A solução redefine os limites (compra_ingressos e bff)."""


async def reservar(sessoes, sessao_id, assentos):
    # [livro:43]
    # Compra de Ingressos
    sessao = await sessoes.reservar(sessao_id, assentos)   # Sessões chama Assentos,
                                                           # que chama a Detecção de Fraudes,
                                                           # que chama o Carrinho de Compras
    # [/livro:43]
    return sessao
