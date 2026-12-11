"""Interações com as Information Cells: quem consome um produto de dados lê pelo contrato, no Trino."""


class PainelDeVendas:
    """Entrega → Dados: o BFF do painel de gestão."""

    def __init__(self, trino):
        self.trino = trino

    # [livro:277]
    async def vendas(self):
        return await self.trino.consultar(
            "SELECT sessao_id, ingressos, faturamento FROM vendas_sessao.gold.vendas_sessao")
    # [/livro:277]


def treinar_previsao_de_demanda(pd, trino, modelo, features):
    # [livro:278]
    # Inteligência → Dados: treino da Previsão de Demanda
    historico = pd.read_sql("SELECT sessao_id, ingressos FROM vendas_sessao.gold.vendas_sessao", trino)
    modelo.fit(features(historico), historico["ingressos"])
    # [/livro:278]
