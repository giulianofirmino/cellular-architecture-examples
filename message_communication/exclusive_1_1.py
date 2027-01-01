# context: AIOKafkaConsumer, KAFKA
# [book]
consumer = AIOKafkaConsumer("ticket-purchase.outbound", bootstrap_servers=KAFKA,
                              group_id="ticket-issuance")
await consumer.start()
# [/book]
