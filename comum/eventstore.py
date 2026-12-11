"""EventStoreDB (KurrentDB) com o cliente esdbclient."""
from __future__ import annotations

import json as _json
import os
from uuid import UUID, uuid4, uuid5  # noqa: F401

try:                                                   # pip install esdbclient
    from esdbclient import AsyncEventStoreDBClient, NewEvent, StreamState  # noqa: F401
    from esdbclient.exceptions import NotFoundError, WrongCurrentVersion  # noqa: F401
    _INSTALADO = True
except ImportError:
    from comum.pendente import pendente
    AsyncEventStoreDBClient = NewEvent = StreamState = pendente("esdbclient", "pip install esdbclient")
    _INSTALADO = False

    class NotFoundError(Exception): ...

    class WrongCurrentVersion(Exception): ...

eventstore = (AsyncEventStoreDBClient(uri=os.environ.get("ESDB_URI", "esdb://eventstore:2113?tls=false"))
              if _INSTALADO else pendente("eventstore", "pip install esdbclient"))


def novo_evento(tipo: str, dados: dict, id: UUID | None = None, correlationid: str | None = None) -> NewEvent:
    metadata = _json.dumps({"correlationid": correlationid}).encode() if correlationid else b""
    return NewEvent(type=tipo, data=_json.dumps(dados).encode(), metadata=metadata, id=id or uuid4())


def dados(evento) -> dict:
    return _json.loads(evento.data)


def hash_estavel(texto: str) -> int:
    """Hash que não muda entre processos (o hash() do Python muda a cada execução)."""
    import zlib
    return zlib.crc32(texto.encode())
