from uuid import uuid4

from signals import Signal


class DeliveryDelivery:
    def __init__(self, signals):
        self.signals = signals

    # [book:303]
    async def notify(self, purchase_id, status, correlation):
        await self.signals.emit(Signal.event("PurchaseUpdated", correlationid=correlation,
                                             data={"purchaseId": purchase_id, "status": status}))
    # [/book:303]


# [book:304]
class DomainDelivery:
    def __init__(self, signals):
        self.signals = signals

    async def reserve_seats(self, purchase_id, seats):
        await self.signals.emit(Signal.command("ReserveSeats", correlationid=str(uuid4()),
                                               data={"purchaseId": purchase_id, "seats": seats}))


def checkout_reacts(signals, project):
    signals.on("SeatsReserved", lambda e: project.execute(e.get("purchaseId"), "SEATS_RESERVED", e.correlationid))
# [/book:304]


# [book:305]
class IntelligenceDelivery:
    def __init__(self, signals):
        self.signals = signals

    async def ask(self, conversation_id, customer_id, text):
        await self.signals.emit(Signal.question("CustomerServiceQuestion", correlationid=conversation_id,
                                                data={"customerId": customer_id, "text": text}))


def checkout_receives_response(signals, warn):
    signals.on("CustomerServiceAnswer", lambda r: warn.execute(r.correlationid, {"text": r.get("text")}))
# [/book:305]


def purchase_reacts_to_alert(signals, suspend_cpf):
    # [book:306]
    signals.on("FraudDetected", lambda a: suspend_cpf.execute(a.get("cpf")))
    # [/book:306]


class DomainIntelligence:
    def __init__(self, signals):
        self.signals = signals

    # [book:307]
    async def reserve_seats(self, purchase_id, seats, correlation=None):
        await self.signals.emit(Signal.command("ReserveSeats", correlationid=correlation,
                                               data={"purchaseId": purchase_id, "seats": seats}))
    # [/book:307]


# [book:308]
class IntelligenceIntelligence:
    def __init__(self, signals):
        self.signals = signals

    async def ask(self, conversation, text):
        await self.signals.emit(Signal.question("KnowledgeQuestion", correlationid=conversation, data={"question": text}))


def agent_receives_knowledge(signals, context):
    signals.on("KnowledgeResponse", lambda r: context.add(r.correlationid, r.get("passages")))
# [/book:308]
