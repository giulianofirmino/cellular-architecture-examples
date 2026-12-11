"""Gera a documentação das APIs de todas as aplicações dos exemplos, a partir do próprio código.

    python laboratorio/gerar_docs.py          (ou: python cinema.py docs)

Grava em docs/api/:
  <arquitetura>/<aplicacao>.openapi.json    OpenAPI 3.1 das rotas HTTP (@app.get, @app.post...)
  <arquitetura>/<aplicacao>.asyncapi.json   AsyncAPI 3.0 dos canais (tópicos, filas, streams e sinais)
  grpc/<arquivo>.json e .md                 os serviços, RPCs e mensagens de cada .proto
  indice.json                               o índice que o portal (docs/index.html) lê
  README.md                                 o mesmo índice, para ler no GitHub

Como cada parte é lida:
- HTTP: a AST de cada módulo. O caminho e o método vêm do decorador; o corpo, dos campos lidos de
  req.json(); cabeçalhos e query, de req.headers e req.query; as respostas, de json(..., status=N)
  e resposta(N). Cada operação aponta o arquivo e a linha de onde saiu.
- Mensagens: os canais (<contexto>.outbound, .inbound, .dls...) em chamadas que publicam
  (send_and_wait, publicar, EventosNoKafka...) ou consomem (consumidor, @consumir, declare_queue...).
  Os eventos de cada canal de saída vêm das classes de evento de domínio do nosso_cinema; os comandos,
  do "type" das mensagens montadas no código.
- Sinais (Signal-Driven e Cellular): as declarações das células (Cell): o que cada uma emite, o
  que lhe interessa e os schemas de cada sinal, como o Signal Registry os recebe.
- gRPC: os arquivos .proto.
A documentação é regerada a cada `python cinema.py docs`; não edite os arquivos gerados à mão.
"""
from __future__ import annotations

import ast
import dataclasses
import importlib
import inspect
import json
import pathlib
import re
import sys
import typing
from collections import defaultdict

RAIZ = pathlib.Path(__file__).resolve().parents[1]
PROTO_DO_SERVICO: dict[str, str] = {}
sys.path[:0] = [str(RAIZ), str(RAIZ / "signal_driven")]
SAIDA = RAIZ / "docs" / "api"
ARQUITETURAS = json.loads((RAIZ / "laboratorio" / "arquiteturas.json").read_text(encoding="utf-8"))
METODOS = {"get", "post", "put", "patch", "delete", "query"}
TOPICO_LIVRE = re.compile(r"^[a-z][a-z0-9_]*(?:[._-][a-z0-9_]+)*$")
CANAL = re.compile(r"^[a-z][a-z0-9_-]*\.(outbound|inbound|dls|respostas|signals)(\.[a-z0-9_.-]+)?$")
PUBLICA = {"send_and_wait", "send", "publicar", "publish", "EventosNoKafka", "SuperStreamProducer", "NewTopic",
           "produce", "declare_exchange", "emitir", "enviar"}
CONSOME = {"consumidor", "consumir", "subscribe", "declare_queue", "SuperStreamConsumer", "consumidor_compartilhado",
           "AIOKafkaConsumer", "assinar", "receber", "pull_subscribe"}
CONTEXTOS = {"compra-ingressos": "compra_ingressos", "gestao-filmes": "gestao_filmes",
             "carrinho-compras": "carrinho_compras", "emissao-ingressos": "emissao_ingressos"}


def sem_vazios(valor):
    """Tira as chaves com None (o OpenAPI e a AsyncAPI não aceitam null onde esperam texto)."""
    if isinstance(valor, dict):
        return {k: sem_vazios(v) for k, v in valor.items() if v is not None}
    if isinstance(valor, list):
        return [sem_vazios(v) for v in valor]
    return valor


def rel(p: pathlib.Path) -> str:
    return p.relative_to(RAIZ).as_posix()


def aplicacao_de(arquivo: pathlib.Path, arquitetura: str) -> str:
    """O serviço do manifesto a que o arquivo pertence (compra-ingressos); fora de um serviço, a pasta do
    exemplo (comunicacao, antipadroes...)."""
    rel_arq = rel(arquivo)
    servicos = ARQUITETURAS.get(arquitetura, {}).get("servicos", {})
    donos = [(len(s["pasta"]), nome) for nome, s in servicos.items()
             if rel_arq == s["pasta"] or rel_arq.startswith(s["pasta"] + "/")]
    if donos:
        return max(donos)[1]
    partes = arquivo.relative_to(RAIZ / arquitetura).parts
    return partes[0] if len(partes) > 1 else arquivo.stem


def e_servico(arquitetura: str, app: str) -> bool:
    return app in ARQUITETURAS.get(arquitetura, {}).get("servicos", {})


def titulo(nome: str) -> str:
    nome = nome.replace("-", "_")
    acentos = {"gestao": "gestão", "emissao": "emissão", "sessao": "sessão", "sessoes": "sessões", "notificacao": "notificação",
               "celula": "célula", "abstracao": "abstração", "apresentacao": "apresentação", "orquestracao": "orquestração",
               "deteccao": "detecção", "recomendacao": "recomendação", "ocupacao": "ocupação", "cobranca": "cobrança",
               "lancamento": "lançamento", "comunicacao": "comunicação", "preparacao": "preparação", "padroes": "padrões",
               "adaptacao": "adaptação", "transacoes": "transações", "monolito": "monólito", "interacoes": "interações",
               "antipadroes": "antipadrões"}
    nome = "_".join(acentos.get(p, p) for p in nome.split("_"))
    siglas = {"bff": "BFF", "vas": "VAS", "mfe": "MFE", "agt": "AGT", "inf": "INF", "a2a": "A2A", "mcp": "MCP",
              "api": "API", "rag": "RAG", "grpc": "gRPC", "acl": "ACL", "sse": "SSE"}
    return " ".join(siglas.get(p, p[:1].upper() + p[1:] if i == 0 else p) for i, p in enumerate(nome.split("_")))


