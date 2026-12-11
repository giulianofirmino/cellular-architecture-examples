"""Entrada da Emissão de Ingressos em Message-Driven: o Command Handler do `.inbound`.

O caso de uso publica o resultado, evento ou recusa (kind: error), no `.outbound`; a falha
técnica vai, como `kind: failure` e com a mensagem original, para o `.inbound.dls`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from comum.canais import consumir, publicar
from nosso_cinema.emissao_ingressos.aplicacao import EmitirIngressos

SOURCE = "emissao-ingressos-msrv"


def failure(falha: Exception, msg: dict) -> dict:
    return {"specversion": "1.0", "kind": "failure", "type": f"{msg['type']}NaoProcessado", "id": str(uuid4()),
            "source": SOURCE, "time": datetime.now(timezone.utc).isoformat(), "correlationid": msg["correlationid"],
            "datacontenttype": "application/json", "data": {"failureDetails": {"code": type(falha).__name__, "message": str(falha),
                                        "retryable": getattr(falha, "temporaria", False)},
                     "originalMessage": msg}}


def handler(emitir: EmitirIngressos):
    # [livro:179]
    # Emissão de Ingressos: cada tipo de erro segue para o seu canal
    @consumir("emissao-ingressos.inbound")
    async def ao_receber(msg):
        try:
            d = msg["data"]
            await emitir.executar(d["compraId"], d["sessaoId"], d["assentos"], msg["correlationid"])
            # o caso de uso publica no .outbound o evento ou o error (recusa de negócio)
        except Exception as falha:                                   # erro técnico
            await publicar("emissao-ingressos.inbound.dls", failure(falha, msg))   # guarda a mensagem original
    # [/livro:179]
    return ao_receber
