"""Delivery Model do BFF do aplicativo: o ingresso como a tela "Meus ingressos" o mostra."""
from __future__ import annotations

from datetime import datetime, timedelta


def formatar_curto(instante: datetime) -> str:
    return instante.strftime("%d/%m, %Hh%M")


# [livro:29]
def ingresso_da_tela(i: dict) -> dict:
    inicio = datetime.fromisoformat(i["sessao"]["inicio"])
    return {
        "titulo": i["filme"]["titulo"],
        "quando": formatar_curto(inicio),                      # "20/06, 20h00"
        "sala": i["sessao"]["sala"],
        "assento": i["assento"],
        "qrCode": i["codigo"],                                 # exibido offline na portaria
        "lembrete": (inicio - timedelta(minutes=30)).isoformat(),   # para agendar a notificação no aparelho
    }
# [/livro:29]
