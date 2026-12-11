"""Transação distribuída centralizacional com partes preparadas (2PC): o coordenador, o Transaction Manager e um serviço.

O Transaction Manager não acessa os bancos: ele centraliza as transações do fluxo. Cada serviço trabalha no seu
próprio banco, deixa a sua parte preparada e a registra no Transaction Manager. O coordenador inicia o fluxo e,
no fim, pede ao Transaction Manager que confirme ou desfaça todas as partes.
"""
from __future__ import annotations

from uuid import uuid4

from comum.pendente import pendente
from comum.web import Requisicao, app, http, json, resposta

TM = "http://transaction-manager"
COMPRAS = "http://compra-ingressos"
CARRINHO = "http://carrinho-compras"
transacoes = pendente("transacoes", "tabela do Transaction Manager: a transação global e as partes registradas")
banco = pendente("banco", "conexão psycopg com o banco do próprio serviço")


# [livro:ms_transacional_coordenador]
# o coordenador: inicia o fluxo, chama os serviços com a transação e, no fim, a encerra
async def comprar(compra: dict, pagamento: dict) -> None:
    gtrid = (await http.post(f"{TM}/transacoes")).json()["id"]           # inicia a transação global
    cabecalho = {"Transacao": gtrid}
    try:
        (await http.post(f"{COMPRAS}/compras", json=compra, headers=cabecalho)).raise_for_status()
        (await http.post(f"{CARRINHO}/pagamentos", json=pagamento, headers=cabecalho)).raise_for_status()
    except Exception:
        await http.post(f"{TM}/transacoes/{gtrid}/desfazer")             # qualquer falha desfaz todas as partes
        raise
    await http.post(f"{TM}/transacoes/{gtrid}/confirmar")                # o fim do fluxo confirma todas
# [/livro:ms_transacional_coordenador]


# [livro:ms_transacional_servico]
# em cada serviço: o trabalho no próprio banco, deixado preparado e registrado no Transaction Manager
@app.post("/compras")
async def criar_compra(req: Requisicao):
    gtrid, c = req.headers["Transacao"], req.json()
    xid = banco.xid(1, gtrid, "compra-ingressos")
    banco.tpc_begin(xid)
    banco.execute("INSERT INTO compras (id, sessao_id, cliente_id) VALUES (%s, %s, %s)",
                  (c["id"], c["sessaoId"], c["clienteId"]))
    for assento in c["assentos"]:                                          # o assento fica bloqueado até o fim
        banco.execute("INSERT INTO assentos (sessao_id, assento, compra_id) VALUES (%s, %s, %s)",
                      (c["sessaoId"], assento, c["id"]))
    banco.tpc_prepare()                                                    # a parte fica preparada, não confirmada
    await http.post(f"{TM}/transacoes/{gtrid}/partes", json={"servico": COMPRAS})   # registra a parte
    return resposta(201)


@app.post("/transacoes/{gtrid}/{decisao}")                                 # chamado só pelo Transaction Manager
async def encerrar_parte(req: Requisicao):
    xid = banco.xid(1, req.params["gtrid"], "compra-ingressos")
    banco.tpc_commit(xid) if req.params["decisao"] == "confirmar" else banco.tpc_rollback(xid)
    return resposta(204)
# [/livro:ms_transacional_servico]


# [livro:ms_transacional_tm]
# o Transaction Manager: guarda as transações abertas e as partes, sem acessar nenhum banco
@app.post("/transacoes")
async def iniciar(req: Requisicao):
    gtrid = str(uuid4())
    await transacoes.gravar({"id": gtrid, "situacao": "aberta", "partes": []})
    return json({"id": gtrid}, 201)


@app.post("/transacoes/{gtrid}/partes")
async def registrar_parte(req: Requisicao):
    await transacoes.adicionar_parte(req.params["gtrid"], req.json()["servico"])
    return resposta(204)


@app.post("/transacoes/{gtrid}/confirmar")
async def confirmar(req: Requisicao):
    t = await transacoes.obter(req.params["gtrid"])
    await transacoes.mudar(t["id"], "confirmando")                         # a decisão é gravada antes de executar
    for servico in t["partes"]:
        await http.post(f"{servico}/transacoes/{t['id']}/confirmar")      # reenviado até cada parte confirmar
    await transacoes.mudar(t["id"], "confirmada")
    return resposta(204)


@app.post("/transacoes/{gtrid}/desfazer")
async def desfazer(req: Requisicao):
    t = await transacoes.obter(req.params["gtrid"])
    await transacoes.mudar(t["id"], "desfazendo")
    for servico in t["partes"]:
        await http.post(f"{servico}/transacoes/{t['id']}/desfazer")
    await transacoes.mudar(t["id"], "desfeita")
    return resposta(204)
# [/livro:ms_transacional_tm]
