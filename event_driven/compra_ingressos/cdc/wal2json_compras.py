"""CDC do agregado desnormalizado no PostgreSQL: o wal2json entrega cada mudança da linha da compra,
e o leitor a publica como um evento de negócio, no formato do livro."""
from __future__ import annotations

import json
from datetime import datetime, timezone

try:
    import psycopg2
    import psycopg2.extras
    from confluent_kafka import Producer
except ImportError:                                          # pip install psycopg2-binary confluent-kafka
    from agentic import _ausente as psycopg2
    Producer = psycopg2.Producer

SOURCE, TOPICO = "compra-ingressos-msrv", "compra-ingressos.outbound"
TIPOS = {("CRIADA", None): "CompraCriada", ("CONFIRMADA", "CRIADA"): "CompraConfirmada", ("CANCELADA", "CONFIRMADA"): "CompraCancelada"}


# [livro:cdc_wal2json]
def para_evento(mudanca: dict, lsn: int) -> dict | None:
    """Uma mudança do wal2json (format-version 2) vira um evento no envelope do livro."""
    linha = {c["name"]: c["value"] for c in mudanca["columns"]}
    antes = {c["name"]: c["value"] for c in mudanca.get("identity", [])}   # com REPLICA IDENTITY FULL
    dados, anterior = json.loads(linha["dados"]), json.loads(antes["dados"]) if antes else {}
    tipo = TIPOS.get((dados["status"], anterior.get("status")))
    if tipo is None:
        return None                                          # mudança sem fato de negócio: não vira evento
    return {"specversion": "1.0", "kind": "event", "type": tipo,
            "id": f"compra-{linha['id']}-{lsn}",             # determinístico: uma releitura não gera outro id
            "source": SOURCE, "time": datetime.now(timezone.utc).isoformat(),
            "correlationid": dados["correlationId"], "datacontenttype": "application/json",
            "data": {"compraId": linha["id"], "versao": int(linha["versao"]), **dados}}   # Full State


def ler(dsn: str, kafka: dict) -> None:
    conexao = psycopg2.connect(dsn, connection_factory=psycopg2.extras.LogicalReplicationConnection)
    cursor, producer = conexao.cursor(), Producer(kafka)
    cursor.start_replication(slot_name="compra_ingressos_outbound", decode=True,
                             options={"format-version": "2", "add-tables": "public.compra"})

    def ao_mudar(msg):
        mudanca = json.loads(msg.payload)
        if mudanca["action"] in ("I", "U") and (evento := para_evento(mudanca, msg.data_start)):
            producer.produce(TOPICO, key=evento["data"]["compraId"], value=json.dumps(evento))
            producer.flush()                                 # publicado antes de confirmar
        msg.cursor.send_feedback(flush_lsn=msg.data_start)   # o slot avança: a mudança não volta
    cursor.consume_stream(ao_mudar)
# [/livro:cdc_wal2json]
