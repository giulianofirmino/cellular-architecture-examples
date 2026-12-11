"""Transação distribuída compensacional: cada passo confirma na hora, e um passo contrário desfaz o que já foi feito."""
from __future__ import annotations

from comum.web import http

COMPRAS = "http://compra-ingressos"
CARRINHO = "http://carrinho-compras"


# [livro:ms_compensacional]
async def comprar(compra: dict, pagamento: dict) -> None:
    r = await http.post(f"{COMPRAS}/compras", json=compra,          # passo 1: a compra já é definitiva
                        headers={"Idempotency-Key": compra["id"]})
    r.raise_for_status()
    r = await http.post(f"{CARRINHO}/pagamentos", json={**pagamento, "compraId": compra["id"]},
                        headers={"Idempotency-Key": compra["id"]})
    if r.status_code >= 400:                                         # o pagamento foi recusado
        await http.post(f"{COMPRAS}/compras/{compra['id']}/cancelamento",   # compensação: o passo contrário
                        json={"motivo": "pagamento recusado"},
                        headers={"Idempotency-Key": f"cancelar:{compra['id']}"})
        r.raise_for_status()
# [/livro:ms_compensacional]
