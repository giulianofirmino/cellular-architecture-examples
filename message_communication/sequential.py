# context: consumer, issue, showtime_events, map
# [book]
for message in consumer:
    issue(message)

seen = set()
for event in reversed(showtime_events):
    if event.seat not in seen:
        seen.add(event.seat); map[event.seat] = event.status
# [/book]