# ---------------------------------------------------------------- HTTP (OpenAPI)

def nome_da_funcao(no) -> str | None:
    if isinstance(no, ast.Name):
        return no.id
    if isinstance(no, ast.Attribute):
        return no.attr
    return None


def rota_do_decorador(dec) -> tuple[str, str] | None:
    """@app.post("/x") -> ("post", "/x")"""
    if (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr in METODOS
            and isinstance(dec.func.value, ast.Name) and dec.func.value.id == "app"
            and dec.args and isinstance(dec.args[0], ast.Constant) and isinstance(dec.args[0].value, str)):
        return dec.func.attr, dec.args[0].value
    return None


def literal(no):
    try:
        return ast.literal_eval(no)
    except Exception:  # noqa: BLE001
        return None


def tipo_json(no) -> dict:
    if isinstance(no, ast.Constant):
        return {bool: {"type": "boolean"}, int: {"type": "integer"}, float: {"type": "number"},
                str: {"type": "string"}}.get(type(no.value), {})
    if isinstance(no, (ast.List, ast.ListComp, ast.Tuple)):
        return {"type": "array", "items": {}}
    if isinstance(no, (ast.Dict, ast.DictComp)):
        return objeto_de(no) if isinstance(no, ast.Dict) else {"type": "object"}
    if isinstance(no, ast.JoinedStr):
        return {"type": "string"}
    if isinstance(no, ast.Attribute) and no.attr in ("id", "situacao", "value", "codigo", "code"):
        return {"type": "string"}
    if isinstance(no, ast.Attribute) and no.attr in ("centavos", "valor", "total", "quantidade"):
        return {"type": "integer"}
    return {}


def objeto_de(no: ast.Dict) -> dict:
    props = {}
    for k, v in zip(no.keys, no.values):
        if isinstance(k, ast.Constant) and isinstance(k.value, str):
            props[k.value] = tipo_json(v)
    return {"type": "object", "properties": props} if props else {"type": "object"}


class LeitorDoHandler(ast.NodeVisitor):
    """Lê o que o handler usa da requisição e o que ele responde."""

    def __init__(self):
        self.corpo, self.corpo_inteiro = {}, False
        self.headers, self.query = {}, {}
        self.respostas: dict[int, dict] = {}
        self.json_vars: set[str] = set()
        self.repassado: list[str] = []      # chamadas que recebem o corpo inteiro: comprar.executar(req.json())

    def _e_req_json(self, no) -> bool:
        return (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr == "json"
                and isinstance(no.func.value, ast.Name) and no.func.value.id in ("req", "requisicao"))

    def _e_json_de_req(self, no) -> bool:
        if isinstance(no, ast.BoolOp):                                   # req.json() or {}
            return any(self._e_json_de_req(v) for v in no.values)
        return self._e_req_json(no) or (isinstance(no, ast.Name) and no.id in self.json_vars)

    def visit_Assign(self, no):
        alvos = no.targets[0].elts if isinstance(no.targets[0], ast.Tuple) else no.targets
        valores = no.value.elts if isinstance(no.value, ast.Tuple) else [no.value]
        for alvo, valor in zip(alvos, valores):
            if isinstance(alvo, ast.Name) and self._e_json_de_req(valor):
                self.json_vars.add(alvo.id)
        self.generic_visit(no)

    def _campo(self, alvo, chave: str, obrigatorio: bool):
        if self._e_json_de_req(alvo):
            self.corpo.setdefault(chave, obrigatorio)
        elif isinstance(alvo, ast.Attribute) and isinstance(alvo.value, ast.Name) and alvo.value.id in ("req",):
            if alvo.attr == "headers":
                self.headers.setdefault(chave, obrigatorio)
            elif alvo.attr == "query":
                self.query.setdefault(chave, obrigatorio)

    def visit_Subscript(self, no):
        chave = literal(no.slice)
        if isinstance(chave, str):
            self._campo(no.value, chave, True)
        self.generic_visit(no)

    def visit_Call(self, no):
        f = no.func
        if isinstance(f, ast.Attribute) and f.attr == "get" and no.args:
            chave = literal(no.args[0])
            if isinstance(chave, str):
                self._campo(f.value, chave, False)
        if (isinstance(f, ast.Name) and f.id in ("dict",)) or self._e_req_json(no):
            pass
        if any(self._e_json_de_req(a) for a in no.args) and not self._e_req_json(no):
            try:
                self.repassado.append(ast.unparse(f))
            except Exception:  # noqa: BLE001
                pass
        nome = nome_da_funcao(f)
        if nome == "json" and not (isinstance(f, ast.Attribute)) and no.args:
            status = 200
            for kw in no.keywords:
                if kw.arg == "status" and isinstance(literal(kw.value), int):
                    status = literal(kw.value)
            if len(no.args) > 1 and isinstance(literal(no.args[1]), int):
                status = literal(no.args[1])
            self.respostas[status] = tipo_json(no.args[0]) or {"type": "object"}
        elif nome in ("resposta", "Resposta") and no.args and isinstance(literal(no.args[0]), int):
            corpo = tipo_json(no.args[1]) if len(no.args) > 1 else None
            self.respostas.setdefault(literal(no.args[0]), corpo)
        elif nome == "html":
            self.respostas.setdefault(200, {"type": "string", "x-tipo": "text/html"})
        self.generic_visit(no)

    def visit_Name(self, no):
        if no.id in self.json_vars:
            pass
        self.generic_visit(no)


