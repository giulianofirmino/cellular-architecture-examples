import asyncio
import pathlib
import sys
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "signal_driven")]

from our_cinema.shopping_cart.application import GatewayUnavailable  # noqa: E402
from signal_driven.agents.tools import Tools  # noqa: E402
from signal_driven.customer_service_agt.adapters import signals as service  # noqa: E402
from signal_driven.shopping_cart.adapters import signals as cart  # noqa: E402
from signal_driven.ticket_purchase.adapters import signals as purchase  # noqa: E402
from signal_driven.my_tickets_vas.adapters import signals as my_tickets  # noqa: E402
from signal_driven.my_tickets_vas.model.view import complete, summary  # noqa: E402
from signal_driven.showtime_occupancy_vas import application as occupancy_app  # noqa: E402
from signal_driven.showtime_occupancy_vas.adapters import signals as showtime_occupancy  # noqa: E402
from signal_driven.showtime_occupancy_vas.model.occupancy import PLACES, Occupancy  # noqa: E402
from signal_driven.movie_management.adapters import signals as movie_management  # noqa: E402
from datetime import datetime  # noqa: E402
from signal_driven.my_tickets_mfe.adapters import signals as my_tickets_mfe  # noqa: E402
from signals import Cell, Signal  # noqa: E402
from signals.customer import SignalStreamConfig, StreamSignalClient  # noqa: E402
from signals.signal import de_json, para_json  # noqa: E402


class StreamInMemory:
    def __init__(self):
        self.cells, self.issued = [], []

    def connect(self, cell: Cell) -> StreamSignalClient:
        c = StreamSignalClient(cell, SignalStreamConfig("memory", "memory", "1.0.0"), 1,
                               SimpleNamespace(publish=self.issued.append), SimpleNamespace(receive=None))
        self.cells.append(c)
        for other in self.cells:
            other.actions = self.actions(other.context)
        return c

    def actions(self, cell: Cell) -> list[dict]:
        groups = {w.get("contextGroup") for w in cell.wildcards if w.get("kind") == "command"}
        executed = {t for c in self.cells for t in c.context.interests}
        return [{"name": m.type, "description": m.description, "contextGroup": m.contextgroup, "version": m.current,
                 "input_schema": m.schemas[m.current], "produces": list(m.produces)}
                for c in self.cells for m in c.context.messages.values()
                if m.produces and m.type in executed and m.contextgroup in groups]

    def interests(self, c: StreamSignalClient, s: Signal) -> bool:
        if s.type in c.context.interests:
            return all(s.data.get(k) == v for k, v in c.context.filters.get(s.type, {}).items())
        if s.type in {p for a in c.actions for p in a["produces"]}:
            return True
        return any((not w.get("kind") or w["kind"] == s.kind) and
                   (not w.get("contextGroup") or w["contextGroup"] == s.contextgroup) for w in c.context.wildcards)

    async def deliver(self):
        while self.issued:
            s = de_json(para_json(self.issued.pop(0)))
            for c in self.cells:
                if c.context.name != s.source and self.interests(c, s):
                    await c.dispatch(s)


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("  ok ·", message)


class MemoryView:
    def __init__(self):
        self.purchases = {}

    async def compose(self, purchase_id, part, fields, version):
        doc = self.purchases.setdefault(purchase_id, {"_id": purchase_id, "version": {}})
        if part not in doc["version"] or doc["version"][part] < version:
            doc[part], doc["version"][part] = fields, version

    async def enrich(self, showtime_id, fields):
        for d in self.purchases.values():
            if d.get("purchase", {}).get("showtime") == showtime_id:
                d["showtime"] = fields

    async def mark_suspicion(self, cpf):
        for doc in self.purchases.values():
            if doc.get("purchase", {}).get("cpf") == cpf:
                doc["suspicion"] = True

    async def complete(self):
        for doc in list(self.purchases.values()):
            if complete(doc):
                yield doc

    async def mark_issued(self, purchase_id):
        self.purchases[purchase_id]["issuedAt"] = True

    async def summary(self, purchase_id):
        doc = self.purchases.get(purchase_id)
        return summary(doc) if doc else None


