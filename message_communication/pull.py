# context: consumer, issue
# [book]
while True:
    batches = await consumer.getmany(max_records=10, timeout_ms=1000)
    for messages in batches.values():
        for message in messages:
            await issue(message)
# [/book]