def operacoes_http(arquivo: pathlib.Path) -> list[dict]:
    try:
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    funcoes = {n.name: n for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    achadas = []
    for no in ast.walk(arvore):
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in no.decorator_list:
                r = rota_do_decorador(dec)
                if r:
                    achadas.append((r, no, dec.lineno))
        # app.post("/x")(handler): registro sem decorador
        if (isinstance(no, ast.Call) and isinstance(no.func, ast.Call) and rota_do_decorador(no.func)
                and no.args and isinstance(no.args[0], ast.Name) and no.args[0].id in funcoes):
            achadas.append((rota_do_decorador(no.func), funcoes[no.args[0].id], no.lineno))

    ops = []
    for no in ast.walk(arvore):                     # tabelas de rotas, como ROTAS da bilheteria (rota -> sinal)
        if isinstance(no, ast.Dict) and no.keys:
            for k, v in zip(no.keys, no.values):
                chave, valor = literal(k), literal(v)
                if (isinstance(chave, tuple) and len(chave) == 2 and str(chave[0]).lower() in METODOS
                        and str(chave[1]).startswith("/")):
                    destino = f"vira o sinal {valor[0]} `{valor[1]}`" if isinstance(valor, tuple) and len(valor) == 2 else repr(valor)
                    ops.append({"metodo": chave[0].lower(), "caminho": chave[1], "funcao": f"{chave[0].lower()}_{re.sub(r'\W+', '_', chave[1]).strip('_')}",
                                "linha": k.lineno, "doc": f"Rota da tela que {destino}.", "comentario": "",
                                "params": re.findall(r"\{(\w+)\}", chave[1]), "corpo": {}, "headers": {}, "query": {},
                                "respostas": {}, "repassado": [], "arquivo": rel(arquivo)})
    for (metodo, caminho), fn, linha in achadas:
        leitor = LeitorDoHandler()
        for corpo in fn.body:
            leitor.visit(corpo)
        params = re.findall(r"\{(\w+)\}", caminho)
        doc = ast.get_docstring(fn) or ""
        comentario = ""
        linhas_fonte = arquivo.read_text(encoding="utf-8").splitlines()
        if 0 < linha <= len(linhas_fonte) and "#" in linhas_fonte[linha - 1]:
            comentario = linhas_fonte[linha - 1].split("#", 1)[1].strip()
        ops.append({"metodo": metodo, "caminho": caminho, "funcao": fn.name, "linha": linha, "doc": doc,
                    "comentario": comentario, "params": params, "corpo": leitor.corpo,
                    "headers": leitor.headers, "query": leitor.query, "respostas": leitor.respostas,
                    "repassado": leitor.repassado,
                    "arquivo": rel(arquivo)})
    return ops


def openapi(arquitetura: str, app: str, ops: list[dict], executavel: bool, porta: int | None) -> dict:
    arq = ARQUITETURAS.get(arquitetura, {"nome": titulo(arquitetura)})
    paths = defaultdict(dict)
    nomes_usados = set()
    for op in ops:
        metodo = op["metodo"]
        parametros = [{"name": p, "in": "path", "required": True, "schema": {"type": "string"}} for p in op["params"]]
        parametros += [{"name": h, "in": "header", "required": obrig, "schema": {"type": "string"}}
                       for h, obrig in op["headers"].items() if h.lower() != "content-type"]
        parametros += [{"name": q, "in": "query", "required": obrig, "schema": {"type": "string"}}
                       for q, obrig in op["query"].items()]
        resumo = op["comentario"] or (op["doc"].split("\n")[0] if op["doc"] else titulo(op["funcao"]))
        descricao = (op["doc"] + "\n\n" if op["doc"] else "") + f"Código: `{op['arquivo']}`, linha {op['linha']} (`{op['funcao']}`)."
        if metodo == "query":
            descricao = ("Método **QUERY** (RFC 10008): seguro e idempotente, com a consulta no corpo. "
                         "O Swagger UI ainda não envia QUERY; use curl ou a rota POST equivalente, quando houver.\n\n" + descricao)
        operacao_id = op["funcao"]
        while operacao_id in nomes_usados:
            operacao_id += "_"
        nomes_usados.add(operacao_id)
        operacao = {"summary": resumo, "description": descricao, "operationId": operacao_id,
                    "tags": [op["arquivo"].removeprefix(arquitetura + "/")], "parameters": parametros, "responses": {}}
        if op["corpo"] or metodo in ("post", "put", "patch", "query"):
            schema = {"type": "object", "properties": {c: {} for c in op["corpo"]},
                      "required": sorted(c for c, o in op["corpo"].items() if o)}
            if not schema["required"]:
                del schema["required"]
            if op["repassado"] and not op["corpo"]:
                schema["description"] = ("O corpo vai inteiro para " + ", ".join(f"`{r}`" for r in op["repassado"])
                                         + ": veja os campos no caso de uso.")
            operacao["requestBody"] = {"required": bool(op["corpo"] or op["repassado"]),
                                       "content": {"application/json": {"schema": schema}}}
        for status, schema in sorted(op["respostas"].items()):
            resp = {"description": {200: "OK", 201: "Criado", 202: "Aceito: o trabalho continua depois da resposta",
                                    204: "Sem conteúdo", 400: "Requisição inválida", 404: "Não encontrado",
                                    409: "Conflito", 415: "Formato não aceito", 422: "Recusa de negócio",
                                    503: "Indisponível"}.get(status, "Resposta")}
            if schema:
                tipo = "text/html" if schema.get("x-tipo") == "text/html" else "application/json"
                resp["content"] = {tipo: {"schema": {k: v for k, v in schema.items() if k != "x-tipo"}}}
            operacao["responses"][str(status)] = resp
        if not operacao["responses"]:
            operacao["responses"]["200"] = {"description": "OK"}
        alvo = "x-query" if metodo == "query" else metodo
        paths[op["caminho"]][alvo] = operacao

    if executavel:
        situacao = (f"Este serviço roda no laboratório: suba com `python cinema.py subir {arquitetura}` e use o "
                    f"**Try it out** (http://localhost:{porta}).")
    elif porta:
        situacao = (f"Este serviço sobe no seu próprio contêiner (http://localhost:{porta}) com este contrato; até a "
                    "aplicação rodar de verdade, cada rota responde 501 com o arquivo e a linha de onde ela está.")
    else:
        situacao = "Trecho de padrão do livro, não um serviço implantável: a página mostra o contrato e o arquivo de cada rota."
    doc = {
        "openapi": "3.1.0",
        "info": {"title": f"{titulo(app)} · {arq['nome']}", "version": "1.0.0",
                 "description": f"Rotas HTTP de `{arquitetura}` · {'serviço' if porta else 'exemplo'} `{app}`, geradas do "
                                f"código por `laboratorio/gerar_docs.py`.\n\n{situacao}"},
        "paths": dict(sorted(paths.items())),
        "x-executavel": executavel,
    }
    if porta:
        doc["servers"] = [{"url": f"http://localhost:{porta}",
                           "description": f"contêiner {app}" + ("" if executavel else " (responde 501 até a aplicação rodar)")}]
    return doc


# ---------------------------------------------------------------- gRPC e chamadas de saída

def ligacoes(arquivo: pathlib.Path) -> dict:
    """O que o arquivo oferece e consome além das rotas e canais: serviços gRPC (XServicer, XStub) e
    chamadas HTTP a outros serviços (http.get(f"{GESTAO_DE_FILMES}/sessoes/{id}"))."""
    texto = arquivo.read_text(encoding="utf-8")
    try:
        arvore = ast.parse(texto)
    except SyntaxError:
        return {}
    oferece, consome, http_saidas = set(), set(), []
    for no in ast.walk(arvore):
        if isinstance(no, ast.ClassDef):
            for base in no.bases:
                nome = nome_da_funcao(base) or ""
                if nome.endswith("Servicer") and nome != "Servicer":
                    oferece.add((nome.removesuffix("Servicer"), rel(arquivo), no.lineno))
        if isinstance(no, ast.Call):
            nome = nome_da_funcao(no.func) or ""
            if nome.endswith("Stub") and nome != "Stub":
                consome.add((nome.removesuffix("Stub"), rel(arquivo), no.lineno))
            if (isinstance(no.func, ast.Attribute) and isinstance(no.func.value, ast.Name) and no.func.value.id == "http"
                    and no.func.attr in ("get", "post", "put", "patch", "delete") and no.args):
                try:
                    alvo = ast.unparse(no.args[0])
                except Exception:  # noqa: BLE001
                    alvo = "?"
                alvo = re.sub(r"^f?['\"]|['\"]$", "", alvo)
                http_saidas.append({"metodo": no.func.attr.upper(), "url": alvo, "codigo": f"{rel(arquivo)}:{no.lineno}"})
    return {"grpc_oferece": sorted(oferece), "grpc_consome": sorted(consome), "http_saidas": http_saidas}


# ---------------------------------------------------------------- Mensagens (AsyncAPI)

def schema_do_tipo(t) -> dict:
    origem, args = typing.get_origin(t), typing.get_args(t)
    if isinstance(t, str):
        t = {"str": str, "int": int, "float": float, "bool": bool, "datetime": "datetime"}.get(t.split("|")[0].strip(), t)
        if isinstance(t, str) and t.startswith("list"):
            return {"type": "array"}
    if t is str:
        return {"type": "string"}
    if t is int:
        return {"type": "integer"}
    if t is float:
        return {"type": "number"}
    if t is bool:
        return {"type": "boolean"}
    if t == "datetime" or getattr(t, "__name__", "") == "datetime":
        return {"type": "string", "format": "date-time"}
    if origem in (list, tuple, set, frozenset):
        return {"type": "array", "items": schema_do_tipo(args[0]) if args else {}}
    if origem is dict or t is dict:
        return {"type": "object"}
    return {}


def camel(nome: str) -> str:
    p = nome.split("_")
    return p[0] + "".join(x.capitalize() for x in p[1:])


def eventos_de_dominio() -> dict[str, dict[str, dict]]:
    """contexto (compra-ingressos) -> tipo do evento -> schema do data."""
    from nosso_cinema.comum.modelo import EventoDeDominio
    resultado = {}
    for canal, pacote in CONTEXTOS.items():
        modulo = importlib.import_module(f"nosso_cinema.{pacote}.modelo")
        eventos = {}
        for nome, classe in vars(modulo).items():
            if inspect.isclass(classe) and issubclass(classe, EventoDeDominio) and classe is not EventoDeDominio \
                    and dataclasses.is_dataclass(classe) and dataclasses.fields(classe):
                dicas = typing.get_type_hints(classe) if hasattr(classe, "__annotations__") else {}
                props = {camel(f.name): schema_do_tipo(dicas.get(f.name, f.type)) for f in dataclasses.fields(classe)}
                eventos[nome] = {"kind": getattr(classe, "kind", "event"), "data": {"type": "object", "properties": props},
                                 "descricao": (classe.__doc__ or "").strip().split("\n")[0]}
        resultado[canal] = eventos
    return resultado


def envelope(tipo: str, kind: str, data: dict) -> dict:
    return {"type": "object", "description": "Envelope CloudEvents",
            "properties": {"specversion": {"type": "string", "const": "1.0"}, "id": {"type": "string"},
                           "source": {"type": "string"}, "type": {"type": "string", "const": tipo},
                           "kind": {"type": "string", "const": kind}, "time": {"type": "string", "format": "date-time"},
                           "correlationid": {"type": "string"}, "datacontenttype": {"type": "string"}, "data": data},
            "required": ["specversion", "id", "source", "type", "data"]}


def protocolo(chamada: str, texto: str) -> str:
    if "SuperStream" in chamada or "rabbitmq_stream" in texto:
        return "rabbitmq-stream"
    if chamada in ("declare_queue", "declare_exchange") or "aio_pika" in texto or "pika" in texto:
        return "amqp"
    if "nats" in texto.lower() or "jetstream" in texto.lower():
        return "nats"
    return "kafka"


def canais_do_arquivo(arquivo: pathlib.Path) -> list[dict]:
    texto = arquivo.read_text(encoding="utf-8")
    try:
        arvore = ast.parse(texto)
    except SyntaxError:
        return []
    usos = []
    entrada = "/entrada/" in rel(arquivo) or "consumidor" in arquivo.stem

    # tipos de mensagem montados no arquivo: {"type": "ConfirmarCompra", "kind": "command"}
    tipos = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.Dict):
            d = {literal(k): v for k, v in zip(no.keys, no.values) if k is not None}
            if "type" in d and isinstance(literal(d["type"]), str) and re.fullmatch(r"[A-Z]\w+", literal(d["type"]) or ""):
                tipos.append((literal(d["type"]), literal(d.get("kind")) if "kind" in d else None, no))

    def visitar(no, chamada: str | None):
        if isinstance(no, ast.Call):
            chamada = nome_da_funcao(no.func) or chamada
            if chamada in PUBLICA | CONSOME and no.args:
                primeiro = no.args[0]
                alvos = primeiro.elts if isinstance(primeiro, (ast.List, ast.Tuple)) else [primeiro]
                for alvo in alvos:                              # consumidor("compras_eventos"), send_and_wait("itens_compra")
                    if (isinstance(alvo, ast.Constant) and isinstance(alvo.value, str)
                            and TOPICO_LIVRE.match(alvo.value) and not CANAL.match(alvo.value)):
                        usos.append({"canal": alvo.value, "acao": "send" if chamada in PUBLICA else "receive",
                                     "linha": alvo.lineno, "chamada": chamada, "protocolo": protocolo(chamada, texto)})
            for filho in list(no.args) + [k.value for k in no.keywords]:
                visitar(filho, chamada)
            return
        if isinstance(no, ast.Constant) and isinstance(no.value, str) and CANAL.match(no.value):
            acao = "send" if chamada in PUBLICA else "receive" if chamada in CONSOME else ("receive" if entrada else "send")
            usos.append({"canal": no.value, "acao": acao, "linha": no.lineno, "chamada": chamada or "",
                         "protocolo": protocolo(chamada or "", texto)})
            return
        for filho in ast.iter_child_nodes(no):
            visitar(filho, chamada)

    for no in arvore.body:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in no.decorator_list:                       # @consumir("canal")
                visitar(dec, None)
            for corpo in no.body:
                visitar(corpo, None)
        else:
            visitar(no, None)

    for u in usos:
        u["arquivo"] = rel(arquivo)
        perto = [t for t in tipos if abs(t[2].lineno - u["linha"]) <= 3]
        u["tipos"] = [(t, k) for t, k, _ in perto]
    return usos


