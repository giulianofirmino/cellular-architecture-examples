"""Uma ferramenta de dados: o analista consulta o produto pelo Trino, num notebook."""
import pandas as pd

try:                                                   # pip install trino
    from trino.auth import OAuth2Authentication
    from trino.dbapi import connect
except ImportError:
    from comum.pendente import pendente
    OAuth2Authentication = connect = pendente("trino", "pip install trino")

# [livro:276]
trino = connect(host="trino.nossocinema.internal", port=443, http_scheme="https", auth=OAuth2Authentication())
consulta = (
    "SELECT v.sessao_id, v.ingressos, v.faturamento, o.taxa_ocupacao "
    "FROM vendas_sessao.gold.vendas_sessao v "
    "JOIN ocupacao_salas.gold.ocupacao_sessao o ON o.sessao_id = v.sessao_id "   # produto de outra célula
    "ORDER BY v.faturamento DESC LIMIT 10")
vendas = pd.read_sql(consulta, trino)                                 # as dez sessões que mais faturaram
# [/livro:276]