class MemorySignals:
    def __init__(self):
        self.signals, self.occupancies, self.clock = {}, {}, 0

    async def store(self, s, showtime_id):
        if s.id in self.signals:
            return
        self.signals[s.id] = {"showtime": showtime_id, "purchase": s.get("purchaseId"), "type": s.type,
                             "places": PLACES[s.type](s.data)}
        showtime = [x for x in self.signals.values() if x["showtime"] == showtime_id]
        self.clock += 1
        r = self.occupancies.setdefault(showtime_id, {"_id": showtime_id})
        r.update(places=sum(x["places"] for x in showtime),
                 purchases=sum(1 for x in showtime if x["type"] == "TicketsIssued"), aggregatedAt=self.clock)

    async def purchase_showtime(self, purchase_id):
        return next((x["showtime"] for x in self.signals.values() if x["type"] == "TicketsIssued"
                     and x["purchase"] == purchase_id), None)

    async def occupancy(self, showtime_id):
        r = self.occupancies.get(showtime_id)
        return Occupancy(r["places"], r["purchases"]) if r else None

    async def new_aggregations(self):
        for r in list(self.occupancies.values()):
            if r.get("issuedAt") is None or r["aggregatedAt"] > r["issuedAt"]:
                yield dict(r)

    async def mark_issued(self, showtime_id, aggregated_at):
        self.occupancies[showtime_id]["issuedAt"] = aggregated_at


class Record:
    def __init__(self, return_=None, error=None):
        self.calls, self.return_, self.error = [], return_, error

    async def execute(self, *args, **kwargs):
        self.calls.append(args)
        if self.error:
            raise self.error
        return self.return_