def asyncapi_de_canais(arquitetura: str, app: str, usos: list[dict], dominio: dict) -> dict:
    arq = ARQUITETURAS.get(arquitetura, {"nome": titulo(arquitetura)})
    canais, operacoes, mensagens = {}, {}, {}
    servidores = {}
    hosts = {"kafka": "kafka:9092", "amqp": "rabbitmq:5672", "rabbitmq-stream": "rabbitmq:5552", "nats": "nats:4222"}
    por_canal = defaultdict(list)
    for u in usos:
        por_canal[u["canal"]].append(u)
    for endereco, lista in sorted(por_canal.items()):
        chave = re.sub(r"\W", "_", endereco)
        contexto = endereco.split(".")[0]
        nomes = []
        if endereco.endswith(".outbound") and contexto in dominio:
            for tipo, ev in dominio[contexto].items():
                mensagens.setdefault(tipo, {"name": tipo, "title": tipo, "summary": ev["descricao"] or None,
                                            "payload": envelope(tipo, ev["kind"], ev["data"])})
                nomes.append(tipo)
        for u in lista:
            for tipo, kind in u["tipos"]:
                if tipo not in mensagens:
                    mensagens[tipo] = {"name": tipo, "title": tipo,
                                       "payload": envelope(tipo, kind or ("command" if endereco.endswith(".inbound") else "event"),
                                                           {"type": "object"})}
                if tipo not in nomes:
                    nomes.append(tipo)
        if not nomes:
            nomes = ["Envelope"]
            mensagens.setdefault("Envelope", {"name": "Envelope", "title": "Mensagem do canal",
                                              "summary": "O tipo da mensagem vai no campo type do envelope.",
                                              "payload": envelope("<tipo>", "event", {"type": "object"})})
        for u in lista:
            servidores.setdefault(u["protocolo"], {"host": hosts[u["protocolo"]], "protocol": u["protocolo"],
                                                   "description": "no laboratório (rede do compose)"})
        canais[chave] = {"address": endereco,
                         "messages": {n: {"$ref": f"#/components/messages/{n}"} for n in nomes},
                         "description": {"outbound": "Canal de saída: o que o contexto publica.",
                                         "inbound": "Canal de entrada: comandos e respostas para o contexto.",
                                         "dls": "Dead Letter Stream da própria aplicação."}.get((endereco.split(".") + [""])[1],
                                                                                 "Tópico do fluxo de mensagens.")}
        vistos = set()
        for u in lista:
            id_op = f"{u['acao']}_{chave}"
            if (id_op, u["arquivo"]) in vistos:
                continue
            vistos.add((id_op, u["arquivo"]))
            while id_op in operacoes:
                id_op += "_"
            operacoes[id_op] = {"action": u["acao"], "channel": {"$ref": f"#/channels/{chave}"},
                                "summary": f"{'Publica em' if u['acao'] == 'send' else 'Consome de'} {endereco}",
                                "description": f"Código: `{u['arquivo']}`, linha {u['linha']}"
                                               + (f" (`{u['chamada']}`)" if u["chamada"] else "") + ".",
                                "messages": [{"$ref": f"#/channels/{chave}/messages/{n}"} for n in nomes]}
    return {"asyncapi": "3.0.0",
            "info": {"title": f"{titulo(app)} · {arq['nome']}", "version": "1.0.0",
                     "description": f"Canais de `{arquitetura}/{app}`, gerados do código por `laboratorio/gerar_docs.py`. "
                                    "Os eventos dos canais de saída vêm do modelo de domínio do nosso_cinema."},
            "servers": servidores, "channels": canais, "operations": operacoes,
            "components": {"messages": mensagens}}


