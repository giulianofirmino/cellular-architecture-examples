"""Interações em Message-Driven: tudo sai pelo canal de saída de quem envia; os Reactive Patterns levam."""
from comum.caixas import comando
from comum.canais import consumir, publicar

SOURCE = "interacoes"


class EntregaEntrega:
    # [livro:297]
    async def notificar(self, compra_id, situacao, correlacao):                    # Projection
        await publicar("checkout-ingressos.outbound", {"kind": "event", "type": "CompraAtualizada", "correlationid": correlacao,
                                             "data": {"compraId": compra_id, "situacao": situacao}})
    # [/livro:297]


# [livro:298]
class EntregaDominio:
    async def reservar_assentos(self, compra_id, assentos, correlacao):
        await publicar("checkout-ingressos.outbound", comando("ReservarAssentos", {"compraId": compra_id, "assentos": assentos},
                                                    correlacao, SOURCE))


def projection_do_checkout(projetar):
    consumir("checkout-ingressos.inbound", lambda e: projetar.executar(e["data"]["compraId"], e["type"], e["correlationid"]))
# [/livro:298]


class EntregaInteligencia:
    # [livro:299]
    async def atender(self, cliente_id, conversa_id, texto, correlacao):
        await publicar("checkout-ingressos.outbound", {**comando("PerguntaAtendimentoCliente", {   # a mensagem é uma pergunta
            "clienteId": cliente_id, "conversaId": conversa_id, "texto": texto}, correlacao, SOURCE), "kind": "question"})
    # [/livro:299]


def translator_compra_risco():
    # [livro:300]
    # Translator: compra-ingressos.outbound -> risco.inbound
    @consumir("compra-ingressos.outbound")
    async def traduzir(e):
        if e["type"] == "CompraCriada":
            await publicar("risco.inbound", comando("CalcularRisco", {"compraId": e["data"]["compraId"],
                                                                      "cpf": e["data"]["cpf"]}, e["correlationid"], SOURCE))
    # [/livro:300]


class InteligenciaDominio:
    # [livro:301]
    async def reservar_assentos(self, compra_id, assentos, correlacao=None):            # ferramenta do agente
        await publicar("atendimento.outbound", comando("ReservarAssentos", {"compraId": compra_id, "assentos": assentos},
                                                       correlacao, SOURCE))
    # [/livro:301]


# [livro:302]
class InteligenciaInteligencia:
    async def buscar(self, mensagem, correlacao):
        await publicar("atendimento.outbound", {**comando("PerguntaConhecimento", {"pergunta": mensagem}, correlacao, SOURCE),
                                                "kind": "question"})                # perguntar não é mandar fazer


def conhecimento_encontrado(contexto):
    @consumir("atendimento.inbound")
    async def ao_receber(e):
        if e["type"] == "RespostaConhecimento":
            await contexto.adicionar(e["correlationid"], e["data"]["trechos"])
# [/livro:302]
