"""A topologia que a aplicação ainda conhece: trecho do livro, ilustrativo."""
# contexto: Router
# [livro]
TOPOLOGIA += [
    Router("compra-criada-para-fraudes", origem="compra-ingressos.outbound",
           rotas={"CompraCriada": "deteccao-fraudes.inbound"}),          # novo interessado, novo padrão
]
# [/livro]
