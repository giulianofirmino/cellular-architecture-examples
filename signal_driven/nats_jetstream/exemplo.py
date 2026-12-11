"""Sinais do Nosso Cinema sobre o NATS JetStream, com a biblioteca signals (NatsBus e NatsInbox).

    python signal_driven/nats_jetstream/exemplo.py           (a partir da raiz, com o NATS no ar)
    python cinema.py testar signal_driven                    (pela CLI, dentro do laboratório)

O que acontece:
1. Provisiona o que o Signal Registry criaria para a célula Emissão de Ingressos: o stream SDF_SIGNALS
   (assuntos sdf.signals.<prioridade>.<kind>.<tipo>) e um consumidor durável por prioridade,
   filtrado pelos sinais em que a célula declarou interesse.
2. A Compra de Ingressos emite CompraConfirmada pelo NatsBus: três sinais normais e um de alta prioridade.
3. A Emissão de Ingressos lê pelo NatsInbox e mostra o que o JetStream garante:
   - o sinal de alta prioridade é tratado antes dos normais, mesmo tendo sido emitido depois;
   - a confirmação (ack) só sai depois do tratamento: o sinal que falha volta (nak) e é tratado de novo;
   - o mesmo sinal emitido duas vezes (mesmo id, header Nats-Msg-Id) é guardado uma vez só.

NATS_URL aponta o servidor (padrão nats://nats:4222, o serviço do compose; fora do compose, use
NATS_URL=nats://localhost:4222).
"""
from __future__ import annotations

import asyncio
import os
import pathlib
import sys
import threading
import time
import uuid
from datetime import datetime, timezone

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "signal_driven")]

from signals import Signal  # noqa: E402
from signals.nats import URL, NatsBus, NatsInbox  # noqa: E402

STREAM = "SDF_SIGNALS"
ASSUNTO = "sdf.signals"                       # o ingress do Signal Stream: sdf.signals.<prioridade>.<kind>.<tipo>
CELULA = "emissao-ingressos"
INTERESSES = ["CompraConfirmada"]             # o que a célula declarou em interested_in(...)
DURAVEIS = [f"{CELULA}-high", f"{CELULA}-normal"]   # lidos nessa ordem pelo NatsInbox

ok = 0


def conferir(condicao, mensagem):
    global ok
    if not condicao:
        raise AssertionError(mensagem)
    ok += 1
    print("  ok ·", mensagem)


async def provisionar():
    """O que o Signal Registry faz ao registrar a célula: o stream e os consumidores duráveis dela."""
    import nats
    from nats.js.api import AckPolicy, ConsumerConfig, StreamConfig
    try:
        nc = await nats.connect(URL, connect_timeout=5, max_reconnect_attempts=2, reconnect_time_wait=1)
    except Exception as erro:  # noqa: BLE001
        raise SystemExit(f"Não consegui conectar ao NATS em {URL} ({erro!r}). Suba a arquitetura: "
                         "python cinema.py subir signal_driven") from None
    js = nc.jetstream()
    try:
        await js.delete_stream(STREAM)                # o exemplo começa do zero a cada execução
    except Exception:  # noqa: BLE001
        pass
    await js.add_stream(StreamConfig(name=STREAM, subjects=[f"{ASSUNTO}.>"], duplicate_window=120))
    for prioridade, duravel in zip(("high", "normal"), DURAVEIS):
        await js.add_consumer(STREAM, ConsumerConfig(
            durable_name=duravel, ack_policy=AckPolicy.EXPLICIT, ack_wait=10, max_deliver=5,
            filter_subjects=[f"{ASSUNTO}.{prioridade}.event.{t}" for t in INTERESSES]))
    await nc.close()


def compra_confirmada(compra: str, prioridade: str | None = None, id: str | None = None) -> Signal:
    """O envelope como a biblioteca o completa ao emitir (id, source e time)."""
    return Signal.event("CompraConfirmada", data={"compraId": compra, "assentos": ["F7", "F8"]}, key=compra,
                        correlationid=compra, id=id or str(uuid.uuid4()), source="compra-ingressos",
                        time=datetime.now(timezone.utc), priority=prioridade)


def main():
    print(f"NATS JetStream em {URL}")
    asyncio.run(provisionar())
    print("Provisionado: stream", STREAM, "e consumidores", ", ".join(DURAVEIS))

    # 2. a Compra de Ingressos emite
    bus = NatsBus({"subject": ASSUNTO})
    repetido = str(uuid.uuid4())
    for n in (1, 2, 3):
        bus.publish(compra_confirmada(f"compra-{n}"))
    bus.publish(compra_confirmada("compra-vip", prioridade="high"))
    bus.publish(compra_confirmada("compra-4", id=repetido))
    bus.publish(compra_confirmada("compra-4", id=repetido))     # reenviado pelo emissor: mesmo Nats-Msg-Id
    print("Emitidos: 6 sinais (1 de alta prioridade, 1 repetido)")

    # 3. a Emissão de Ingressos recebe
    tratados, tentativas = [], {}
    pronto = threading.Event()

    def entregar(sinal: Signal):
        compra = sinal.data["compraId"]
        tentativas[compra] = tentativas.get(compra, 0) + 1
        if compra == "compra-2" and tentativas[compra] == 1:
            raise RuntimeError("falha simulada ao emitir os ingressos")   # o NatsInbox devolve com nak
        tratados.append(compra)
        if len(tratados) >= 5:
            pronto.set()

    inbox = NatsInbox({"stream": STREAM, "durables": DURAVEIS})
    threading.Thread(target=inbox.receive, args=(entregar, lambda: None), daemon=True).start()
    if not pronto.wait(40):
        raise SystemExit(f"tempo esgotado; tratados até aqui: {tratados}")
    time.sleep(1)   # dá tempo de uma eventual entrega duplicada aparecer

    print("Tratados, em ordem:", ", ".join(tratados))
    conferir(tratados[0] == "compra-vip", "o sinal de alta prioridade é tratado primeiro")
    conferir(tentativas["compra-2"] == 2 and "compra-2" in tratados,
             "o sinal que falhou voltou (nak) e foi tratado na segunda tentativa")
    conferir(tratados.count("compra-4") == 1, "o sinal repetido (mesmo Nats-Msg-Id) foi guardado uma vez só")
    conferir(sorted(tratados) == ["compra-1", "compra-2", "compra-3", "compra-4", "compra-vip"],
             "cada sinal foi tratado exatamente uma vez")
    print(f"{ok} verificações, todas passaram")


if __name__ == "__main__":
    main()
