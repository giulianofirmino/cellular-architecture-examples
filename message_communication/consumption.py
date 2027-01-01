# context: RetentionPolicy, js
# [book]
await js.add_stream(name="ticket-issuance", subjects=["ticket-issuance.>"],
                    retention=RetentionPolicy.WORK_QUEUE)
# [/book]
