"""Antipadrão: N+1. A solução é a consulta em lote (bff/aplicacao/consultas.py, RelatorioDoDia)."""


async def relatorio_do_dia(compra_ingressos, gestao_filmes, cinema_id, data):
    # [livro:25]
    # N+1: uma chamada para as compras e uma para cada compra
    compras = await compra_ingressos.do_dia(cinema_id, data)             # 1 chamada
    for compra in compras:
        compra["filme"] = await gestao_filmes.filme(compra["filmeId"])    # + N chamadas
    # [/livro:25]
    return compras
