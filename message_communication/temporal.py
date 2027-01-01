# context: Message, late, purchase_id, body, js, deadline, redis
# [book]
await js.publish("presale.scheduled", b"{}", headers={"Nats-Schedule": "@at 2026-12-12T12:00:00Z",
                                                     "Nats-Schedule-Target": "presale.open"})
await late.publish(Message(body, headers={"x-delay": 30_000}), routing_key="issuance.attempt")
await js.publish("occupancy.check", b"{}")
await redis.zadd("issuance.reissue", {purchase_id: deadline.timestamp()})
# [/book]
