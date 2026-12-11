"""venda-bilheteria-bfmf: cada rota da tela vira um sinal; o BFMF não chama os contextos."""

ROTAS = {
    ("GET", "/v1/sessoes/{id}/assentos"): ("command", "ConsultarAssentosLivres"),   # BLTM02
    ("POST", "/v1/sessoes/{id}/reservas"): ("command", "ReservarAssentos"),
    ("POST", "/v1/vendas"): ("command", "CriarCompra"),                             # BLTM03
    ("GET", "/v1/vendas/{id}"): ("command", "ConsultarSituacaoCompra"),
    ("GET", "/v1/vendas/{id}/pagamento"): ("command", "ConsultarSituacaoPagamento"),
    ("GET", "/v1/vendas/{id}/ingressos"): ("command", "ConsultarIngressos"),
    ("POST", "/v1/vendas/{id}/cancelamento"): ("command", "CancelarCompra"),        # BLTM05
}
# o pagamento e a emissão não têm rota de comando: quem os pede é a Compra de Ingressos


def sinal_da_rota(metodo: str, rota: str, dados: dict, correlationid: str) -> dict:
    kind, tipo = ROTAS[(metodo, rota)]
    return {"kind": kind, "type": tipo, "data": dados, "correlationid": correlationid}
