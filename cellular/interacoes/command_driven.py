"""Interações em Command-Driven: comandos nas caixas de entrada; eventos na caixa de entrada de quem
pediu ou, quando quem pediu é o BFF, que só tem canal de saída, no seu webhook."""
from comum.caixas import comando
from comum.canais import consumir, publicar
from comum.web import app, resposta

WEBHOOK_CHECKOUT = "https://checkout.nossocinema.internal/callbacks/respostas"

SOURCE = "interacoes"


def respostas_do_checkout(atualizar):
    # [livro:293]
    @app.post("/callbacks/respostas")                  # a Projection do Checkout: o replyto dos seus comandos
    async def ao_responder(req):
        r = req.json()                                 # atualiza o modelo de leitura e avisa a notificação
        await atualizar.executar(r["data"]["compraId"], r["type"], r["correlationid"])
        return resposta(204)
    # [/livro:293]


class EntregaDominio:
    # [livro:294]
    async def reservar_assentos(self, compra_id, assentos, correlacao):
        await publicar("checkout-ingressos.outbound", comando("ReservarAssentos", {"compraId": compra_id, "assentos": assentos},
                                                    correlacao, SOURCE, WEBHOOK_CHECKOUT))     # o roteador entrega
    # [/livro:294]


class InteligenciaDominio:
    # [livro:295]
    async def reservar_assentos(self, compra_id, assentos, correlacao=None):            # ferramenta do agente
        await publicar("compra-ingressos.inbound", comando("ReservarAssentos", {"compraId": compra_id, "assentos": assentos},
                                                  correlacao, SOURCE, "atendimento.inbound"))
    # [/livro:295]


class InteligenciaInteligencia:
    # [livro:296]
    async def buscar(self, mensagem, correlacao):
        await publicar("conhecimento.inbound", {**comando("PerguntaConhecimento", {"pergunta": mensagem}, correlacao, SOURCE,
                                                          "atendimento.inbound"),
                                                "kind": "question"})                # perguntar não é mandar fazer
    # [/livro:296]
