"""Transação distribuída centralizacional com transações abertas (Best Effort 1PC): confirmadas em sequência no fim."""
from __future__ import annotations

from comum.pendente import pendente
from comum.web import Requisicao, app, http, resposta

TM = "http://transaction-manager"
abertas = pendente("abertas", "as conexões com transação aberta, por transação global, na memória do serviço")
pool = pendente("pool", "pool de conexões psycopg com o banco do próprio serviço")


# [livro:ms_sequencial_servico]
# em cada serviço: o trabalho fica numa transação aberta, sem preparação, até a decisão chegar
@app.post("/compras")
async def criar_compra(req: Requisicao):
    gtrid, c = req.headers["Transacao"], req.json()
    conexao = pool.getconn()                                   # a conexão fica reservada para o fluxo
    conexao.execute("INSERT INTO compras (id, sessao_id, cliente_id) VALUES (%s, %s, %s)",
                    (c["id"], c["sessaoId"], c["clienteId"]))
    for assento in c["assentos"]:
        conexao.execute("INSERT INTO assentos (sessao_id, assento, compra_id) VALUES (%s, %s, %s)",
                        (c["sessaoId"], assento, c["id"]))
    abertas[gtrid] = conexao                                   # sem COMMIT: nada foi gravado ainda
    await http.post(f"{TM}/transacoes/{gtrid}/partes", json={"servico": "http://compra-ingressos"})
    return resposta(201)


@app.post("/transacoes/{gtrid}/{decisao}")
async def encerrar_parte(req: Requisicao):
    conexao = abertas.pop(req.params["gtrid"])
    conexao.commit() if req.params["decisao"] == "confirmar" else conexao.rollback()
    pool.putconn(conexao)
    return resposta(204)
# [/livro:ms_sequencial_servico]
