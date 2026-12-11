"""A DAG da própria célula: o ETL interno e a verificação do contrato."""
from datetime import datetime

try:
    from airflow import DAG
    from airflow.operators.bash import BashOperator
except ImportError:                                    # pip install apache-airflow: aqui, só a forma da DAG
    from contextlib import nullcontext

    def DAG(*args, **kwargs):                          # noqa: N802
        return nullcontext()

    class BashOperator:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def __rshift__(self, outro):
            return outro

# [livro:271]
# célula Vendas por Sessão: dags/vendas_sessao.py (Airflow)
with DAG("vendas_sessao", schedule="*/15 * * * *", start_date=datetime(2026, 1, 1), catchup=False):
    etl = BashOperator(task_id="etl", bash_command="dbt run --select vendas_sessao")
    contrato = BashOperator(task_id="contrato",
                            bash_command="datacontract test contratos/vendas_sessao.odcs.yaml --server producao")
    etl >> contrato
# [/livro:271]