def celulas(arquitetura: str) -> tuple[dict, dict]:
    """Importa os módulos da arquitetura e junta as células (Cell) e os sinais descritos (Signal com schemas)."""
    from signals import Cell, Signal
    achadas, descritos = {}, {}
    for arquivo in sorted((RAIZ / arquitetura).rglob("*.py")):
        if "testes" in arquivo.parts or arquivo.name.startswith("_"):
            continue
        modulo = ".".join(arquivo.relative_to(RAIZ).with_suffix("").parts)
        try:
            m = importlib.import_module(modulo)
        except Exception:  # noqa: BLE001
            continue
        valores = list(vars(m).values())
        try:                                             # Cell.named(...) dentro de funções
            arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
            for no in ast.walk(arvore):
                if (isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute)
                        and "Cell.named(" in (ast.get_source_segment(arquivo.read_text(encoding="utf-8"), no) or "")):
                    trecho = ast.get_source_segment(arquivo.read_text(encoding="utf-8"), no)
                    if trecho.startswith("Cell.named(") or trecho.startswith("(Cell.named("):
                        try:
                            valor = eval(compile(ast.Expression(no), str(arquivo), "eval"), vars(m))   # noqa: S307
                            if isinstance(valor, Cell):
                                valores.append(valor)
                        except Exception:  # noqa: BLE001
                            pass
        except SyntaxError:
            pass
        for valor in valores:
            if isinstance(valor, Cell):
                atual = achadas.get(valor.name)
                if atual is None or len(valor.emitted | valor.interests) > len(atual[0].emitted | atual[0].interests):
                    achadas[valor.name] = (valor, rel(arquivo))
                for s in valor.messages.values():
                    descritos.setdefault(s.type, s)
            elif isinstance(valor, Signal) and valor.schemas:
                descritos.setdefault(valor.type, valor)
    return achadas, descritos


