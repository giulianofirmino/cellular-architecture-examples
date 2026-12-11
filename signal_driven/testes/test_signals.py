"""Testa os sinais do Nosso Cinema em Signal-Driven, em memória (sem Kafka, RabbitMQ nem registry).

    python signal_driven/testes/test_signals.py      (a partir da pasta exemplos)

Usa a biblioteca signals (a mesma do signal-driven-fabric) com um Signal Stream em memória, que
entrega cada sinal às células que declararam interesse nele, e reproduz os fluxos do capítulo:
evento, comando, resultado, erro, falha, pergunta e resposta, ferramentas dos agentes e alerta.
"""
import asyncio
import pathlib
import sys
from types import SimpleNamespace

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "signal_driven")]

from nosso_cinema.carrinho_compras.aplicacao import GatewayIndisponivel  # noqa: E402
from signal_driven.agentes.ferramentas import Ferramentas  # noqa: E402
from signal_driven.atendimento_cliente_agt.adaptadores import sinais as atendimento  # noqa: E402
from signal_driven.carrinho_compras.adaptadores import sinais as carrinho  # noqa: E402
from signal_driven.compra_ingressos.adaptadores import sinais as compra  # noqa: E402
from signal_driven.meus_ingressos_vas.adaptadores import sinais as meus_ingressos  # noqa: E402
from signal_driven.meus_ingressos_vas.modelo.visao import completa, resumo  # noqa: E402
from signal_driven.ocupacao_sessoes_vas import aplicacao as ocupacao_app  # noqa: E402
from signal_driven.ocupacao_sessoes_vas.adaptadores import sinais as ocupacao_sessoes  # noqa: E402
from signal_driven.ocupacao_sessoes_vas.modelo.ocupacao import LUGARES, Ocupacao  # noqa: E402
from signal_driven.gestao_filmes.adaptadores import sinais as gestao_filmes  # noqa: E402
from datetime import datetime  # noqa: E402
from signal_driven.meus_ingressos_mfe.adaptadores import sinais as meus_ingressos_mfe  # noqa: E402
from signals import Cell, Signal  # noqa: E402
from signals.cliente import SignalStreamConfig, StreamSignalClient  # noqa: E402
from signals.signal import de_json, para_json  # noqa: E402


class StreamEmMemoria:
    """O Signal Stream em memória: guarda o que foi emitido e entrega a quem declarou interesse."""

    def __init__(self):
        self.celulas, self.emitidos = [], []

    def conectar(self, cell: Cell) -> StreamSignalClient:
        c = StreamSignalClient(cell, SignalStreamConfig("memoria", "memoria", "1.0.0"), 1,
                               SimpleNamespace(publish=self.emitidos.append), SimpleNamespace(receive=None))
        self.celulas.append(c)
        for outra in self.celulas:                   # as ações do grupo, como o registry as informaria
            outra.actions = self.acoes(outra.context)
        return c

    def acoes(self, cell: Cell) -> list[dict]:
        grupos = {w.get("contextGroup") for w in cell.wildcards if w.get("kind") == "command"}
        executados = {t for c in self.celulas for t in c.context.interests}
        return [{"name": m.type, "description": m.descricao, "contextGroup": m.contextgroup, "version": m.atual,
                 "input_schema": m.schemas[m.atual], "produces": list(m.produz)}
                for c in self.celulas for m in c.context.messages.values()
                if m.produz and m.type in executados and m.contextgroup in grupos]

    def interessa(self, c: StreamSignalClient, s: Signal) -> bool:
        if s.type in c.context.interests:
            return all(s.data.get(k) == v for k, v in c.context.filters.get(s.type, {}).items())
        if s.type in {p for a in c.actions for p in a["produces"]}:
            return True
        return any((not w.get("kind") or w["kind"] == s.kind) and
                   (not w.get("contextGroup") or w["contextGroup"] == s.contextgroup) for w in c.context.wildcards)

    async def entregar(self):
        while self.emitidos:
            s = de_json(para_json(self.emitidos.pop(0)))   # o sinal atravessa o Stream em JSON
            for c in self.celulas:
                if c.context.name != s.source and self.interessa(c, s):
                    await c.dispatch(s)


