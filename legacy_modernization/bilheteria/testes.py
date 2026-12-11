"""python -m legacy_modernization.bilheteria.testes"""
from legacy_modernization.bilheteria.bfmf_rotas import sinal_da_rota
from legacy_modernization.bilheteria.sagas import CANCELAMENTO, VENDA
from legacy_modernization.bilheteria.vas import ConsultaDeVendas, OcupacaoDeSessoes


def main() -> None:
    assert sinal_da_rota("POST", "/v1/vendas", {"sessaoId": "s1"}, "c1")["type"] == "CriarCompra"
    assert VENDA.proximo("CompraCriada") == "AprovarPagamento"
    assert VENDA.proximo("CompraConcluida") is None
    assert VENDA.compensacoes["PagamentoRecusado"] == ["LiberarAssentos", "CancelarCompra"]
    assert CANCELAMENTO.proximo("PagamentoEstornado") == "LiberarAssentos"
    ocupacao, vendas = OcupacaoDeSessoes(), ConsultaDeVendas()
    ocupacao.ao_receber("AssentosReservados", {"sessaoId": "s1", "assentos": ["F7", "F8"]})
    ocupacao.ao_receber("AssentosLiberados", {"sessaoId": "s1", "assentos": ["F8"]})
    assert ocupacao.ocupados["s1"] == {"F7"}            # um assento não é vendido duas vezes
    vendas.ao_receber("CompraConcluida", {"compraId": "v1"})
    assert vendas.vendas["v1"]["situacao"] == "concluida"
    print("bilheteria: ok")


if __name__ == "__main__":
    main()
