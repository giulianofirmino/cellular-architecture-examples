"""Modelo do Compositor de Compras (Event Composition): o que cada evento traz para a visão da compra.

Cada fonte é dona dos seus campos, e a composição está completa quando tem os dados da compra
e o pagamento aprovado, não importa qual dos dois chegou por último.
"""
from __future__ import annotations

# [livro:93]
# evento -> (fonte, campos que ele preenche na visão)
PARTES = {
    "CompraCriada":      ("compra",    lambda d: {"cliente": d["clienteId"], "sessao": d["sessaoId"],
                                                  "assentos": d["assentos"], "valor": d["valor"]}),
    "PagamentoAprovado": ("pagamento", lambda d: {"status": "APROVADO", "valor": d["valor"]}),
}
# [/livro:93]

# [livro:94]
COMPLETA = {"compra": {"$exists": True}, "assentos": {"$exists": True},   # dados da compra já chegaram
            "pagamento.status": "APROVADO",                                # pagamento já foi aprovado
            "emissao": {"$exists": False}}                                 # e ainda não foi emitido
# [/livro:94]
