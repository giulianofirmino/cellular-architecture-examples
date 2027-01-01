# context: AIOKafkaConsumer, KAFKA, start
# [book]
for _ in range(3):
    start(AIOKafkaConsumer("ticket-purchase.outbound", bootstrap_servers=KAFKA, group_id="ticket-issuance"))
# [/book]
