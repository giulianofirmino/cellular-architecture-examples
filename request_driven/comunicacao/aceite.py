"""Request-Acceptance: o serviço aceita o pedido na hora (202) e o processa depois."""
from __future__ import annotations

from uuid import uuid4

from comum.pendente import pendente
from comum.web import Requisicao, app, em_segundo_plano, json

pedidos = pendente("pedidos", "repositório dos pedidos de reembolso: gravar e atualizar")
reembolsar = pendente("reembolsar", "caso de uso que estorna o pagamento no gateway")


# [livro:rcp_aceite]
@app.post("/v1/reembolsos")                               # no Carrinho de Compras
async def pedir_reembolso(req: Requisicao):
    p = req.json()
    pedido = {"id": str(uuid4()), "compraId": p["compraId"], "situacao": "ACEITO"}
    await pedidos.gravar(pedido)                          # durável antes de responder
    em_segundo_plano(reembolsar.executar(pedido))         # o trabalho continua depois da resposta
    return json({"id": pedido["id"], "situacao": "ACEITO"}, status=202)   # aceito, ainda não feito
# [/livro:rcp_aceite]
