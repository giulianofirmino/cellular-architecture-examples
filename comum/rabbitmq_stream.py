"""RabbitMQ Streams com o rstream: super streams, consumidores com nome e offsets guardados no servidor."""
from __future__ import annotations

import os

try:                                                   # pip install rstream
    from rstream import (AMQPMessage, ConsumerOffsetSpecification, EventContext, MessageContext,  # noqa: F401
                         OffsetNotFound, OffsetSpecification, OffsetType, RouteType, SuperStreamConsumer,
                         SuperStreamProducer, amqp_decoder)
except ImportError:
    from comum.pendente import pendente
    AMQPMessage = ConsumerOffsetSpecification = EventContext = MessageContext = pendente("rstream", "pip install rstream")
    OffsetSpecification = OffsetType = RouteType = pendente("rstream", "pip install rstream")
    SuperStreamConsumer = SuperStreamProducer = amqp_decoder = pendente("rstream", "pip install rstream")

    class OffsetNotFound(Exception): ...

RABBIT = {"host": os.environ.get("RABBITMQ", "rabbitmq"), "port": 5552, "username": "guest", "password": "guest"}