def asyncapi_de_celula(arquitetura: str, cell, arquivo: str, descritos: dict, dominio: dict) -> dict:
    arq = ARQUITETURAS[arquitetura]
    canais, operacoes, mensagens = {}, {}, {}

    def mensagem(tipo: str) -> str:
        s = descritos.get(tipo)
        data = {"type": "object"}
        kind = "event"
        resumo = None
        do_dominio = {t: ev for evs in dominio.values() for t, ev in evs.items()}
        if tipo in do_dominio:
            data, kind, resumo = do_dominio[tipo]["data"], do_dominio[tipo]["kind"], do_dominio[tipo]["descricao"] or None
        elif re.match(r"[A-Z][a-z]+(ar|er|ir)(?=[A-Z]|$)", tipo):
            kind = "command"                                     # AprovarPagamento, EmitirIngressos...
        if s is not None:
            if s.schemas:
                versao = sorted(s.schemas, key=lambda v: int(v[1:]))[-1]
                data = dict(s.schemas[versao]) | {"description": f"versão {versao} (de {', '.join(sorted(s.schemas))})"}
            resumo = s.descricao
            kind = s.kind or ("command" if s.produz else kind)
        mensagens.setdefault(tipo, {"name": tipo, "title": tipo, "summary": resumo,
                                    "payload": envelope(tipo, kind, data) | {"properties": envelope(tipo, kind, data)["properties"]
                                                                             | {"priority": {"type": "string", "enum": ["high", "normal"]},
                                                                                "key": {"type": "string"},
                                                                                "contextgroup": {"type": "string"}}}})
        return tipo

    for acao, tipos in (("send", sorted(cell.emitted)), ("receive", sorted(cell.interests))):
        for tipo in tipos:
            chave = f"sinal_{tipo}"
            canais.setdefault(chave, {"address": "sdf.signals.{prioridade}.{kind}." + tipo,
                                      "parameters": {"prioridade": {"enum": ["high", "normal"], "default": "normal",
                                                                    "description": "prioridade do sinal"},
                                                     "kind": {"description": "natureza do sinal: event, command, result, error..."}},
                                      "messages": {tipo: {"$ref": f"#/components/messages/{mensagem(tipo)}"}}})
            filtro = dict(cell.filters.get(tipo, {})) if acao == "receive" else {}
            operacoes[f"{acao}_{tipo}"] = {
                "action": acao, "channel": {"$ref": f"#/channels/{chave}"},
                "summary": ("Emite " if acao == "send" else "Recebe ") + tipo,
                "description": (f"Filtro do interesse: `{json.dumps(filtro, ensure_ascii=False)}`. " if filtro else "")
                               + (f"Versão lida: {cell.versions.get(tipo)}. " if acao == "receive" else "")
                               + f"Declarado em `{arquivo}`.",
                "messages": [{"$ref": f"#/channels/{chave}/messages/{tipo}"}]}
    for w in cell.wildcards:
        operacoes[f"receive_curinga_{len(operacoes)}"] = {
            "action": "receive", "channel": {"$ref": "#/channels/curinga"},
            "summary": f"Recebe os sinais do grupo {w.get('contextGroup', '')} ({w.get('kind', 'todos')})",
            "description": f"Interesse \"*\" declarado em `{arquivo}`."}
        canais.setdefault("curinga", {"address": "sdf.signals.{prioridade}.{kind}.*",
                                      "parameters": {"prioridade": {}, "kind": {}}})
    return {"asyncapi": "3.0.0",
            "info": {"title": f"{cell.title or titulo(cell.name.replace('-', '_'))} · {arq['nome']}", "version": "1.0.0",
                     "description": f"Célula `{cell.name}`" + (f" do grupo {cell.context_group}" if cell.context_group else "")
                                    + f": os sinais que emite e os que recebe, como declarados em `{arquivo}` e "
                                    "registrados no Signal Registry. O endereço segue o ingress do Signal Stream "
                                    "(sdf.signals.{prioridade}.{kind}.{tipo}), o mesmo do exemplo "
                                    "signal_driven/nats_jetstream."},
            "servers": {"nats": {"host": "nats:4222", "protocol": "nats", "description": "NATS JetStream (SIGNAL_INBOX=nats)"},
                        "kafka": {"host": "kafka:9092", "protocol": "kafka", "description": "Kafka (SIGNAL_INBOX=kafka)"},
                        "rabbit-stream": {"host": "rabbitmq:5552", "protocol": "rabbitmq-stream",
                                          "description": "RabbitMQ Streams (SIGNAL_INBOX=rabbit-stream)"}},
            "channels": canais, "operations": operacoes, "components": {"messages": mensagens}}


