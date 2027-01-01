# context: event, json, producer
# [book]
await producer.send_and_wait("ticket-purchase.outbound", key=event["data"]["purchaseId"].encode(),
                              value=json.dumps(event).encode())
# [/book]
