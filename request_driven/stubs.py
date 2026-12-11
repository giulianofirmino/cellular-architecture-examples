"""Stubs gRPC gerados de proto/nosso_cinema.proto (make stubs) e a conexão com cada serviço.

Sem os stubs gerados, os nomes existem como pendentes, para que os adaptadores importem e
compilem; ao serem usados, avisam que falta gerar os stubs.
"""
import os

from comum.pendente import pendente

try:
    import grpc
    from nosso_cinema_pb2 import (AprovarPagamentoRequest, BuscarSessaoRequest, CompraReply, CriarCompraRequest,  # noqa: F401
                                  EmitirIngressosReply, EmitirIngressosRequest, ListarSessoesReply,
                                  ListarSessoesRequest, PagamentoReply, Sessao)
    from nosso_cinema_pb2_grpc import (CarrinhoStub, ComprasServicer, ComprasStub, EmissaoServicer,  # noqa: F401
                                       EmissaoStub, GestaoFilmesServicer, GestaoFilmesStub, SessoesStub)
except ImportError:
    grpc = pendente("grpc", "pip install grpcio")
    _g = "gere os stubs: python -m grpc_tools.protoc (ver proto/nosso_cinema.proto)"
    AprovarPagamentoRequest = BuscarSessaoRequest = CompraReply = EmitirIngressosReply = pendente("pb2", _g)
    CriarCompraRequest = pendente("pb2", _g)
    EmitirIngressosRequest = ListarSessoesReply = ListarSessoesRequest = PagamentoReply = Sessao = pendente("pb2", _g)
    CarrinhoStub = ComprasStub = EmissaoStub = GestaoFilmesStub = SessoesStub = pendente("pb2_grpc", _g)
    ComprasServicer = EmissaoServicer = GestaoFilmesServicer = object

ENDERECOS = {
    "gestao_filmes": os.environ.get("GESTAO_DE_FILMES_GRPC", "gestao-filmes:50051"),
    "compras": os.environ.get("COMPRA_DE_INGRESSOS_GRPC", "compra-ingressos:50051"),
    "carrinho": os.environ.get("CARRINHO_DE_COMPRAS_GRPC", "carrinho-compras:50051"),
    "emissao": os.environ.get("EMISSAO_DE_INGRESSOS_GRPC", "emissao-ingressos:50051"),
    "sessoes": os.environ.get("SESSOES_GRPC", "gestao-filmes:50051"),
}


def canal(servico: str):
    return grpc.aio.insecure_channel(ENDERECOS[servico])
