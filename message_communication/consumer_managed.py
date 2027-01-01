# context: buffer, consumer
# [book]
if len(buffer) > 100:
    consumer.pause(*consumer.assignment())
elif len(buffer) < 20:
    consumer.resume(*consumer.assignment())
batches = await consumer.getmany(timeout_ms=100)
# [/book]
