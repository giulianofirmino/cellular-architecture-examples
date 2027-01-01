# context: on_receive, customer
# [book]
consumer = await customer.subscribe("ticket-purchase.outbound", on_receive, initial_credit=2)
# [/book]
