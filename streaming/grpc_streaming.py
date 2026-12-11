"""gRPC: os quatro tipos de chamada, do Unary ao Bidirectional Streaming."""
from __future__ import annotations

from comum.pendente import pendente

try:
    import grpc
    from streaming_pb2 import MapaAssentos, Ocupacao, Resumo, SessaoId
    from streaming_pb2_grpc import SessoesServicer, SessoesStub
except ImportError:                                          # gere os stubs a partir de proto/streaming.proto
    grpc = pendente("grpc", "pip install grpcio")
    MapaAssentos = Ocupacao = Resumo = SessaoId = SessoesStub = pendente("pb2", "gere os stubs")
    SessoesServicer = object

sessoes = pendente("sessoes", "modelo de leitura das sessões: ocupacao(id) e mudancas(id)")
catracas = pendente("catracas", "caso de uso que valida um ingresso na catraca")
assentos = pendente("assentos", "caso de uso que segura e libera assentos")


# [livro:st_grpc_servidor]
class Sessoes(SessoesServicer):
    async def AcompanharOcupacao(self, pedido, context):             # Server Streaming: uma pergunta, várias respostas
        async for o in sessoes.mudancas(pedido.id):
            yield Ocupacao(sessao_id=pedido.id, livres=o["livres"], ocupados=o["ocupados"])

    async def EnviarLeituras(self, leituras, context):               # Client Streaming: várias mensagens, uma resposta
        validos = recusados = 0
        async for leitura in leituras:
            if await catracas.validar(leitura.ingresso, leitura.catraca):
                validos += 1
            else:
                recusados += 1
        return Resumo(validos=validos, recusados=recusados)

    async def EscolherAssentos(self, escolhas, context):             # Bidirectional: os dois lados falam à vontade
        async for e in escolhas:
            ocupados = await (assentos.segurar if e.segurar else assentos.liberar)(e.sessao_id, e.assento)
            yield MapaAssentos(sessao_id=e.sessao_id, ocupados=ocupados)
# [/livro:st_grpc_servidor]


# [livro:st_grpc_cliente]
async def painel_da_sessao(stub: SessoesStub, sessao_id: str) -> None:   # no painel da gerência do cinema
    async for o in stub.AcompanharOcupacao(SessaoId(id=sessao_id)):     # cada mudança chega pela mesma chamada
        print(f"{sessao_id}: {o.ocupados} ocupados, {o.livres} livres")


async def enviar_leituras(stub: SessoesStub, leituras) -> Resumo:        # na catraca, ao fim de cada lote
    return await stub.EnviarLeituras(leituras)                           # leituras: um iterador assíncrono
# [/livro:st_grpc_cliente]
