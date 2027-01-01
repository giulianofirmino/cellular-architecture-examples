from __future__ import annotations

from common.resilience import CircuitBreaker, com_retry, temporary
from common.web import json_loads


class UnknownCommand(Exception):
    pass


# [book:135]
def operations(cart):
    return {
        "ApprovePayment":  cart.ApprovePayment,
        "RefundPayment": cart.RefundPayment,
    }


async def forward(cmd: dict, cart, circuit_breaker: CircuitBreaker, para_request):
    if cmd["type"] not in operations(cart):
        raise UnknownCommand(cmd["type"])
    call = lambda: operations(cart)[cmd["type"]](para_request(cmd),
                                                     metadata=[("x-correlation-id", cmd["correlationid"]),
                                                               ("idempotency-key", cmd["id"])])
    try:
        await circuit_breaker.call(call)
    except Exception as error:
        if temporary(error) or str(error) == "circuit open":
            raise
# [/book:135]


async def execute(channel, cart, para_request):
    circuit_breaker = CircuitBreaker(lambda call: com_retry(call, attempts=5),
                               volume_min=20, failure_limit=0.5, reopen_after=30)
    queue = await channel.declare_queue("shopping-cart.inbound", durable=True)
    async with queue.iterator() as messages:
        async for m in messages:
            async with m.process(requeue=True):
                await forward(json_loads(m.body), cart, circuit_breaker, para_request)
