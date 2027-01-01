from __future__ import annotations

import asyncio
import importlib
import inspect
import logging
import os
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Protocol
from uuid import uuid4

import requests

from signals.cell import Cell
from signals.signal import Signal

log = logging.getLogger("signals")
Handler = Callable[[Signal], Any]
Deliver = Callable[[Signal], None]


class SignalClient(ABC):
    @abstractmethod
    async def emit(self, signal: Signal) -> None: ...
    @abstractmethod
    def on(self, type: str, handler: Handler, kind: str | None = None) -> None: ...
    @abstractmethod
    def start(self) -> None: ...

    @staticmethod
    async def connect(context: Cell) -> "SignalClient":
        config = SignalStreamConfig.from_environment()
        registration = await asyncio.to_thread(record, context, config)
        bus = load(BUSES, registration["ingress"]["broker"])(registration["ingress"])
        inbox = load(BOXES, registration["binding"]["broker"])(registration["binding"])
        return StreamSignalClient(context, config, registration["generation"], bus, inbox, registration.get("actions", []),
                                  reads(registration))


    @staticmethod
    async def actions(context_group: str | None = None) -> list[dict]:
        config = SignalStreamConfig.from_environment()
        params = {"contextGroup": context_group} if context_group else {}
        r = await asyncio.to_thread(requests.get, f"{config.registry}/actions", params=params, timeout=15)
        r.raise_for_status()
        return r.json()


BUSES = {"kafka": "signals.kafka:KafkaBus",
               "rabbit-stream": "signals.rabbit:RabbitStreamBus",
               "rabbit-topic": "signals.rabbit:RabbitTopicBus",
               "sns": "signals.sns:SnsBus",
               "nats": "signals.nats:NatsBus"}
BOXES = {"kafka": "signals.kafka:KafkaInbox",
          "rabbit-stream": "signals.rabbit:RabbitStreamInbox",
          "rabbit": "signals.rabbit:RabbitInbox",
          "nats": "signals.nats:NatsInbox",
          "sqs": "signals.sqs:SqsInbox"}


def reads(registration: dict) -> dict[str, Signal]:
    return {i["type"]: Signal(i["type"], schemas={i["readVersion"]: i["readSchema"]})
            for i in registration.get("consumes", []) if i.get("readVersion")}


def load(table: dict[str, str], broker: str):
    if broker not in table:
        raise RuntimeError(f"Implementation not found: {broker}")
    module, class_ = table[broker].split(":")
    return getattr(importlib.import_module(module), class_)


@dataclass(frozen=True)
class SignalStreamConfig:
    registry: str
    inbox: str
    version: str

    @staticmethod
    def from_environment() -> "SignalStreamConfig":
        return SignalStreamConfig(
            os.environ.get("SIGNAL_REGISTRY", "http://registry:8000"),
            os.environ.get("SIGNAL_INBOX", "kafka"),
            os.environ.get("APP_VERSION", "1.0.0"))


def record(context: Cell, config: SignalStreamConfig) -> dict:
    body = {**context.declaration(), "deployment_version": config.version, "destination_broker": config.inbox}
    attempt = 0
    while True:
        try:
            r = requests.post(f"{config.registry}/apps", json=body, timeout=15)
            if 400 <= r.status_code < 500:
                raise ValueError(f"Declaration rejected by the registry: {r.status_code} {r.text}")
            r.raise_for_status()
            return r.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
            attempt += 1
            wait = min(2 ** min(attempt - 1, 4), 15)
            log.warning("Registry unavailable, retrying in %ss: %s", wait, exc)
            time.sleep(wait)


class SignalBus(Protocol):
    def publish(self, envelope: Signal) -> None: ...

class SignalInbox(Protocol):
    def receive(self, deliver: Deliver, active: Callable[[], None]) -> None: ...


