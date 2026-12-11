"""Transação distribuída centralizacional com restauração (AT): confirmada na hora, com o estado anterior guardado."""
from __future__ import annotations

import json as _json

from comum.pendente import pendente
from comum.web import Requisicao, app, http, resposta

TM = "http://transaction-manager"
banco = pendente("banco", "conexão psycopg com o banco do próprio serviço")


# [livro:ms_restauracional_servico]
# em cada serviço: confirma na hora, guardando no mesmo banco o estado anterior e a imagem nova
@app.post("/compras")
async def criar_compra(req: Requisicao):
    gtrid, c = req.headers["Transacao"], req.json()
    chaves = [f"assentos:{c['sessaoId']}:{a}" for a in c["assentos"]]
    trava = await http.post(f"{TM}/transacoes/{gtrid}/travas", json={"chaves": chaves})   # a trava global
    trava.raise_for_status()                                   # outro fluxo já está com um desses assentos
    with banco.transaction():                                  # uma transação local, confirmada agora
        banco.execute("INSERT INTO compras (id, sessao_id, cliente_id) VALUES (%s, %s, %s)",
                      (c["id"], c["sessaoId"], c["clienteId"]))
        for assento in c["assentos"]:
            banco.execute("INSERT INTO assentos (sessao_id, assento, compra_id) VALUES (%s, %s, %s)",
                          (c["sessaoId"], assento, c["id"]))
        banco.execute("INSERT INTO undo_log (gtrid, desfazer) VALUES (%s, %s)",   # como voltar ao estado anterior
                      (gtrid, _json.dumps([["DELETE FROM assentos WHERE compra_id = %s", [c["id"]]],
                                           ["DELETE FROM compras WHERE id = %s", [c["id"]]]])))
    await http.post(f"{TM}/transacoes/{gtrid}/partes", json={"servico": "http://compra-ingressos"})
    return resposta(201)


@app.post("/transacoes/{gtrid}/{decisao}")
async def encerrar_parte(req: Requisicao):
    gtrid = req.params["gtrid"]
    with banco.transaction():
        if req.params["decisao"] == "desfazer":               # restaura o estado anterior, sem código de domínio
            for (desfazer,) in banco.execute("SELECT desfazer FROM undo_log WHERE gtrid = %s", (gtrid,)):
                for sql, args in _json.loads(desfazer):
                    banco.execute(sql, args)
        banco.execute("DELETE FROM undo_log WHERE gtrid = %s", (gtrid,))   # confirmar só descarta o registro
    return resposta(204)
# [/livro:ms_restauracional_servico]
