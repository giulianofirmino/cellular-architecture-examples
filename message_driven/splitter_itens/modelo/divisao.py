"""Modelo do Splitter: uma compra vira uma mensagem por item, com o que o Aggregator precisa para recompor."""


# [livro:176]
def itens(compra: dict) -> list[dict]:
    return [{"compra_id": compra["id"], "item": item, "total_itens": len(compra["itens"])}
            for item in compra["itens"]]
# [/livro:176]
