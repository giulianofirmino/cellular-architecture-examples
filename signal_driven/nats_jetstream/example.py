from __future__ import annotations

import asyncio
import os
import pathlib
import sys
import threading
import time
import uuid
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "signal_driven")]

from signals import Signal  # noqa: E402
from signals.nats import URL, NatsBus, NatsInbox  # noqa: E402

STREAM = "SDF_SIGNALS"
SUBJECT = "sdf.signals"
CELL = "ticket-issuance"
INTERESTS = ["PurchaseConfirmed"]
DURABLE = [f"{CELL}-high", f"{CELL}-normal"]

ok = 0


def check(condition, message):
    global ok
    if not condition:
        raise AssertionError(message)
    ok += 1
    print("  ok ·", message)


async def provision():
    import nats
    from nats.js.api import AckPolicy, ConsumerConfig, StreamConfig
    try:
        nc = await nats.connect(URL, connect_timeout=5, max_reconnect_attempts=2, reconnect_time_wait=1)
    except Exception as error:  # noqa: BLE001
        raise SystemExit(f"Could not connect to NATS at {URL} ({error!r}). Start the architecture: "
                         "python cinema.py up signal_driven") from None
    js = nc.jetstream()
    try:
        await js.delete_stream(STREAM)
    except Exception:  # noqa: BLE001
        pass
    await js.add_stream(StreamConfig(name=STREAM, subjects=[f"{SUBJECT}.>"], duplicate_window=120))
    for priority, durable in zip(("high", "normal"), DURABLE):
        await js.add_consumer(STREAM, ConsumerConfig(
            durable_name=durable, ack_policy=AckPolicy.EXPLICIT, ack_wait=10, max_deliver=5,
            filter_subjects=[f"{SUBJECT}.{priority}.event.{t}" for t in INTERESTS]))
    await nc.close()


def purchase_confirmed(purchase: str, priority: str | None = None, id: str | None = None) -> Signal:
    return Signal.event("PurchaseConfirmed", data={"purchaseId": purchase, "seats": ["F7", "F8"]}, key=purchase,
                        correlationid=purchase, id=id or str(uuid.uuid4()), source="ticket-purchase",
                        time=datetime.now(timezone.utc), priority=priority)


def main():
    print(f"NATS JetStream at {URL}")
    asyncio.run(provision())
    print("Provisioned: stream", STREAM, "and consumers", ", ".join(DURABLE))

    bus = NatsBus({"subject": SUBJECT})
    repeated = str(uuid.uuid4())
    for n in (1, 2, 3):
        bus.publish(purchase_confirmed(f"purchase-{n}"))
    bus.publish(purchase_confirmed("purchase-vip", priority="high"))
    bus.publish(purchase_confirmed("purchase-4", id=repeated))
    bus.publish(purchase_confirmed("purchase-4", id=repeated))
    print("Emitted: 6 signals (1 high priority, 1 repeated)")

    handled, attempts = [], {}
    ready = threading.Event()

    def deliver(signal: Signal):
        purchase = signal.data["purchaseId"]
        attempts[purchase] = attempts.get(purchase, 0) + 1
        if purchase == "purchase-2" and attempts[purchase] == 1:
            raise RuntimeError("simulated failure when issuing the tickets")
        handled.append(purchase)
        if len(handled) >= 5:
            ready.set()

    inbox = NatsInbox({"stream": STREAM, "durables": DURABLE})
    threading.Thread(target=inbox.receive, args=(deliver, lambda: None), daemon=True).start()
    if not ready.wait(40):
        raise SystemExit(f"timed out; handled so far: {handled}")
    time.sleep(1)

    print("Handled, in order:", ", ".join(handled))
    check(handled[0] == "purchase-vip", "the high-priority signal is handled first")
    check(attempts["purchase-2"] == 2 and "purchase-2" in handled,
             "the signal that failed came back (nak) and was handled on the second attempt")
    check(handled.count("purchase-4") == 1, "the repeated signal (same Nats-Msg-Id) was stored only once")
    check(sorted(handled) == ["purchase-1", "purchase-2", "purchase-3", "purchase-4", "purchase-vip"],
             "each signal was handled exactly once")
    print(f"{ok} checks, all passed")


if __name__ == "__main__":
    main()
