"""Substitutos para quando os frameworks não estão instalados: os módulos carregam, e o uso avisa o que falta.

    pip install -r agentic/requirements.txt
"""
from __future__ import annotations

INSTALAR = "pip install -r agentic/requirements.txt"


class Ausente:
    """Aceita construção, atributos e chamadas; falha só quando o resultado é usado de fato."""
    def __init__(self, nome: str):
        self._nome = nome

    def __getattr__(self, attr):
        return Ausente(f"{self._nome}.{attr}")

    def __call__(self, *args, **kwargs):
        return Ausente(f"{self._nome}()")

    def _falhar(self, *args):
        raise NotImplementedError(f"{self._nome}: framework não instalado ({INSTALAR})")

    __await__ = __iter__ = __enter__ = __getitem__ = __str__ = _falhar

    def __or__(self, outro):
        return Ausente(f"{self._nome} | ...")

    __ror__ = __or__

    def __repr__(self):
        return f"<ausente {self._nome}>"


def tool(*args, **kwargs):
    """Aceita @tool, @tool("nome") e @tool("nome", description=...): devolve a função sem mudar nada."""
    if len(args) == 1 and callable(args[0]) and not kwargs:
        return args[0]
    return lambda f: f


def __getattr__(nome):
    return Ausente(nome)
