"""Generative Cell (Atendimento): os adaptadores de cada estilo."""
from __future__ import annotations

from comum.caixas import Caixas, Remetentes, RespostasAoRemetente, comando
from comum.canais import consumir, publicar
from comum.web import app, em_segundo_plano, http, json, resposta
from ..aplicacao.atendimento import Atender, OferecerAjuda, RespostaAtendimentoCliente

SOURCE = "atendimento-cell"


def request_driven(atender: Atender):
    # [livro:248]
    @app.post("/atendimento")
    async def atendimento(req):
        m = req.json()                                   # o cliente espera o agente raciocinar
        return json({"resposta": await atender.executar(m["clienteId"], m["mensagem"])})
    # [/livro:248]

    # [livro:249]
    @app.post("/atendimento/pedidos")
    async def atendimento_assincrono(req):
        m = req.json()
        async def responder():
            texto = await atender.executar(m["clienteId"], m["mensagem"])
            await http.post(m["callbackUrl"], json={"conversaId": m["conversaId"], "resposta": texto})
        em_segundo_plano(responder())                    # responde por webhook quando termina
        return resposta(202)
    # [/livro:249]


def event_driven(ajudar: OferecerAjuda):
    # [livro:250]
    @consumir("compra-ingressos.outbound")
    async def ao_receber(e):
        if e["type"] != "CompraExpirada":
            return
        texto = await ajudar.executar(e["data"])
        # o agente não muda estado nem publica eventos: a mensagem vai ao endpoint da notificação
        await http.post("http://notificacao-ui/mensagens", json={"clienteId": e["data"]["clienteId"], "texto": texto},
                        headers={"Idempotency-Key": e["id"]})
    # [/livro:250]


class FerramentasPorComando:
    # [livro:251]
    # ferramenta do agente: o comando vai para a caixa de entrada da Processing Cell
    async def reservar_assentos(self, compra_id, assentos, correlacao=None):
        await publicar("compra-ingressos.inbound", comando("ReservarAssentos", {"compraId": compra_id, "assentos": assentos},
                                                  correlacao, SOURCE))
    # [/livro:251]


def command_driven(atender: Atender, canal):
    # [livro:251]
    remetentes = Remetentes()
    resultados = RespostasAoRemetente(Caixas(canal), remetentes, SOURCE)   # a resposta vai a quem perguntou

    @consumir("atendimento.inbound")
    async def ao_receber(msg):
        remetentes.guardar(msg)
        if msg["kind"] == "question":                      # a mensagem do cliente é uma pergunta
            d = msg["data"]
            texto = await atender.executar(d["clienteId"], d["texto"], msg["correlationid"])
            await resultados.publicar(RespostaAtendimentoCliente(d["conversaId"], texto), msg["correlationid"])   # answer
    # [/livro:251]


def message_driven(atender: Atender):
    # [livro:252]
    @consumir("atendimento.inbound")                    # as mensagens do cliente chegam como perguntas
    async def ao_receber(pergunta):
        d = pergunta["data"]
        texto = await atender.executar(d["clienteId"], d["texto"], pergunta["correlationid"])
        await publicar("atendimento.outbound", {"kind": "answer", "type": "RespostaAtendimentoCliente",
                                                "correlationid": pergunta["correlationid"], "data": {"texto": texto}})
    # [/livro:252]
