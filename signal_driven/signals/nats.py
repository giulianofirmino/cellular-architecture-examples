import asyncio
import logging
import os
import threading
import time

from signals.signal import Signal, de_json, para_json

log = logging.getLogger("signals.nats")
URL = os.getenv("NATS_URL", "nats://nats:4222")


class NatsBus:
    def __init__(self, ingress: dict):
        self.subject = ingress["subject"]
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True, name="signals-nats").start()
        self.js = self._run(self._connect())

    def _run(self, chorus):
        return asyncio.run_coroutine_threadsafe(chorus, self.loop).result(30)

    async def _connect(self):
        import nats
        return (await nats.connect(URL, max_reconnect_attempts=-1)).jetstream()

    def publish(self, envelope: Signal) -> None:
        priority = envelope.priority or "normal"
        subject = f"{self.subject}.{priority}.{envelope.kind}.{envelope.type}"
        self._run(self.js.publish(subject, para_json(envelope).encode(),
                                    headers={"Nats-Msg-Id": envelope.id}))


class NatsInbox:
    def __init__(self, binding: dict):
        self.stream = binding["stream"]
        self.durable = binding.get("durables") or [binding["durable"]]

    def receive(self, deliver, active) -> None:
        while True:
            try:
                asyncio.run(self._read(deliver, active))
            except Exception as exc:
                log.warning("Reconnecting to the inbox: %s", exc)
                time.sleep(3)

    async def _read(self, deliver, active):
        import nats
        loop = asyncio.get_running_loop()
        nc = await nats.connect(URL, max_reconnect_attempts=-1)
        try:
            js = nc.jetstream()
            subscriptions = [await js.pull_subscribe_bind(d, self.stream) for d in self.durable]
            while True:
                active()
                messages = await self._next(subscriptions)
                for m in messages:
                    try:
                        await loop.run_in_executor(None, deliver, de_json(m.data))
                        await m.ack()
                    except Exception as exc:
                        log.warning("Handler failed, signal returned: %s", exc)
                        await m.nak(delay=3)
        finally:
            await nc.close()

    @staticmethod
    async def _next(subscriptions):
        for i, sub in enumerate(subscriptions):
            last = i == len(subscriptions) - 1
            try:
                return await sub.fetch(10, timeout=2 if last else 0.1)
            except asyncio.TimeoutError:
                continue
        return []