async def main():
    stream = StreamInMemory()

    print("Event and command")
    issuance = stream.connect(Cell.named("ticket-issuance").in_group("Sales").emits("TicketsIssued"))
    sending = stream.connect(Cell.named("ticket-delivery")
                            .interested_in("TicketsIssued", where={"channel": "app"}, version="V1"))
    received = []
    sending.on("TicketsIssued", received.append)
    await issuance.emit(Signal.event("TicketsIssued", correlationid="c1", data={"purchaseId": "1", "channel": "app"}))
    await issuance.emit(Signal.event("TicketsIssued", correlationid="c2", data={"purchaseId": "2", "channel": "box_office"}))
    await stream.deliver()
    check([r.get("purchaseId") for r in received] == ["1"], "the interest with where receives only what matches the filter")
    s = received[0]
    check(s.source == "ticket-issuance" and s.id and s.time and s.contextgroup == "Sales",
             "the library fills in id, source, time and the context group")

    refund, approve = Record(), Record(error=GatewayUnavailable("timed out"))
    cart_signals = stream.connect(cart.CELL)
    cart.receive(SimpleNamespace(on=cart_signals.on, emit=cart_signals.emit, start=lambda: None),
                     approve, refund, Record())
    orchestration = stream.connect(Cell.named("test-orchestration").in_group("Sales")
                                   .emits("RefundPayment", "ApprovePayment").interested_in("PaymentUnavailable"))
    failures = []
    orchestration.on("PaymentUnavailable", failures.append)
    await orchestration.emit(Signal.command("RefundPayment", correlationid="c3", data={"purchaseId": "3"}))
    await stream.deliver()
    check(refund.calls == [("3", "c3")], "the command reaches whoever declared interest in it and is executed")

    print("Failure")
    await orchestration.emit(Signal.command("ApprovePayment", correlationid="c4", data={"purchaseId": "4", "amount": 3000}))
    await stream.deliver()
    check(failures and failures[0].kind == "failure" and failures[0].correlationid == "c4",
             "the unavailable gateway becomes PaymentUnavailable, with kind failure")

    print("Result, actions and tools")
    screen = stream.connect(Cell.named("my-tickets")
                           .emits(my_tickets_mfe.CANCEL_PURCHASE, my_tickets_mfe.GET_PURCHASE_STATUS)
                           .interested_in("PurchaseStatus"))
    purchase_signals = stream.connect(purchase.CELL)
    get = Record(return_=SimpleNamespace(status=SimpleNamespace(value="CONFIRMED")))
    purchase.receive(SimpleNamespace(on=purchase_signals.on, emit=purchase_signals.emit, start=lambda: None),
                   SimpleNamespace(execute=Record().execute), Record(), get, Record())
    statuses = []
    screen.on("PurchaseStatus", statuses.append)
    await screen.emit(Signal.command("GetPurchaseStatus", correlationid="c5", data={"purchaseId": "5"}))
    await stream.deliver()
    check(statuses and statuses[0].kind == "result" and statuses[0].get("status") == "CONFIRMED",
             "GetPurchaseStatus produces the PurchaseStatus result, with the same correlationId")
    try:
        await screen.emit(Signal.command("CancelPurchase", data={"purchaseId": "5"}))
        check(False, "the description's schema rejects the command without a reason")
    except ValueError:
        check(True, "the schema declared by the emitter rejects the command without a reason")

    agent = stream.connect(service.SERVICE
                             .interested_in("*", context_group="Sales", kind="command")
                             .interested_in("*", context_group="Sales", kind="alert"))
    tools = service.tools(agent)
    names = {d["name"] for d in tools.definitions()}
    check({"CancelPurchase", "GetPurchaseStatus", "MovieRecommendationQuestion"} <= names,
             "the Sales group's actions and the declared question become the model's tools")
    check(all("executor" not in a and "source" not in a for a in agent.actions),
             "the actions do not say who executes them")

    async def call_and_deliver(name, input):
        call = asyncio.create_task(tools.call(name, input, "conv-1", deadline=1))
        await asyncio.sleep(0.05)
        await stream.deliver()
        return await call
    return_ = await call_and_deliver("GetPurchaseStatus", {"purchaseId": "6"})
    check(return_["type"] == "PurchaseStatus" and return_["nature"] == "result",
             "calling the tool means emitting the command and waiting for what it produces")

    print("Question and answer")
    specialist = stream.connect(Cell.named("movie-recommendation").in_group("Service")
                                   .emits("MovieRecommendationAnswer").interested_in("MovieRecommendationQuestion"))

    async def answer(p: Signal):
        await specialist.emit(Signal.answer("MovieRecommendationAnswer", correlationid=p.correlationid,
                                              data={"response": "An animated movie on Saturday at 3 p.m."}))
    specialist.on("MovieRecommendationQuestion", answer)
    return_ = await call_and_deliver("MovieRecommendationQuestion", {"question": "Which movie for two children?"})
    check(return_["type"] == "MovieRecommendationAnswer" and return_["nature"] == "answer" and return_["response"],
             "the question is a tool of the model: the answer comes back through the call's correlationId")

    print("Alert")
    detection = stream.connect(Cell.named("fraud-detection").in_group("Sales").emits("FraudDetected"))
    restricted = []
    agent.on("FraudDetected", lambda a: restricted.append(a.get("cpf")))
    await detection.emit(Signal.alert("FraudDetected", data={"cpf": "123", "level": "high", "validUntil": "2026-06-21"}))
    await stream.deliver()
    check(restricted == ["123"], 'the Sales alert reaches the agent through the "*" interest with kind="alert"')

    print("Data composition for presentation")
    signals_vas = stream.connect(my_tickets.CELL)
    purchase_view = MemoryView()
    my_tickets.receive(SimpleNamespace(on=signals_vas.on, emit=signals_vas.emit, start=lambda: None), purchase_view)
    movie_signals = stream.connect(movie_management.CELL)
    showtime_s1 = (SimpleNamespace(screen="3", start=datetime(2026, 11, 21, 20)), SimpleNamespace(title="Sand Planet", rating="14"))
    movie_management.receive(SimpleNamespace(on=movie_signals.on, emit=movie_signals.emit, start=lambda: None),
                          Record(return_=showtime_s1))
    sales = stream.connect(Cell.named("test-ticket-purchase").in_group("Sales")
                             .emits("PurchaseCreated", "SeatsReserved"))
    notification = stream.connect(Cell.named("ui-notification").in_group("Sales").interested_in("PurchaseConsolidated"))
    payments = stream.connect(Cell.named("shopping-cart-test").in_group("Sales").emits("PaymentApproved"))
    tickets = stream.connect(Cell.named("test-ticket-issuance").in_group("Sales").emits("TicketsIssued"))
    screens = stream.connect(Cell.named("ticket-checkout").in_group("Sales")
                            .emits("GetPurchaseSummary").interested_in("PurchaseSummary"))
    ads, summaries = [], []
    notification.on("PurchaseConsolidated", ads.append)
    screens.on("PurchaseSummary", summaries.append)
    await tickets.emit(Signal.event("TicketsIssued", correlationid="k1",
                                      data={"purchaseId": "k1", "showtimeId": "s1", "tickets": ["A1-77"], "seats": ["A1"]}))
    await sales.emit(Signal.event("PurchaseCreated", correlationid="k1",
                                   data={"purchaseId": "k1", "customerId": "cli", "showtimeId": "s1", "cpf": "999"}))
    await stream.deliver()
    await my_tickets.propagate(signals_vas, purchase_view)
    await stream.deliver()
    check(not ads, "while a part is missing, the database does not hand the purchase to the publisher")
    await sales.emit(Signal.event("SeatsReserved", correlationid="k1",
                                   data={"purchaseId": "k1", "showtimeId": "s1", "seats": ["A1"], "amount": 3000, "tickets": []}))
    await payments.emit(Signal.event("PaymentApproved", correlationid="k1",
                                       data={"purchaseId": "k1", "paymentId": "p1", "amount": 3000}))
    await stream.deliver()
    await my_tickets.propagate(signals_vas, purchase_view)
    await my_tickets.propagate(signals_vas, purchase_view)
    await stream.deliver()
    check(len(ads) == 1 and ads[0].get("movie") == "Sand Planet" and ads[0].get("status") == "COMPLETED",
             "with all parts present, in any order, the database hands over the purchase and PurchaseConsolidated is propagated only once")
    await detection.emit(Signal.alert("FraudDetected", data={"cpf": "999", "level": "high", "validUntil": "2026-11-22"}))
    await screens.emit(Signal.command("GetPurchaseSummary", correlationid="q1", data={"purchaseId": "k1"}))
    await stream.deliver()
    check(summaries and summaries[0].get("suspicion") is True and summaries[0].get("screen") == "3",
             "the alert, with another key (the CPF), also composes the view, enriched by the GetShowtime command")

    print("Event Aggregation")
    stored = MemorySignals()
    occup_signals = stream.connect(showtime_occupancy.CELL)
    showtime_occupancy.receive(SimpleNamespace(on=occup_signals.on, emit=occup_signals.emit, start=lambda: None),
                             stored, occupancy_app.CurrentOccupancy(stored))
    manager = stream.connect(Cell.named("showtime-scheduling").in_group("Schedule")
                             .emits("GetShowtimeOccupancy").interested_in("ShowtimeOccupancy"))
    issuance2 = stream.connect(Cell.named("reduction-ticket-issuance").in_group("Sales")
                               .emits("TicketsIssued", "TicketCanceled"))
    occupancies = []
    manager.on("ShowtimeOccupancy", occupancies.append)
    issued = Signal.event("TicketsIssued", correlationid="o1",
                           data={"purchaseId": "o1", "showtimeId": "s9", "tickets": ["X1", "X2"], "seats": ["B1", "B2"]})
    await issuance2.emit(issued)
    stream.issued.append(stream.issued[-1])
    await issuance2.emit(Signal.event("TicketCanceled", correlationid="o1",
                                      data={"purchaseId": "o1", "code": "X2", "seat": "B2"}))
    await manager.emit(Signal.command("GetShowtimeOccupancy", correlationid="q2", data={"showtimeId": "s9"}))
    await stream.deliver()
    check(occupancies and occupancies[0].get("places") == 1 and occupancies[0].get("purchases") == 1,
             "the aggregation adds up the issued tickets and subtracts the canceled one, which only carries the purchase, and ignores the redelivery")
    check(await stored.occupancy("s9") == Occupancy(1, 1), "the aggregation is done by the database over the stored signals")
    calculated = []
    dashboard = stream.connect(Cell.named("occupancy-dashboard").in_group("Schedule").interested_in("OccupancyCalculated"))
    dashboard.on("OccupancyCalculated", calculated.append)
    await showtime_occupancy.propagate(occup_signals, stored)
    await showtime_occupancy.propagate(occup_signals, stored)
    await stream.deliver()
    check(len(calculated) == 1 and calculated[0].get("places") == 1,
             "each new aggregation written by the database is propagated as OccupancyCalculated, once")

    print("Envelope")
    s = Signal.event("TicketsIssued", correlationid="c9", data={"purchaseId": "9"})
    check(de_json(para_json(s)) == s, "the signal goes and comes back in JSON without loss")
    try:
        Signal("x", kind="diagnostic")
        check(False, "an unknown kind is rejected")
    except ValueError:
        check(True, "an unknown kind is rejected")


asyncio.run(main())
print("all tests passed")
