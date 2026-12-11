"""Round Robin: trecho do livro, ilustrativo."""
# contexto: cliente
# [livro]
cliente.create_subscription_to_stream(group_name="emissao-ingressos", stream_name="$ce-compra",
                                      consumer_strategy="RoundRobin")
# [/livro]
