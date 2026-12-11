"""Barramento e caixa de entrada sobre o NATS JetStream."""
import asyncio
import logging
import os
import threading
import time

from signals.signal import Signal, de_json, para_json

log = logging.getLogger("signals.nats")
URL = os.getenv("NATS_URL", "nats://nats:4222")


class NatsBus:
    """O assunto leva a prioridade, o kind e o tipo (sdf.signals.<prioridade>.<kind>.<tipo>):
    o servidor filtra para cada Subscriber, com um curinga por segmento."""
    def __init__(self, ingress: dict):
        self.assunto = ingress["subject"]
        self.loop = asyncio.new_event_loop()                            # o cliente do NATS é assíncrono
        threading.Thread(target=self.loop.run_forever, daemon=True, name="signals-nats").start()
        self.js = self._rodar(self._conectar())

    def _rodar(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(30)

    async def _conectar(self):
        import nats
        return (await nats.connect(URL, max_reconnect_attempts=-1)).jetstream()

    def publish(self, envelope: Signal) -> None:
        prioridade = envelope.priority or "normal"
        assunto = f"{self.assunto}.{prioridade}.{envelope.kind}.{envelope.type}"
        self._rodar(self.js.publish(assunto, para_json(envelope).encode(),
                                    headers={"Nats-Msg-Id": envelope.id}))   # confirmado pelo JetStream


class NatsInbox:
    """Consumidores duráveis compartilhados pelas réplicas, um por prioridade, em ordem:
    os sinais de alta prioridade são lidos primeiro, e cada sinal vai para uma réplica."""
    def __init__(self, binding: dict):
        self.stream = binding["stream"]
        self.duraveis = binding.get("durables") or [binding["durable"]]   # ex.: ["vendas-high", "vendas-normal"]

    def receive(self, entregar, ativo) -> None:
        while True:
            try:
                asyncio.run(self._ler(entregar, ativo))
            except Exception as exc:
                log.warning("Reconectando à caixa de entrada: %s", exc)
                time.sleep(3)

    async def _ler(self, entregar, ativo):
        import nats
        loop = asyncio.get_running_loop()
        nc = await nats.connect(URL, max_reconnect_attempts=-1)
        try:
            js = nc.jetstream()
            assinaturas = [await js.pull_subscribe_bind(d, self.stream) for d in self.duraveis]
            while True:
                ativo()
                mensagens = await self._proximas(assinaturas)
                for m in mensagens:
                    try:
                        await loop.run_in_executor(None, entregar, de_json(m.data))
                        await m.ack()                                   # confirma depois de tratar
                    except Exception as exc:
                        log.warning("Tratamento falhou, sinal devolvido: %s", exc)
                        await m.nak(delay=3)
        finally:
            await nc.close()

    @staticmethod
    async def _proximas(assinaturas):
        """Busca na ordem de prioridade: só lê a seguinte quando a anterior está vazia."""
        for i, sub in enumerate(assinaturas):
            ultima = i == len(assinaturas) - 1
            try:
                return await sub.fetch(10, timeout=2 if ultima else 0.1)
            except asyncio.TimeoutError:
                continue
        return []
