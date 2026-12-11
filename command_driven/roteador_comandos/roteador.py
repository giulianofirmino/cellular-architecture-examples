"""Roteador de comandos (Command-Driven): lê o canal de saída do BFF e entrega cada comando a quem o executa.

Com ele, o BFF não conhece as caixas de entrada dos contextos de domínio: só o tipo do comando.
"""
from __future__ import annotations

from comum.caixas import Caixas, mensagem_de_falha
from comum.web import json_loads

SOURCE = "roteador-comandos"

# [livro:cd_roteador]
ROTAS = {                                                 # tipo do comando -> caixa de entrada do dono
    "CriarCompra": "compra-ingressos.inbound",
    "ReservarAssentos": "compra-ingressos.inbound",
    "TrocarSessao": "compra-ingressos.inbound",
    "EmitirSegundaVia": "emissao-ingressos.inbound",
}


async def rotear(canal, origem: str = "checkout-ingressos.outbound"):
    caixas = Caixas(canal)
    fila = await canal.declare_queue(origem, durable=True)
    async with fila.iterator() as mensagens:
        async for m in mensagens:
            async with m.process():
                cmd = json_loads(m.body)
                destino = ROTAS.get(cmd["type"])
                if destino is None:                       # comando sem dono: falha técnica, para a operação
                    await caixas.enviar(f"{origem}.dlq", mensagem_de_falha(cmd, LookupError(cmd["type"]), SOURCE))
                    continue
                await caixas.enviar(destino, cmd)         # o replyto segue no comando: a resposta vai ao BFF
# [/livro:cd_roteador]