def conferir(condicao, mensagem):
    if not condicao:
        raise AssertionError(mensagem)
    print("  ok ·", mensagem)


class VisaoMemoria:
    """A visão do Meus Ingressos em memória, com as mesmas operações da VisaoMongo."""
    def __init__(self):
        self.compras = {}

    async def compor(self, compra_id, parte, campos, versao):
        doc = self.compras.setdefault(compra_id, {"_id": compra_id, "versao": {}})
        if parte not in doc["versao"] or doc["versao"][parte] < versao:
            doc[parte], doc["versao"][parte] = campos, versao

    async def enriquecer(self, sessao_id, campos):
        for d in self.compras.values():
            if d.get("compra", {}).get("sessao") == sessao_id:
                d["sessao"] = campos

    async def marcar_suspeita(self, cpf):
        for doc in self.compras.values():
            if doc.get("compra", {}).get("cpf") == cpf:
                doc["suspeita"] = True

    async def completas(self):                              # o change stream, em memória: as partes presentes
        for doc in list(self.compras.values()):
            if completa(doc):
                yield doc

    async def marcar_emitida(self, compra_id):
        self.compras[compra_id]["emitidaEm"] = True

    async def resumo(self, compra_id):
        doc = self.compras.get(compra_id)
        return resumo(doc) if doc else None


class SinaisMemoria:
    """Os sinais e as agregações da Ocupação de Sessões em memória; a soma faz o papel do $group do banco."""
    def __init__(self):
        self.sinais, self.ocupacoes, self.relogio = {}, {}, 0

    async def guardar(self, s, sessao_id):
        if s.id in self.sinais:                             # o id do envelope descarta a reentrega
            return
        self.sinais[s.id] = {"sessao": sessao_id, "compra": s.get("compraId"), "tipo": s.type,
                             "lugares": LUGARES[s.type](s.data)}
        da_sessao = [x for x in self.sinais.values() if x["sessao"] == sessao_id]
        self.relogio += 1
        r = self.ocupacoes.setdefault(sessao_id, {"_id": sessao_id})
        r.update(lugares=sum(x["lugares"] for x in da_sessao),
                 compras=sum(1 for x in da_sessao if x["tipo"] == "IngressosEmitidos"), agregadaEm=self.relogio)

    async def sessao_da_compra(self, compra_id):
        return next((x["sessao"] for x in self.sinais.values() if x["tipo"] == "IngressosEmitidos"
                     and x["compra"] == compra_id), None)

    async def ocupacao(self, sessao_id):
        r = self.ocupacoes.get(sessao_id)
        return Ocupacao(r["lugares"], r["compras"]) if r else None

    async def novas_agregacoes(self):                         # o change stream, em memória
        for r in list(self.ocupacoes.values()):
            if r.get("emitidaEm") is None or r["agregadaEm"] > r["emitidaEm"]:
                yield dict(r)

    async def marcar_emitida(self, sessao_id, agregada_em):
        self.ocupacoes[sessao_id]["emitidaEm"] = agregada_em


class Registro:
    """Caso de uso falso: guarda as chamadas."""
    def __init__(self, retorno=None, erro=None):
        self.chamadas, self.retorno, self.erro = [], retorno, erro

    async def executar(self, *args, **kwargs):
        self.chamadas.append(args)
        if self.erro:
            raise self.erro
        return self.retorno


