# context: ConsumerConfig, js
# [book]
await js.add_consumer("ticket-purchase", ConsumerConfig(durable_name="ticket-issuance", max_ack_pending=100))
# [/book]
