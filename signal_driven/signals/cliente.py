"""Signal Client: o único ponto de contato das aplicações com o Signal Stream."""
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
Entregar = Callable[[Signal], None]          # bloqueia até o sinal ser tratado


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
        registro = await asyncio.to_thread(registrar, context, config)    # o registry cria a caixa de entrada
        bus = carregar(BARRAMENTOS, registro["ingress"]["broker"])(registro["ingress"])
        inbox = carregar(CAIXAS, registro["binding"]["broker"])(registro["binding"])
        return StreamSignalClient(context, config, registro["generation"], bus, inbox, registro.get("actions", []),
                                  leituras(registro))


    @staticmethod
    async def actions(context_group: str | None = None) -> list[dict]:
        """Ações disponíveis: os comandos que as aplicações executam, com descrição, schema e o que produzem."""
        config = SignalStreamConfig.from_environment()
        params = {"contextGroup": context_group} if context_group else {}
        r = await asyncio.to_thread(requests.get, f"{config.registry}/actions", params=params, timeout=15)
        r.raise_for_status()
        return r.json()


# tecnologias disponíveis; o módulo só é importado quando usado
BARRAMENTOS = {"kafka": "signals.kafka:KafkaBus",                     # stream do Kafka
               "rabbit-stream": "signals.rabbit:RabbitStreamBus",      # stream do RabbitMQ
               "rabbit-topic": "signals.rabbit:RabbitTopicBus",        # topic do RabbitMQ
               "sns": "signals.sns:SnsBus",                            # tópico do Amazon SNS
               "nats": "signals.nats:NatsBus"}                         # stream do NATS JetStream
CAIXAS = {"kafka": "signals.kafka:KafkaInbox",
          "rabbit-stream": "signals.rabbit:RabbitStreamInbox",
          "rabbit": "signals.rabbit:RabbitInbox",                      # queue do RabbitMQ
          "nats": "signals.nats:NatsInbox",
          "sqs": "signals.sqs:SqsInbox"}


def leituras(registro: dict) -> dict[str, Signal]:
    """A versão que a célula lê de cada sinal, resolvida pelo registry: a declarada ou a mais recente."""
    return {i["type"]: Signal(i["type"], schemas={i["readVersion"]: i["readSchema"]})
            for i in registro.get("consumes", []) if i.get("readVersion")}


def carregar(tabela: dict[str, str], broker: str):
    if broker not in tabela:
        raise RuntimeError(f"Implementação não encontrada: {broker}")
    modulo, classe = tabela[broker].split(":")
    return getattr(importlib.import_module(modulo), classe)


@dataclass(frozen=True)
class SignalStreamConfig:
    registry: str         # endereço do Signal Registry
    inbox: str            # kafka | rabbit-stream | nats | rabbit | sqs
    version: str          # versão implantada da aplicação

    @staticmethod
    def from_environment() -> "SignalStreamConfig":
        return SignalStreamConfig(
            os.environ.get("SIGNAL_REGISTRY", "http://registry:8000"),
            os.environ.get("SIGNAL_INBOX", "kafka"),
            os.environ.get("APP_VERSION", "1.0.0"))


def registrar(context: Cell, config: SignalStreamConfig) -> dict:
    """Registra a declaração no registry e recebe o vínculo com a caixa de entrada exclusiva."""
    corpo = {**context.declaration(), "deployment_version": config.version, "destination_broker": config.inbox}
    tentativa = 0
    while True:
        try:
            r = requests.post(f"{config.registry}/apps", json=corpo, timeout=15)
            if 400 <= r.status_code < 500:
                raise ValueError(f"Declaração recusada pelo registry: {r.status_code} {r.text}")
            r.raise_for_status()
            return r.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as exc:
            tentativa += 1                       # registry indisponível: tenta de novo com espera crescente
            espera = min(2 ** min(tentativa - 1, 4), 15)
            log.warning("Registry indisponível, nova tentativa em %ss: %s", espera, exc)
            time.sleep(espera)


class SignalBus(Protocol):
    def publish(self, envelope: Signal) -> None: ...              # grava no barramento único

class SignalInbox(Protocol):
    def receive(self, entregar: Entregar, ativo: Callable[[], None]) -> None: ...   # lê a caixa de entrada


