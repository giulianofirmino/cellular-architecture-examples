# context: on_receive, queue
# [book]
await queue.consume(on_receive, arguments={"x-priority": 10})
await queue.consume(on_receive, arguments={"x-priority": 1})
# [/book]
