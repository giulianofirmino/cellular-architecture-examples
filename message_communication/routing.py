# context: js, message, showtime
# [book]
await js.add_stream(name="ticket-purchase", subjects=["ticket-purchase.>"])

screen = showtime.screen
await js.publish(f"ticket-purchase.{screen.city}.{screen.cinema}.{screen.format}", message)

await js.subscribe("ticket-purchase.sao-paulo.*.*", durable="occupancy-sao-paulo")
await js.subscribe("ticket-purchase.sao-paulo.paulista.*", durable="paulista-cinema")
await js.subscribe("ticket-purchase.*.*.imax", durable="screens-imax")
await js.subscribe("ticket-purchase.>", durable="data-lake")
# [/book]
