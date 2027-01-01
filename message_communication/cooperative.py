# context: on_receive, consumer
# [book]
await consumer.subscribe("ticket-purchase.outbound", on_receive,
                          initial_credit=1)
# [/book]
