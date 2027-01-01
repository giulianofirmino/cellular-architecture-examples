from __future__ import annotations

import json as _json
import os
from uuid import UUID, uuid4, uuid5  # noqa: F401

try:
    from esdbclient import AsyncEventStoreDBClient, NewEvent, StreamState  # noqa: F401
    from esdbclient.exceptions import NotFoundError, WrongCurrentVersion  # noqa: F401
    _INSTALLED = True
except ImportError:
    from common.pending import pending
    AsyncEventStoreDBClient = NewEvent = StreamState = pending("esdbclient", "pip install esdbclient")
    _INSTALLED = False

    class NotFoundError(Exception): ...

    class WrongCurrentVersion(Exception): ...

eventstore = (AsyncEventStoreDBClient(uri=os.environ.get("ESDB_URI", "esdb://eventstore:2113?tls=false"))
              if _INSTALLED else pending("eventstore", "pip install esdbclient"))


def new_event(type: str, payload: dict, id: UUID | None = None, correlationid: str | None = None) -> NewEvent:
    metadata = _json.dumps({"correlationid": correlationid}).encode() if correlationid else b""
    return NewEvent(type=type, data=_json.dumps(payload).encode(), metadata=metadata, id=id or uuid4())


def payload(event) -> dict:
    return _json.loads(event.data)


def stable_hash(text: str) -> int:
    import zlib
    return zlib.crc32(text.encode())
