# context: AIOKafkaConsumer, KAFKA, update_map
# [book]
consumer = AIOKafkaConsumer("showtime-occupancy.outbound", bootstrap_servers=KAFKA,
                              auto_offset_reset="latest")
async for message in consumer:
    await update_map(message)
# [/book]