# ---------------------------------------------------------------- gRPC

def ler_proto(arquivo: pathlib.Path) -> dict:
    texto = arquivo.read_text(encoding="utf-8")
    pacote = re.search(r"^\s*package\s+([\w.]+);", texto, re.M)
    servicos, mensagens = [], []
    comentario = []
    servico = mensagem = None
    for linha in texto.splitlines():
        s = linha.strip()
        if s.startswith("//"):
            if not re.match(r"//\s*\[/?(livro|omitir|so|sem)\b", s):     # as marcas do livro não são descrição
                comentario.append(s[2:].strip())
            continue
        if m := re.match(r"service\s+(\w+)\s*\{", s):
            servico = {"nome": m.group(1), "descricao": " ".join(comentario), "rpcs": []}
            servicos.append(servico)
        elif m := re.match(r"rpc\s+(\w+)\s*\(\s*(stream\s+)?([\w.]+)\s*\)\s*returns\s*\(\s*(stream\s+)?([\w.]+)\s*\)", s):
            servico["rpcs"].append({"nome": m.group(1), "entrada": m.group(3), "entrada_stream": bool(m.group(2)),
                                    "saida": m.group(5), "saida_stream": bool(m.group(4)),
                                    "descricao": " ".join(comentario + ([s.split("//", 1)[1].strip()] if "//" in s else []))})
        elif m := re.match(r"message\s+(\w+)\s*\{", s):
            mensagem = {"nome": m.group(1), "descricao": " ".join(comentario), "campos": []}
            mensagens.append(mensagem)
            if s.endswith("}"):
                mensagem = None
        elif mensagem is not None and (m := re.match(r"(repeated\s+|optional\s+)?([\w.]+)\s+(\w+)\s*=\s*(\d+)", s)):
            mensagem["campos"].append({"tipo": ("repeated " if m.group(1) and "repeated" in m.group(1) else "") + m.group(2),
                                       "nome": m.group(3), "numero": int(m.group(4)),
                                       "descricao": s.split("//", 1)[1].strip() if "//" in s else ""})
        elif s == "}":
            if mensagem is not None:
                mensagem = None
            elif servico is not None:
                servico = None
        if not s.startswith("//"):
            comentario = []
    return {"arquivo": rel(arquivo), "pacote": pacote.group(1) if pacote else "", "servicos": servicos,
            "mensagens": mensagens}


def proto_em_markdown(p: dict) -> str:
    linhas = [f"# gRPC · `{p['arquivo']}`", "", f"Pacote: `{p['pacote']}`. Gerado por `laboratorio/gerar_docs.py`.", "",
              "Para chamar um serviço que está no ar, use o grpcurl ou o Postman, com este .proto. "
              "No laboratório, os stubs Python ficam em `.gerado/` (nosso_cinema_pb2, streaming_pb2...).", ""]
    for s in p["servicos"]:
        linhas += [f"## Serviço {s['nome']}", "", s["descricao"], "", "| RPC | Entrada | Saída | Descrição |", "|---|---|---|---|"]
        for r in s["rpcs"]:
            e = ("stream " if r["entrada_stream"] else "") + r["entrada"]
            o = ("stream " if r["saida_stream"] else "") + r["saida"]
            linhas.append(f"| `{r['nome']}` | `{e}` | `{o}` | {r['descricao']} |")
        linhas.append("")
    linhas += ["## Mensagens", ""]
    for m in p["mensagens"]:
        linhas += [f"### {m['nome']}", "", m["descricao"], "", "| Campo | Tipo | Nº | Descrição |", "|---|---|---|---|"]
        linhas += [f"| `{c['nome']}` | `{c['tipo']}` | {c['numero']} | {c['descricao']} |" for c in m["campos"]]
        linhas.append("")
    return "\n".join(linhas)


# ---------------------------------------------------------------- tudo

