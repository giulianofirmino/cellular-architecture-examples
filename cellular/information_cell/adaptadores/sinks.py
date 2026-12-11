"""Information Cell (Vendas por Sessão): os Sinks que trazem os eventos para a camada Bronze.

Uma célula de dados não tem casos de uso transacionais: o seu modelo são as camadas Bronze,
Silver e Gold e o contrato do produto. Os Sinks são os adaptadores de entrada de cada estilo.
"""
from comum.canais import consumir


def canal(bronze):
    # [livro:266]
    consumir("compra-ingressos.outbound", lambda e: bronze.gravar("compras", e))
    # [/livro:266]


def sinais(bronze, signals):
    # [livro:267]
    for tipo in ("CompraConfirmada", "CompraCancelada"):
        signals.on(tipo, lambda s: bronze.gravar("compras", s))
    # [/livro:267]