async def principal():
    stream = StreamEmMemoria()

    print("Evento e comando")
    emissao = stream.conectar(Cell.named("emissao-ingressos").in_group("Vendas").emits("IngressosEmitidos"))
    envio = stream.conectar(Cell.named("envio-ingressos")
                            .interested_in("IngressosEmitidos", where={"canal": "aplicativo"}, version="V1"))
    recebidos = []
    envio.on("IngressosEmitidos", recebidos.append)
    await emissao.emit(Signal.event("IngressosEmitidos", correlationid="c1", data={"compraId": "1", "canal": "aplicativo"}))
    await emissao.emit(Signal.event("IngressosEmitidos", correlationid="c2", data={"compraId": "2", "canal": "bilheteria"}))
    await stream.entregar()
    conferir([r.get("compraId") for r in recebidos] == ["1"], "o interesse com where recebe só o que atende ao filtro")
    s = recebidos[0]
    conferir(s.source == "emissao-ingressos" and s.id and s.time and s.contextgroup == "Vendas",
             "a biblioteca preenche id, source, time e o grupo de contextos")

    estornar, aprovar = Registro(), Registro(erro=GatewayIndisponivel("tempo esgotado"))
    sinais_carrinho = stream.conectar(carrinho.CELULA)
    carrinho.receber(SimpleNamespace(on=sinais_carrinho.on, emit=sinais_carrinho.emit, start=lambda: None),
                     aprovar, estornar, Registro())
    orquestracao = stream.conectar(Cell.named("orquestracao-teste").in_group("Vendas")
                                   .emits("EstornarPagamento", "AprovarPagamento").interested_in("PagamentoIndisponivel"))
    falhas = []
    orquestracao.on("PagamentoIndisponivel", falhas.append)
    await orquestracao.emit(Signal.command("EstornarPagamento", correlationid="c3", data={"compraId": "3"}))
    await stream.entregar()
    conferir(estornar.chamadas == [("3", "c3")], "o comando chega a quem declarou interesse nele e é executado")

    print("Falha")
    await orquestracao.emit(Signal.command("AprovarPagamento", correlationid="c4", data={"compraId": "4", "valor": 3000}))
    await stream.entregar()
    conferir(falhas and falhas[0].kind == "failure" and falhas[0].correlationid == "c4",
             "o gateway indisponível vira PagamentoIndisponivel, com kind failure")

    print("Resultado, ações e ferramentas")
    tela = stream.conectar(Cell.named("meus-ingressos")
                           .emits(meus_ingressos_mfe.CANCELAR_COMPRA, meus_ingressos_mfe.CONSULTAR_SITUACAO_COMPRA)
                           .interested_in("SituacaoCompra"))
    sinais_compra = stream.conectar(compra.CELULA)
    consultar = Registro(retorno=SimpleNamespace(situacao=SimpleNamespace(value="CONFIRMADA")))
    compra.receber(SimpleNamespace(on=sinais_compra.on, emit=sinais_compra.emit, start=lambda: None),
                   SimpleNamespace(executar=Registro().executar), Registro(), consultar, Registro())
    situacoes = []
    tela.on("SituacaoCompra", situacoes.append)
    await tela.emit(Signal.command("ConsultarSituacaoCompra", correlationid="c5", data={"compraId": "5"}))
    await stream.entregar()
    conferir(situacoes and situacoes[0].kind == "result" and situacoes[0].get("situacao") == "CONFIRMADA",
             "ConsultarSituacaoCompra produz o resultado SituacaoCompra, com o mesmo correlationId")
    try:
        await tela.emit(Signal.command("CancelarCompra", data={"compraId": "5"}))
        conferir(False, "o schema da descrição recusa o comando sem motivo")
    except ValueError:
        conferir(True, "o schema declarado por quem emite recusa o comando sem motivo")

    agente = stream.conectar(atendimento.ATENDIMENTO
                             .interested_in("*", context_group="Vendas", kind="command")
                             .interested_in("*", context_group="Vendas", kind="alert"))
    ferramentas = atendimento.ferramentas(agente)
    nomes = {d["name"] for d in ferramentas.definicoes()}
    conferir({"CancelarCompra", "ConsultarSituacaoCompra", "PerguntaRecomendacaoFilmes"} <= nomes,
             "as ações do grupo Vendas e a pergunta declarada viram ferramentas do modelo")
    conferir(all("executor" not in a and "source" not in a for a in agente.actions),
             "as ações não dizem quem as executa")

    async def chamar_e_entregar(nome, entrada):
        chamada = asyncio.create_task(ferramentas.chamar(nome, entrada, "conv-1", prazo=1))
        await asyncio.sleep(0.05)
        await stream.entregar()
        return await chamada
    retorno = await chamar_e_entregar("ConsultarSituacaoCompra", {"compraId": "6"})
    conferir(retorno["tipo"] == "SituacaoCompra" and retorno["natureza"] == "result",
             "chamar a ferramenta é emitir o comando e esperar o que ele produz")

    print("Pergunta e resposta")
    especialista = stream.conectar(Cell.named("recomendacao-filmes").in_group("Atendimento")
                                   .emits("RespostaRecomendacaoFilmes").interested_in("PerguntaRecomendacaoFilmes"))

    async def responder(p: Signal):
        await especialista.emit(Signal.answer("RespostaRecomendacaoFilmes", correlationid=p.correlationid,
                                              data={"resposta": "Uma animação no sábado às 15h."}))
    especialista.on("PerguntaRecomendacaoFilmes", responder)
    retorno = await chamar_e_entregar("PerguntaRecomendacaoFilmes", {"pergunta": "Que filme para duas crianças?"})
    conferir(retorno["tipo"] == "RespostaRecomendacaoFilmes" and retorno["natureza"] == "answer" and retorno["resposta"],
             "a pergunta é uma ferramenta do modelo: a resposta volta pelo correlationId da chamada")

    print("Alerta")
    deteccao = stream.conectar(Cell.named("deteccao-fraudes").in_group("Vendas").emits("FraudeDetectada"))
    restritos = []
    agente.on("FraudeDetectada", lambda a: restritos.append(a.get("cpf")))
    await deteccao.emit(Signal.alert("FraudeDetectada", data={"cpf": "123", "nivel": "alto", "validoAte": "2026-06-21"}))
    await stream.entregar()
    conferir(restritos == ["123"], 'o alerta de Vendas chega ao agente pelo interesse "*" com kind="alert"')

    print("Composição de dados para apresentação")
    sinais_vas = stream.conectar(meus_ingressos.CELULA)
    visao_compras = VisaoMemoria()
    meus_ingressos.receber(SimpleNamespace(on=sinais_vas.on, emit=sinais_vas.emit, start=lambda: None), visao_compras)
    sinais_filmes = stream.conectar(gestao_filmes.CELULA)
    sessao_s1 = (SimpleNamespace(sala="3", inicio=datetime(2026, 11, 21, 20)), SimpleNamespace(titulo="Planeta Areia", classificacao="14"))
    gestao_filmes.receber(SimpleNamespace(on=sinais_filmes.on, emit=sinais_filmes.emit, start=lambda: None),
                          Registro(retorno=sessao_s1))
    vendas = stream.conectar(Cell.named("compra-ingressos-teste").in_group("Vendas")
                             .emits("CompraCriada", "AssentosReservados"))
    notificacao = stream.conectar(Cell.named("notificacao-ui").in_group("Vendas").interested_in("CompraConsolidada"))
    pagamentos = stream.conectar(Cell.named("carrinho-compras-teste").in_group("Vendas").emits("PagamentoAprovado"))
    ingressos = stream.conectar(Cell.named("emissao-ingressos-teste").in_group("Vendas").emits("IngressosEmitidos"))
    telas = stream.conectar(Cell.named("checkout-ingressos").in_group("Vendas")
                            .emits("ConsultarResumoCompra").interested_in("ResumoCompra"))
    anuncios, resumos = [], []
    notificacao.on("CompraConsolidada", anuncios.append)
    telas.on("ResumoCompra", resumos.append)
    await ingressos.emit(Signal.event("IngressosEmitidos", correlationid="k1",            # chega antes das outras partes
                                      data={"compraId": "k1", "sessaoId": "s1", "ingressos": ["A1-77"], "assentos": ["A1"]}))
    await vendas.emit(Signal.event("CompraCriada", correlationid="k1",
                                   data={"compraId": "k1", "clienteId": "cli", "sessaoId": "s1", "cpf": "999"}))
    await stream.entregar()
    await meus_ingressos.propagar(sinais_vas, visao_compras)
    await stream.entregar()
    conferir(not anuncios, "enquanto falta uma parte, o banco não entrega a compra ao publicador")
    await vendas.emit(Signal.event("AssentosReservados", correlationid="k1",
                                   data={"compraId": "k1", "sessaoId": "s1", "assentos": ["A1"], "valor": 3000, "ingressos": []}))
    await pagamentos.emit(Signal.event("PagamentoAprovado", correlationid="k1",
                                       data={"compraId": "k1", "pagamentoId": "p1", "valor": 3000}))
    await stream.entregar()
    await meus_ingressos.propagar(sinais_vas, visao_compras)              # o publicador, a partir da gravação
    await meus_ingressos.propagar(sinais_vas, visao_compras)              # de novo: nada a emitir
    await stream.entregar()
    conferir(len(anuncios) == 1 and anuncios[0].get("filme") == "Planeta Areia" and anuncios[0].get("situacao") == "CONCLUIDA",
             "com todas as partes presentes, em qualquer ordem, o banco entrega a compra e CompraConsolidada é propagado uma única vez")
    await deteccao.emit(Signal.alert("FraudeDetectada", data={"cpf": "999", "nivel": "alto", "validoAte": "2026-11-22"}))
    await telas.emit(Signal.command("ConsultarResumoCompra", correlationid="q1", data={"compraId": "k1"}))
    await stream.entregar()
    conferir(resumos and resumos[0].get("suspeita") is True and resumos[0].get("sala") == "3",
             "o alerta, com outra chave (o CPF), também compõe a visão, enriquecida pelo comando ConsultarSessao")

    print("Event Aggregation")
    guardados = SinaisMemoria()
    sinais_ocup = stream.conectar(ocupacao_sessoes.CELULA)
    ocupacao_sessoes.receber(SimpleNamespace(on=sinais_ocup.on, emit=sinais_ocup.emit, start=lambda: None),
                             guardados, ocupacao_app.OcupacaoAtual(guardados))
    gestor = stream.conectar(Cell.named("programacao-sessao").in_group("Programação")
                             .emits("ConsultarOcupacaoSessoes").interested_in("OcupacaoSessoes"))
    emissao2 = stream.conectar(Cell.named("emissao-ingressos-reducao").in_group("Vendas")
                               .emits("IngressosEmitidos", "IngressoCancelado"))
    ocupacoes = []
    gestor.on("OcupacaoSessoes", ocupacoes.append)
    emitido = Signal.event("IngressosEmitidos", correlationid="o1",
                           data={"compraId": "o1", "sessaoId": "s9", "ingressos": ["X1", "X2"], "assentos": ["B1", "B2"]})
    await emissao2.emit(emitido)
    stream.emitidos.append(stream.emitidos[-1])                   # o mesmo sinal entregue duas vezes
    await emissao2.emit(Signal.event("IngressoCancelado", correlationid="o1",
                                      data={"compraId": "o1", "codigo": "X2", "assento": "B2"}))
    await gestor.emit(Signal.command("ConsultarOcupacaoSessoes", correlationid="q2", data={"sessaoId": "s9"}))
    await stream.entregar()
    conferir(ocupacoes and ocupacoes[0].get("lugares") == 1 and ocupacoes[0].get("compras") == 1,
             "a agregação soma os ingressos emitidos e subtrai o cancelado, que só traz a compra, e ignora a reentrega")
    conferir(await guardados.ocupacao("s9") == Ocupacao(1, 1), "a agregação é feita pelo banco sobre os sinais guardados")
    calculadas = []
    painel = stream.conectar(Cell.named("painel-ocupacao").in_group("Programação").interested_in("OcupacaoCalculada"))
    painel.on("OcupacaoCalculada", calculadas.append)
    await ocupacao_sessoes.propagar(sinais_ocup, guardados)
    await ocupacao_sessoes.propagar(sinais_ocup, guardados)             # sem nova agregação, nada a emitir
    await stream.entregar()
    conferir(len(calculadas) == 1 and calculadas[0].get("lugares") == 1,
             "cada nova agregação gravada pelo banco é propagada como OcupacaoCalculada, uma vez")

    print("Envelope")
    s = Signal.event("IngressosEmitidos", correlationid="c9", data={"compraId": "9"})
    conferir(de_json(para_json(s)) == s, "o sinal vai e volta em JSON sem perda")
    try:
        Signal("x", kind="diagnostic")
        conferir(False, "kind desconhecido é recusado")
    except ValueError:
        conferir(True, "kind desconhecido é recusado")


asyncio.run(principal())
print("todos os testes passaram")