def main():
    import shutil
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    SAIDA.mkdir(parents=True)
    dominio = eventos_de_dominio()
    indice = {"arquiteturas": [], "grpc": []}
    global PROTO_DO_SERVICO
    PROTO_DO_SERVICO = {}
    for proto in sorted(RAIZ.glob("*/proto/*.proto")):
        for sv in ler_proto(proto)["servicos"]:
            PROTO_DO_SERVICO.setdefault(sv["nome"], f"api/grpc/{proto.stem}.json")

    for nome, arq in ARQUITETURAS.items():
        pasta = RAIZ / nome
        http, mensagens, liga = defaultdict(list), defaultdict(list), defaultdict(lambda: defaultdict(list))
        for arquivo in sorted(pasta.rglob("*.py")):
            if "testes" in arquivo.parts:
                continue
            app = aplicacao_de(arquivo, nome)
            http[app] += operacoes_http(arquivo)
            mensagens[app] += canais_do_arquivo(arquivo)
            for k, v in ligacoes(arquivo).items():
                liga[app][k] += v
        if nome == "monolithic":     # a composição do laboratório registra também /_dados
            http["monolito"] += operacoes_http(RAIZ / "laboratorio" / "apps" / "monolithic.py")

        apps = {s: {"nome": titulo(s), "tipo": "servico", "porta": d["porta"], "pasta": d["pasta"],
                    "executavel": bool(d.get("executavel"))} for s, d in arq.get("servicos", {}).items()}
        for app, ops in http.items():
            if ops:
                servico = arq.get("servicos", {}).get(app, {})
                doc = openapi(nome, app, ops, executavel=bool(servico.get("executavel")), porta=servico.get("porta"))
                caminho = SAIDA / nome / f"{app}.openapi.json"
                caminho.parent.mkdir(parents=True, exist_ok=True)
                caminho.write_text(json.dumps(sem_vazios(doc), ensure_ascii=False, indent=2), encoding="utf-8")
                apps.setdefault(app, {"nome": titulo(app), "tipo": "exemplo"})["openapi"] = rel(caminho).removeprefix("docs/")
                apps[app]["rotas"] = len(ops)
        if nome in ("signal_driven", "cellular"):
            achadas, descritos = celulas(nome)
            for cell_nome, (cell, arquivo) in sorted(achadas.items()):
                app = aplicacao_de(RAIZ / arquivo, nome)
                doc = asyncapi_de_celula(nome, cell, arquivo, descritos, dominio)
                caminho = SAIDA / nome / f"{app}.{cell_nome}.asyncapi.json"
                caminho.parent.mkdir(parents=True, exist_ok=True)
                caminho.write_text(json.dumps(sem_vazios(doc), ensure_ascii=False, indent=2), encoding="utf-8")
                entrada = apps.setdefault(app, {"nome": titulo(app), "tipo": "exemplo"})
                entrada.setdefault("asyncapi", []).append({"titulo": cell.title or cell_nome,
                                                           "arquivo": rel(caminho).removeprefix("docs/"),
                                                           "sinais": len(cell.emitted | cell.interests)})
        for app, usos in mensagens.items():
            if usos and not (nome in ("signal_driven", "cellular") and app in apps and "asyncapi" in apps[app]):
                doc = asyncapi_de_canais(nome, app, usos, dominio)
                caminho = SAIDA / nome / f"{app}.asyncapi.json"
                caminho.parent.mkdir(parents=True, exist_ok=True)
                caminho.write_text(json.dumps(sem_vazios(doc), ensure_ascii=False, indent=2), encoding="utf-8")
                apps.setdefault(app, {"nome": titulo(app), "tipo": "exemplo"}).setdefault("asyncapi", []).append(
                    {"titulo": titulo(app), "arquivo": rel(caminho).removeprefix("docs/"),
                     "canais": len(doc["channels"])})
        for app, l in liga.items():
            entrada = apps.get(app)
            if entrada is None:
                if not any(l.values()):
                    continue
                entrada = apps.setdefault(app, {"nome": titulo(app), "tipo": "exemplo"})
            if l["grpc_oferece"] or l["grpc_consome"]:
                entrada["grpc"] = {"oferece": [{"servico": s_, "proto": PROTO_DO_SERVICO.get(s_), "codigo": f"{a_}:{n_}"}
                                               for s_, a_, n_ in sorted(set(l["grpc_oferece"]))],
                                   "consome": [{"servico": s_, "proto": PROTO_DO_SERVICO.get(s_), "codigo": f"{a_}:{n_}"}
                                               for s_, a_, n_ in sorted(set(l["grpc_consome"]))]}
            if l["http_saidas"]:
                entrada["http_saidas"] = l["http_saidas"]
        indice["arquiteturas"].append({"id": nome, "nome": arq["nome"], "descricao": arq["descricao"],
                                       "infra": arq["infra"],
                                       "aplicacoes": dict(sorted(apps.items(), key=lambda kv: (kv[1]["tipo"] != "servico",
                                                                                          kv[1].get("porta") or 0, kv[0])))})

    for proto in sorted(RAIZ.glob("*/proto/*.proto")):
        p = ler_proto(proto)
        base = SAIDA / "grpc" / proto.stem
        base.parent.mkdir(parents=True, exist_ok=True)
        base.with_suffix(".json").write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
        base.with_suffix(".md").write_text(proto_em_markdown(p), encoding="utf-8")
        indice["grpc"].append({"arquivo": p["arquivo"], "json": rel(base.with_suffix(".json")).removeprefix("docs/"),
                               "markdown": rel(base.with_suffix(".md")).removeprefix("docs/"),
                               "servicos": [s["nome"] for s in p["servicos"]]})

    (SAIDA / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")
    (SAIDA / "README.md").write_text(readme(indice), encoding="utf-8")
    total_http = sum(a.get("rotas", 0) for arq in indice["arquiteturas"] for a in arq["aplicacoes"].values())
    total_async = sum(len(a.get("asyncapi", [])) for arq in indice["arquiteturas"] for a in arq["aplicacoes"].values())
    print(f"docs/api: {total_http} rotas HTTP, {total_async} documentos AsyncAPI, {len(indice['grpc'])} protos gRPC")


def readme(indice: dict) -> str:
    linhas = ["# Documentação das APIs", "",
              "Gerada do código por `python cinema.py docs` (`laboratorio/gerar_docs.py`). Para navegar com o "
              "Swagger UI e o AsyncAPI, suba o portal: `python cinema.py portal` e abra http://localhost:8080.", ""]
    for arq in indice["arquiteturas"]:
        if not arq["aplicacoes"]:
            continue
        linhas += [f"## {arq['nome']}", "", "| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |", "|---|---|---|"]
        for app_id, app in arq["aplicacoes"].items():
            http = f"[{app['rotas']} rotas]({pathlib.Path(app['openapi']).relative_to('api').as_posix()})" if "openapi" in app else ""
            asy = ", ".join(f"[{a['titulo']}]({pathlib.Path(a['arquivo']).relative_to('api').as_posix()})"
                            for a in app.get("asyncapi", []))
            onde = (f" · :{app['porta']}" + (" (roda)" if app.get("executavel") else "")) if app.get("tipo") == "servico" else " · exemplo"
            linhas.append(f"| {app['nome']}{onde} | {http} | {asy} |")
        linhas.append("")
    linhas += ["## gRPC", ""] + [f"- [{g['arquivo']}]({pathlib.Path(g['markdown']).relative_to('api').as_posix()}): "
                                 + ", ".join(g["servicos"]) for g in indice["grpc"]]
    return "\n".join(linhas) + "\n"


if __name__ == "__main__":
    main()
