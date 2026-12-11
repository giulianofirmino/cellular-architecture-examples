"""O caminho espalhado pelos padrões: trecho do livro, ilustrativo."""
# contexto: Router, Translator
# [livro]
# topologia.py: versionada junto com os padrões
TOPOLOGIA = [
    Translator("compra-confirmada-para-emissao", origem="compra-ingressos.outbound",
               tipo="CompraConfirmada", gera="EmitirIngressos", destino="comandos.roteamento"),
    Router("roteador-comandos", origem="comandos.roteamento",
           rotas={"EmitirIngressos": "emissao-ingressos.inbound"}),
]
# [/livro]
