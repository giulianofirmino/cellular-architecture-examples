# context: customer
# [book]
customer.create_subscription_to_stream(group_name="ticket-issuance", stream_name="$ce-purchase",
                                      consumer_strategy="RoundRobin")
# [/book]
