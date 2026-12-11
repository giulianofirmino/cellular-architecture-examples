"""Transação distribuída confirmacional (TCC): reservar em todos, depois confirmar ou cancelar as reservas."""
from __future__ import annotations

from comum.web import http

COMPRAS = "http://compra-ingressos"
CARRINHO = "http://carrinho-compras"


# [livro:ms_confirmacional]
async def comprar(compra: dict, pagamento: dict) -> None:
    reservas = []
    try:                                                   # try: cada serviço reserva, com prazo para expirar
        r = await http.post(f"{COMPRAS}/reservas-de-assentos", json=compra)
        r.raise_for_status(); reservas.append(r.headers["Location"])
        r = await http.post(f"{CARRINHO}/pre-autorizacoes", json=pagamento)
        r.raise_for_status(); reservas.append(r.headers["Location"])
    except Exception:
        for reserva in reservas:
            await http.delete(reserva)                     # cancel: libera o assento e a pré-autorização
        raise
    for reserva in reservas:
        await http.put(reserva)                            # confirm: a reserva vira compra e cobrança
# [/livro:ms_confirmacional]
