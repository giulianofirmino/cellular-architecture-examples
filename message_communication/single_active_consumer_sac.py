# context: on_receive, consumer
# [book]
await consumer.subscribe("ticket-purchase.outbound", on_receive,
                          properties={"single-active-consumer": "true", "name": "ticket-issuance"})
# [/book]
