from __future__ import annotations

from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid4, uuid5

from common.events import envelope
from common.web import http, json_dumps

try:
    from aio_pika import DeliveryMode, Message
except ImportError:
    DeliveryMode = Message = None


def command(type: str, payload: dict, correlation: str | None, source: str, reply_to: str | None = None) -> dict:
    c = {"specversion": "1.0", "kind": "command", "type": type, "id": str(uuid4()), "source": source,
         "key": str(uuid5(NAMESPACE_URL, f"{correlation}:{type}")),
         "time": datetime.now(timezone.utc).isoformat(), "correlationid": correlation,
         "datacontenttype": "application/json", "data": payload}
    if reply_to:
        c["replyto"] = reply_to
    return c


class Boxes:
    def __init__(self, channel):
        self.channel = channel

    # [book:139b]
    async def send(self, box: str, message: dict, priority: int = 0, delay: float = 0) -> None:
        await self.channel.default_exchange.publish(
            Message(json_dumps(message).encode(), priority=priority, delivery_mode=DeliveryMode.PERSISTENT,
                    headers={"x-delay": int(delay * 1000)} if delay else None),
            routing_key=box)
    # [/book:139b]


class CommandsInBoxes:
    def __init__(self, boxes: Boxes, source: str, responses: str):
        self.boxes, self.source, self.responses = boxes, source, responses

    async def send(self, destination: str, type: str, payload: dict, correlation: str | None = None) -> None:
        await self.boxes.send(f"{destination}.inbound", command(type, payload, correlation, self.source, self.responses))


class AgendaInBox:
    def __init__(self, boxes: Boxes, box: str, source: str):
        self.boxes, self.box, self.source = boxes, box, source

    async def schedule(self, correlation: str, purchase_id: str, em) -> None:
        notice = {**command("DeadlineExpired", {"purchaseId": purchase_id}, correlation, self.source), "kind": "event"}
        await self.boxes.send(self.box, notice, delay=em.total_seconds())


# [book:cd_reply_inbox]
class Senders:
    def __init__(self):
        self._requests: dict[str, tuple[str, str]] = {}

    def store(self, command: dict) -> None:
        if command.get("replyto"):
            self._requests[command["correlationid"]] = (command["replyto"], command["id"])

    def request(self, correlation: str) -> tuple[str, str] | None:
        return self._requests.get(correlation)


class ResponsesToSender:
    def __init__(self, boxes: Boxes, senders: Senders, source: str):
        self.boxes, self.senders, self.source = boxes, senders, source

    async def publish(self, event, correlation: str | None = None) -> None:
        request = self.senders.request(correlation)
        if request is None:
            return
        box, command_id = request
        r = {**envelope(event, self.source, correlation), "inreplyto": command_id}
        if box.startswith("http"):
            await http.post(box, json=r, headers={"X-Correlation-Id": correlation})
        else:
            await self.boxes.send(box, r, priority=1)
# [/book:cd_reply_inbox]


def failure_message(cmd: dict, failure: Exception, source: str) -> dict:
    return {"specversion": "1.0", "kind": "failure", "type": f"{cmd['type']}Failed", "id": str(uuid4()),
            "source": source, "time": datetime.now(timezone.utc).isoformat(), "correlationid": cmd["correlationid"],
            "datacontenttype": "application/json", "data": {"failureDetails": {"code": getattr(failure, "code", type(failure).__name__), "message": str(failure),
                                        "retryable": getattr(failure, "temporary", False)},
                     "originalCommand": cmd}}
