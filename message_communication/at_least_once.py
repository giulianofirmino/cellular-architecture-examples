# context: consumer, issue
# [book]
async for message in consumer:
    await issue(message)
    await consumer.commit()
# [/book]
