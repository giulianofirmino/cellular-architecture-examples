"""Command Subscriber dos pagamentos: a ponte entre `carrinho-compras.inbound` e as operações gRPC do Carrinho.

Arquitetura híbrida: o Carrinho atende chamadas síncronas, e o subscriber, um processo à
parte, consome a caixa e chama o mesmo endpoint. A aplicação trata igual a chamada e a mensagem.

O subscriber só trata a chamada, como em Request-Driven: Retry nos erros temporários, Circuit
Breaker e idempotência pela chave do comando. Ele nunca publica na `carrinho-compras.inbound.dlq`: quem
publica a falha técnica de um comando é a própria aplicação, que sabe o que deu errado.
"""
from __future__ import annotations

from comum.resiliencia import CircuitBreaker, com_retry, temporario
from comum.web import json_loads


class ComandoDesconhecido(Exception):
    pass


# [livro:135]
def operacoes(carrinho):
    return {
        "AprovarPagamento":  carrinho.AprovarPagamento,            # operações gRPC da aplicação
        "EstornarPagamento": carrinho.EstornarPagamento,
    }


async def encaminhar(cmd: dict, carrinho, disjuntor: CircuitBreaker, para_request):
    if cmd["type"] not in operacoes(carrinho):
        raise ComandoDesconhecido(cmd["type"])                     # configuração: o comando fica na caixa
    chamar = lambda: operacoes(carrinho)[cmd["type"]](para_request(cmd),
                                                     metadata=[("x-correlation-id", cmd["correlationid"]),
                                                               ("idempotency-key", cmd["id"])])
    try:
        await disjuntor.chamar(chamar)                             # Retry dentro do Circuit Breaker
    except Exception as erro:
        if temporario(erro) or str(erro) == "circuito aberto":
            raise                                                  # o comando volta à caixa
        # os demais erros a aplicação já tratou: o técnico ela publicou na
        # carrinho-compras.inbound.dlq, e o de negócio ela respondeu a quem pediu
# [/livro:135]


async def executar(canal, carrinho, para_request):
    disjuntor = CircuitBreaker(lambda chamar: com_retry(chamar, tentativas=5),
                               volume_minimo=20, limite_de_falhas=0.5, reabrir_apos=30)
    fila = await canal.declare_queue("carrinho-compras.inbound", durable=True)
    async with fila.iterator() as mensagens:
        async for m in mensagens:
            async with m.process(requeue=True):                    # falha não tratada: a mensagem volta
                await encaminhar(json_loads(m.body), carrinho, disjuntor, para_request)