class StreamSignalClient(SignalClient):
    def __init__(self, context: Cell, config: SignalStreamConfig, generation: int,
                 bus: SignalBus, inbox: SignalInbox, actions: list[dict] | None = None,
                 leituras: dict[str, Signal] | None = None):
        self.context, self.config, self.generation = context, config, generation
        self.bus, self.inbox = bus, inbox
        self.actions: list[dict] = actions or []        # com interesse "*": as ações informadas pela plataforma
        self.leituras: dict[str, Signal] = leituras or {}   # o schema da versão que a célula lê de cada sinal
        self.handlers: dict[str, Handler] = {}
        self.kind_handlers: dict[str | None, Handler] = {}
        self.ultimo_sinal_de_vida = 0.0

    def _acao(self, tipo: str) -> dict | None:
        return next((a for a in self.actions if a["name"] == tipo), None)

    async def emit(self, signal: Signal) -> None:
        if signal.kind is None:
            raise ValueError(f"Sinal sem natureza: crie-o com Signal.event, Signal.command...: {signal.type}")
        acao = self._acao(signal.type)
        if signal.type not in self.context.emitted and not acao:
            raise ValueError(f"Sinal não declarado como emitido: {signal.type}")
        mensagem, schema = self.context.messages.get(signal.type), None
        if acao and not mensagem:                # um comando de uma ação: valida contra o schema de quem o executa
            mensagem = Signal(acao["name"], acao["description"], {acao.get("version") or "V1": acao["input_schema"]})
        if mensagem:                             # valida contra a versão atual e informa o schema no envelope
            mensagem.validar(signal.data)
            schema = f"{self.config.registry}/schemas/{signal.type}/{mensagem.atual}"
        # o grupo de contextos vai no envelope: é por ele, e não pela origem, que o interesse "*" filtra
        grupo = (acao or {}).get("contextGroup") or (mensagem.contextgroup if mensagem else None) or self.context.context_group
        await asyncio.to_thread(self.bus.publish, replace(signal, id=str(uuid4()), source=self.context.name,
                                                           time=datetime.now(timezone.utc), dataschema=schema,
                                                           contextgroup=grupo))

    def on(self, type: str, handler: Handler, kind: str | None = None) -> None:
        # on("*", handler, kind="alert"): trata qualquer sinal dessa natureza recebido pelo interesse "*"
        if type == "*":
            if not self.context.wildcards:
                raise ValueError('Tratamento "*" exige um interesse "*"')
            self.kind_handlers[kind] = handler
            return
        produzidos = {p for a in self.actions for p in a["produces"]}
        # um tipo pode chegar por um interesse "*", como um alerta específico do grupo
        if type not in self.context.interests and type not in produzidos and not self.context.wildcards:
            raise ValueError(f"Sinal não declarado: {type}")
        self.handlers[type] = handler

    def start(self) -> None:
        loop = asyncio.get_running_loop()
        def entregar(signal: Signal) -> None:   # roda na thread da caixa de entrada
            asyncio.run_coroutine_threadsafe(self.dispatch(signal), loop).result()
        threading.Thread(target=self.inbox.receive, args=(entregar, self.ativo),
                         name=f"signals-{self.context.name}", daemon=True).start()
        threading.Thread(target=self.sinal_de_vida, daemon=True).start()

    async def dispatch(self, signal: Signal) -> None:
        leitura = self.leituras.get(signal.type)
        if leitura:                              # lê o sinal pela versão declarada no interesse
            try:
                leitura.validar(signal.data)
            except ValueError as exc:            # não cumpre a versão que a célula lê: erro técnico, não chega ao tratamento
                log.error("Sinal %s %s fora da versão %s: %s", signal.type, signal.id, leitura.atual, exc)
                return
        handler = (self.handlers.get(signal.type) or self.kind_handlers.get(signal.kind)
                   or self.kind_handlers.get(None))
        if handler and inspect.isawaitable(resultado := handler(signal)):   # aceita funções síncronas e assíncronas
            await resultado

    def ativo(self) -> None:
        self.ultimo_sinal_de_vida = time.monotonic()

    def atualizar(self) -> None:
        """Busca no registry as ações e as versões lidas atuais: o grupo pode ter ganhado ações, e um sinal, uma versão nova."""
        try:
            r = requests.get(f"{self.config.registry}/apps/{self.context.name}", timeout=5)
            r.raise_for_status()
            registro = r.json()
            self.actions, self.generation = registro.get("actions", []), registro["generation"]
            self.leituras = leituras(registro)  # com "latest", passa a ler a versão nova
        except requests.RequestException:
            pass

    def sinal_de_vida(self) -> None:
        """Informa ao registry que a aplicação está consumindo a sua caixa de entrada."""
        ciclos = 0
        while True:
            ciclos += 1
            if self.context.wildcards and ciclos % 10 == 0:
                self.atualizar()
            if time.monotonic() - self.ultimo_sinal_de_vida < 8:
                try:
                    r = requests.post(f"{self.config.registry}/apps/{self.context.name}/heartbeat",
                                      json={"generation": self.generation}, timeout=2)
                    if r.status_code == 409:     # nova geração, por exemplo porque as ações mudaram
                        self.atualizar()
                except requests.RequestException:
                    pass
            time.sleep(3)
