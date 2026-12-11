"""Caso de uso do Checkout (BFF) em Command-Driven: enviar o comando e esperar o evento por um prazo.

O comando sai pelo canal de saída do BFF, `checkout-ingressos.outbound`, com o webhook do BFF no
`replyto`. Se o evento chega a tempo, a tela o recebe na mesma resposta; se não, recebe o
correlationid e segue pela notificação. Nada bloqueia além do prazo.
"""
from __future__ import annotations

import asyncio
import os
from uuid import uuid4

from comum.caixas import comando

SOURCE = "checkout-bff"
RESPOSTAS = os.environ.get("CHECKOUT", "https://checkout.nossocinema.internal") + "/callbacks/respostas"


class ReservarComEspera:
    def __init__(self, caixas, prazo: float = 2.0):
        self.caixas, self.prazo = caixas, prazo
        self.pendentes: dict[str, asyncio.Future] = {}             # correlationid -> resposta esperada

    # [livro:129]
    async def executar(self, compra_id: str, assentos: list[str]) -> tuple[int, dict]:
        cmd = comando("ReservarAssentos", {"compraId": compra_id, "assentos": assentos}, str(uuid4()), SOURCE,
                      responder_a=RESPOSTAS)                     # o replyto é o webhook do BFF
        self.pendentes[cmd["correlationid"]] = asyncio.get_running_loop().create_future()
        await self.caixas.enviar("checkout-ingressos.outbound", cmd)            # o roteador o leva a quem executa
        try:
            r = await asyncio.wait_for(self.pendentes[cmd["correlationid"]], timeout=self.prazo)   # espera com prazo
        except asyncio.TimeoutError:
            return 202, {"correlationid": cmd["correlationid"]}           # segue pela notificação
        finally:
            self.pendentes.pop(cmd["correlationid"], None)
        return (422 if r["kind"] == "error" else 200), r["data"]

    async def ao_receber(self, resultado: dict) -> None:                  # pelo webhook /callbacks/respostas
        if resultado["correlationid"] in self.pendentes:
            self.pendentes[resultado["correlationid"]].set_result(resultado)
    # [/livro:129]
