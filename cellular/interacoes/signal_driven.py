"""Interações em Signal-Driven: cada célula emite e declara interesse; ninguém conhece canais."""
from uuid import uuid4

from signals import Signal


class EntregaEntrega:
    def __init__(self, signals):
        self.signals = signals

    # [livro:303]
    async def notificar(self, compra_id, situacao, correlacao):                    # Projection do Checkout
        await self.signals.emit(Signal.event("CompraAtualizada", correlationid=correlacao,
                                             data={"compraId": compra_id, "situacao": situacao}))
    # [/livro:303]


# [livro:304]
class EntregaDominio:
    def __init__(self, signals):
        self.signals = signals

    async def reservar_assentos(self, compra_id, assentos):
        await self.signals.emit(Signal.command("ReservarAssentos", correlationid=str(uuid4()),
                                               data={"compraId": compra_id, "assentos": assentos}))


def checkout_reage(signals, projetar):
    signals.on("AssentosReservados", lambda e: projetar.executar(e.get("compraId"), "ASSENTOS_RESERVADOS", e.correlationid))
# [/livro:304]


# [livro:305]
class EntregaInteligencia:
    def __init__(self, signals):
        self.signals = signals

    async def perguntar(self, conversa_id, cliente_id, texto):
        await self.signals.emit(Signal.question("PerguntaAtendimentoCliente", correlationid=conversa_id,
                                                data={"clienteId": cliente_id, "texto": texto}))


def checkout_recebe_resposta(signals, avisar):
    signals.on("RespostaAtendimentoCliente", lambda r: avisar.executar(r.correlationid, {"texto": r.get("texto")}))
# [/livro:305]


def compra_reage_ao_alerta(signals, suspender_do_cpf):
    # [livro:306]
    signals.on("FraudeDetectada", lambda a: suspender_do_cpf.executar(a.get("cpf")))      # Compra de Ingressos
    # [/livro:306]


class InteligenciaDominio:
    def __init__(self, signals):
        self.signals = signals

    # [livro:307]
    async def reservar_assentos(self, compra_id, assentos, correlacao=None):           # ferramenta do agente
        await self.signals.emit(Signal.command("ReservarAssentos", correlationid=correlacao,
                                               data={"compraId": compra_id, "assentos": assentos}))
    # [/livro:307]


# [livro:308]
class InteligenciaInteligencia:
    def __init__(self, signals):
        self.signals = signals

    async def perguntar(self, conversa, texto):
        await self.signals.emit(Signal.question("PerguntaConhecimento", correlationid=conversa, data={"pergunta": texto}))


def agente_recebe_conhecimento(signals, contexto):
    signals.on("RespostaConhecimento", lambda r: contexto.adicionar(r.correlationid, r.get("trechos")))
# [/livro:308]
