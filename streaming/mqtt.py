from __future__ import annotations

import json

try:
    import aiomqtt
except ImportError:
    from agentic import _missing as aiomqtt

BROKER = "mqtt.ourcinema.com.br"


# [book:st_mqtt]
async def warn_customer(customer_id: str, purchase: dict) -> None:
    async with aiomqtt.Client(BROKER, port=8883, tls_params=aiomqtt.TLSParameters()) as mqtt:
        await mqtt.publish(f"customers/{customer_id}/purchases/{purchase['purchaseId']}",
                           json.dumps(purchase), qos=1,
                           retain=True)
# [/book:st_mqtt]


# [book:topic_mqtt]
async def follow_map(showtime_id: str, update) -> None:
    async with aiomqtt.Client(BROKER, port=8883, tls_params=aiomqtt.TLSParameters(),
                              clean_session=True) as mqtt:
        await mqtt.subscribe(f"showtimes/{showtime_id}/seats/+", qos=0)
        async for msg in mqtt.messages:
            update(json.loads(msg.payload))
# [/book:topic_mqtt]
