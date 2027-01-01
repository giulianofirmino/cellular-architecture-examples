from __future__ import annotations

import os

try:
    from rstream import (AMQPMessage, ConsumerOffsetSpecification, EventContext, MessageContext,  # noqa: F401
                         OffsetNotFound, OffsetSpecification, OffsetType, RouteType, SuperStreamConsumer,
                         SuperStreamProducer, amqp_decoder)
except ImportError:
    from common.pending import pending
    AMQPMessage = ConsumerOffsetSpecification = EventContext = MessageContext = pending("rstream", "pip install rstream")
    OffsetSpecification = OffsetType = RouteType = pending("rstream", "pip install rstream")
    SuperStreamConsumer = SuperStreamProducer = amqp_decoder = pending("rstream", "pip install rstream")

    class OffsetNotFound(Exception): ...

RABBIT = {"host": os.environ.get("RABBITMQ", "rabbitmq"), "port": 5552, "username": "guest", "password": "guest"}
