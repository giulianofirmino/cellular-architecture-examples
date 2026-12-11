"""Interações em Event-Driven: as ações são chamadas a endpoints, e os resultados chegam como eventos."""
import os

from comum.canais import consumir, publicar
from comum.web import http

COMPRAS = os.environ.get("COMPRAS", "http://compra-ingressos")
ATENDIMENTO = os.environ.get("ATENDIMENTO", "http://atendimento-cliente")
LIMITE = float(os.environ.get("LIMITE_RISCO", "0.8"))


class EntregaEntrega:
    # [livro:287]
    async def notificar(self, compra_id, situacao, correlacao):                    # Projection
        await publicar("notificacoes-ui.inbound", {"kind": "event", "type": "CompraAtualizada", "correlationid": correlacao,
                                                   "data": {"compraId": compra_id, "situacao": situacao}})
    # [/livro:287]


# [livro:288]
class EntregaDominio:
    async def reservar_assentos(self, compra_id, assentos):
        await http.post(f"{COMPRAS}/compras/{compra_id}/assentos", json={"assentos": assentos})


def projection_do_checkout(projetar):                  # o resultado chega pelo .inbound do Checkout
    consumir("checkout-ingressos.inbound", lambda e: projetar.executar(e["data"]["compraId"], e["type"], e["correlationid"]))
# [/livro:288]


# [livro:289]
class EntregaInteligencia:
    async def perguntar(self, conversa_id, texto, correlacao):     # aceita na hora (202): o agente responde depois
        await http.post(f"{ATENDIMENTO}/conversas/{conversa_id}/perguntas", json={"texto": texto},
                        headers={"correlationid": correlacao})


def respostas_do_agente(conversas):                    # a resposta chega pelo .inbound do Checkout
    @consumir("checkout-ingressos.inbound")
    async def ao_receber(r):
        if r["kind"] == "answer" and r["type"] == "RespostaAtendimentoCliente":
            await conversas.mostrar(r["correlationid"], r["data"]["texto"])
# [/livro:289]


def saga_por_eventos(conduzir):
    # [livro:290]
    consumir("compra-ingressos.outbound", lambda e: conduzir.executar(e["type"], e["kind"], e["data"], e["correlationid"], e["id"]))
    # [/livro:290]


def compra_reage_ao_risco(suspender):
    # [livro:291]
    @consumir("risco.outbound")                         # Compra de Ingressos
    async def ao_receber_risco(e):
        if e["data"]["score"] > LIMITE:
            await suspender.executar(e["data"]["compraId"], "RISCO_ALTO")
    # [/livro:291]


def agente_acompanha_a_compra(conversas):
    # [livro:292]
    consumir("compra-ingressos.outbound", lambda e: conversas.registrar(e["data"]["compraId"], e["type"]))
    # [/livro:292]
