"""Eventos internos do monólito modular: um módulo avisa os outros sem conhecê-los, no mesmo processo."""
from __future__ import annotations

from collections import defaultdict
from typing import Awaitable, Callable

from comum.pendente import pendente

outbox = pendente("outbox", "tabela de outbox do módulo, gravada na transação do caso de uso")
emitir = pendente("emitir", "caso de uso EmitirIngressos do módulo da Emissão")


# [livro:mono_eventos]
class EventosInternos:
    """A porta Eventos no mesmo processo: quem publica não sabe quem reage."""

    def __init__(self):
        self.handlers: dict[str, list[Callable[[dict], Awaitable[None]]]] = defaultdict(list)

    def ao_receber(self, tipo: str, handler) -> None:
        self.handlers[tipo].append(handler)

    async def publicar(self, evento: dict) -> None:
        await outbox.gravar(evento)                          # o evento fica registrado, na mesma transação
        for handler in self.handlers[evento["type"]]:
            await handler(evento)                            # depois, cada módulo interessado reage


eventos = EventosInternos()
# a Emissão de Ingressos reage à compra confirmada, sem que a Compra de Ingressos a conheça
eventos.ao_receber("CompraConfirmada", lambda e: emitir.executar(e["data"]["compraId"]))
# [/livro:mono_eventos]
