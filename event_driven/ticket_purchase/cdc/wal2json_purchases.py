from __future__ import annotations

import json
from datetime import datetime, timezone

try:
    import psycopg2
    import psycopg2.extras
    from confluent_kafka import Producer
except ImportError:
    from agentic import _missing as psycopg2
    Producer = psycopg2.Producer

SOURCE, TOPIC = "ticket-purchase-msrv", "ticket-purchase.outbound"
TYPES = {("CREATED", None): "PurchaseCreated", ("CONFIRMED", "CREATED"): "PurchaseConfirmed", ("CANCELED", "CONFIRMED"): "PurchaseCanceled"}


# [book:cdc_wal2json]
def for_event(change: dict, lsn: int) -> dict | None:
    line = {c["name"]: c["value"] for c in change["columns"]}
    before = {c["name"]: c["value"] for c in change.get("identity", [])}
    payload, previous = json.loads(line["payload"]), json.loads(before["payload"]) if before else {}
    type = TYPES.get((payload["status"], previous.get("status")))
    if type is None:
        return None
    return {"specversion": "1.0", "kind": "event", "type": type,
            "id": f"purchase-{line['id']}-{lsn}",
            "source": SOURCE, "time": datetime.now(timezone.utc).isoformat(),
            "correlationid": payload["correlationId"], "datacontenttype": "application/json",
            "data": {"purchaseId": line["id"], "version": int(line["version"]), **payload}}


def read(dsn: str, kafka: dict) -> None:
    connection = psycopg2.connect(dsn, connection_factory=psycopg2.extras.LogicalReplicationConnection)
    cursor, producer = connection.cursor(), Producer(kafka)
    cursor.start_replication(slot_name="ticket_purchase_outbound", decode=True,
                             options={"format-version": "2", "add-tables": "public.purchase"})

    def on_change(msg):
        change = json.loads(msg.payload)
        if change["action"] in ("I", "U") and (event := for_event(change, msg.data_start)):
            producer.produce(TOPIC, key=event["data"]["purchaseId"], value=json.dumps(event))
            producer.flush()
        msg.cursor.send_feedback(flush_lsn=msg.data_start)
    cursor.consume_stream(on_change)
# [/book:cdc_wal2json]
