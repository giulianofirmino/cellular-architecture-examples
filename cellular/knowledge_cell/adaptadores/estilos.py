"""Knowledge Cell (Base de Sinopses): os adaptadores de cada estilo."""
from __future__ import annotations

from dataclasses import dataclass

from comum.caixas import Caixas, Remetentes, RespostasAoRemetente
from comum.canais import consumir, publicar
from comum.web import app, em_segundo_plano, http, json, resposta
from nosso_cinema.comum.modelo import EventoDeDominio
from signals import Signal

from ..aplicacao.conhecimento import Buscar, Indexar

SOURCE = "base-sinopses-cell"


@dataclass(frozen=True)
class DocumentoIndexado(EventoDeDominio):
    filme_id: str


@dataclass(frozen=True)
class RespostaConhecimento(EventoDeDominio):
    kind = "answer"                                     # buscar não muda estado: é uma resposta, e não um evento
    conversa_id: str                                    # a pergunta, como chave do stream
    trechos: list


def request_driven(indexar: Indexar, buscar: Buscar):
    # [livro:260]
    @app.post("/documentos")
    async def documento(req):
        doc = req.json()
        async def indexar_e_avisar():                    # indexação assíncrona
            await indexar.executar(doc["id"], doc["texto"])
            await http.post(doc["callbackUrl"], json={"id": doc["id"], "situacao": "INDEXADO"})
        em_segundo_plano(indexar_e_avisar())
        return resposta(202)

    @app.get("/conhecimento")
    async def conhecimento(req):
        return json(await buscar.executar(req.query["pergunta"]))
    # [/livro:260]


def event_driven(indexar: Indexar):
    # [livro:261]
    @consumir("gestao-filmes.outbound")
    async def ao_receber(e):
        if e["type"] in ("FilmeCadastrado", "SinopseAlterada"):
            await indexar.executar(e["data"]["filmeId"], e["data"]["sinopse"])
    # [/livro:261]


def command_driven(indexar: Indexar, buscar: Buscar, canal):
    # [livro:262]
    remetentes = Remetentes()
    resultados = RespostasAoRemetente(Caixas(canal), remetentes, SOURCE)   # a resposta vai a quem pediu

    @consumir("conhecimento.inbound")
    async def ao_receber(cmd):
        remetentes.guardar(cmd)
        d, c = cmd["data"], cmd["correlationid"]
        if cmd["type"] == "IndexarDocumento":
            await indexar.executar(d["id"], d["texto"])
            await resultados.publicar(DocumentoIndexado(d["id"]), c)
        elif cmd["kind"] == "question":                     # PerguntaConhecimento, de um agente
            await resultados.publicar(RespostaConhecimento(c, await buscar.executar(d["pergunta"])), c)
    # [/livro:262]


def message_driven(indexar: Indexar):
    # [livro:263]
    @consumir("conhecimento.inbound")
    async def ao_receber(cmd):
        if cmd["type"] == "IndexarDocumento":
            await indexar.executar(cmd["data"]["id"], cmd["data"]["texto"])
            await publicar("conhecimento.outbound", {"kind": "event", "type": "DocumentoIndexado",
                                                     "correlationid": cmd["correlationid"], "data": {"id": cmd["data"]["id"]}})
    # [/livro:263]


def signal_driven(indexar: Indexar, buscar: Buscar, signals):
    # [livro:264]
    signals.on("SinopseAlterada", lambda e: indexar.executar(e.get("filmeId"), e.get("sinopse")))

    async def responder(p):
        await signals.emit(Signal.answer("RespostaConhecimento", correlationid=p.correlationid,
                                         data={"trechos": await buscar.executar(p.get("pergunta"))}))
    signals.on("PerguntaConhecimento", responder)
    # [/livro:264]