class StreamSignalClient(SignalClient):
    def __init__(self, context: Cell, config: SignalStreamConfig, generation: int,
                 bus: SignalBus, inbox: SignalInbox, actions: list[dict] | None = None,
                 reads: dict[str, Signal] | None = None):
        self.context, self.config, self.generation = context, config, generation
        self.bus, self.inbox = bus, inbox
        self.actions: list[dict] = actions or []
        self.reads: dict[str, Signal] = reads or {}
        self.handlers: dict[str, Handler] = {}
        self.kind_handlers: dict[str | None, Handler] = {}
        self.last_heartbeat = 0.0

    def _action(self, type: str) -> dict | None:
        return next((a for a in self.actions if a["name"] == type), None)

    async def emit(self, signal: Signal) -> None:
        if signal.kind is None:
            raise ValueError(f"Signal without a nature: create it with Signal.event, Signal.command...: {signal.type}")
        action = self._action(signal.type)
        if signal.type not in self.context.emitted and not action:
            raise ValueError(f"Signal not declared as emitted: {signal.type}")
        message, schema = self.context.messages.get(signal.type), None
        if action and not message:
            message = Signal(action["name"], action["description"], {action.get("version") or "V1": action["input_schema"]})
        if message:
            message.validate(signal.data)
            schema = f"{self.config.registry}/schemas/{signal.type}/{message.current}"
        group = (action or {}).get("contextGroup") or (message.contextgroup if message else None) or self.context.context_group
        await asyncio.to_thread(self.bus.publish, replace(signal, id=str(uuid4()), source=self.context.name,
                                                           time=datetime.now(timezone.utc), dataschema=schema,
                                                           contextgroup=group))

    def on(self, type: str, handler: Handler, kind: str | None = None) -> None:
        if type == "*":
            if not self.context.wildcards:
                raise ValueError('Handler "*" requires a "*" interest')
            self.kind_handlers[kind] = handler
            return
        produced = {p for a in self.actions for p in a["produces"]}
        if type not in self.context.interests and type not in produced and not self.context.wildcards:
            raise ValueError(f"Signal not declared: {type}")
        self.handlers[type] = handler

    def start(self) -> None:
        loop = asyncio.get_running_loop()
        def deliver(signal: Signal) -> None:
            asyncio.run_coroutine_threadsafe(self.dispatch(signal), loop).result()
        threading.Thread(target=self.inbox.receive, args=(deliver, self.active),
                         name=f"signals-{self.context.name}", daemon=True).start()
        threading.Thread(target=self.heartbeat, daemon=True).start()

    async def dispatch(self, signal: Signal) -> None:
        read = self.reads.get(signal.type)
        if read:
            try:
                read.validate(signal.data)
            except ValueError as exc:
                log.error("Signal %s %s outside version %s: %s", signal.type, signal.id, read.current, exc)
                return
        handler = (self.handlers.get(signal.type) or self.kind_handlers.get(signal.kind)
                   or self.kind_handlers.get(None))
        if handler and inspect.isawaitable(result := handler(signal)):
            await result

    def active(self) -> None:
        self.last_heartbeat = time.monotonic()

    def update(self) -> None:
        try:
            r = requests.get(f"{self.config.registry}/apps/{self.context.name}", timeout=5)
            r.raise_for_status()
            registration = r.json()
            self.actions, self.generation = registration.get("actions", []), registration["generation"]
            self.reads = reads(registration)
        except requests.RequestException:
            pass

    def heartbeat(self) -> None:
        cycles = 0
        while True:
            cycles += 1
            if self.context.wildcards and cycles % 10 == 0:
                self.update()
            if time.monotonic() - self.last_heartbeat < 8:
                try:
                    r = requests.post(f"{self.config.registry}/apps/{self.context.name}/heartbeat",
                                      json={"generation": self.generation}, timeout=2)
                    if r.status_code == 409:
                        self.update()
                except requests.RequestException:
                    pass
            time.sleep(3)
