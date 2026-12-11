"""Routing: trecho do livro, ilustrativo."""
# contexto: js, mensagem, sessao
# [livro]
await js.add_stream(name="compra-ingressos", subjects=["compra-ingressos.>"])

sala = sessao.sala                                   # contexto.cidade.cinema.formato
await js.publish(f"compra-ingressos.{sala.cidade}.{sala.cinema}.{sala.formato}", mensagem)

await js.subscribe("compra-ingressos.sao-paulo.*.*", durable="ocupacao-sao-paulo")        # uma cidade
await js.subscribe("compra-ingressos.sao-paulo.paulista.*", durable="cinema-paulista")    # um cinema
await js.subscribe("compra-ingressos.*.*.imax", durable="salas-imax")                     # um formato, em qualquer cidade
await js.subscribe("compra-ingressos.>", durable="data-lake")                             # tudo
# [/livro]
