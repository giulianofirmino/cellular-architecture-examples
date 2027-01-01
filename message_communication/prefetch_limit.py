# context: AIOKafkaConsumer, KAFKA
# [book]
AIOKafkaConsumer("ticket-purchase.outbound", bootstrap_servers=KAFKA, group_id="ticket-issuance",
                 max_partition_fetch_bytes=262144,
                 fetch_max_bytes=1048576)
# [/book]
