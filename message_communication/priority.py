# context: 
# [book]
WEIGHTS = {"counter": 3, "site": 1}

def round(queues):
    for class_, weight in WEIGHTS.items():
        yield from queues[class_].fetch(weight)

def effective_priority(message, now):
    return message.priority + (now - message.arrival).total_seconds() // 60
# [/book]
