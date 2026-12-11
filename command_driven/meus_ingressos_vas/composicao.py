"""VAS Meus Ingressos em Command-Driven: orquestra comandos de consulta e compõe os resultados.

Sem eventos para assinar, o VAS não mantém uma visão própria: a cada consulta, pede os dados a
quem os tem, com comandos de consulta, e espera as respostas no seu webhook, recebidas por uma Projection. Quando
uma consulta depende da resposta da anterior, os pedidos se encadeiam.
"""
from __future__ import annotations

import asyncio
import os
from uuid import uuid4

from comum.caixas import Caixas, comando
from comum.web import app, json, resposta

SOURCE = "meus-ingressos-vas"
RESPOSTAS = os.environ.get("MEUS_INGRESSOS", "https://meus-ingressos.nossocinema.internal") + "/callbacks/respostas"   # sem .inbound: o webhook


class Pendentes:
    """Respostas esperadas, pelo id do comando de consulta que as pediu (o `inreplyto` da resposta)."""

    def __init__(self):
        self._futuros: dict[str, asyncio.Future] = {}

    def esperar(self, comando_id: str) -> asyncio.Future:
        f = asyncio.get_running_loop().create_future(); self._futuros[comando_id] = f; return f

    def chegou(self, resposta: dict) -> None:
        f = self._futuros.pop(resposta.get("inreplyto"), None)
        if f and not f.done():
            f.set_result(resposta)


# [livro:cd_result_composition]
class ComprasDoCliente:
    def __init__(self, caixas: Caixas, pendentes: Pendentes, prazo: float = 3.0):
        self.caixas, self.pendentes, self.prazo = caixas, pendentes, prazo

    async def consultar(self, destino: str, tipo: str, dados: dict, correlacao: str) -> dict:
        cmd = comando(tipo, dados, correlacao, SOURCE, RESPOSTAS)
        resposta = self.pendentes.esperar(cmd["id"])
        await self.caixas.enviar(f"{destino}.inbound", cmd)
        r = await asyncio.wait_for(resposta, timeout=self.prazo)
        if r["kind"] == "error":
            raise LookupError(r["data"])
        return r["data"]

    async def executar(self, cliente_id: str) -> dict:
        c = str(uuid4())
        # 1. as compras do cliente: só a Compra de Ingressos as tem
        compras = (await self.consultar("compras", "ConsultarComprasDoCliente", {"clienteId": cliente_id}, c))["compras"]
        # 2. com as compras em mãos, as sessões e os ingressos, em paralelo
        sessoes, ingressos = await asyncio.gather(
            self.consultar("programacao", "ConsultarSessoes", {"ids": [x["sessaoId"] for x in compras]}, c),
            self.consultar("ingressos", "ConsultarIngressos", {"compraIds": [x["id"] for x in compras]}, c))
        # 3. Result Composition: o VAS junta as respostas em uma única visão
        por_sessao = {s["id"]: s for s in sessoes["sessoes"]}
        por_compra = {i["compraId"]: i for i in ingressos["ingressos"]}
        return {"clienteId": cliente_id, "compras": [
            {**x, "sessao": por_sessao.get(x["sessaoId"]), "ingressos": por_compra.get(x["id"], {}).get("codigos", [])}
            for x in compras]}
# [/livro:cd_result_composition]


def rotas(compras_do_cliente: ComprasDoCliente):
    @app.get("/clientes/{id}/compras")                    # o BFF consulta o VAS, que orquestra as consultas
    async def compras(req):
        return json(await compras_do_cliente.executar(req.params["id"]))


def projection(pendentes: Pendentes):
    @app.post("/callbacks/respostas")                     # a Projection: as respostas chegam pelo webhook
    async def ao_responder(req):
        pendentes.chegou(req.json())
        return resposta(204)
