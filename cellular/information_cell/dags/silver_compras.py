"""Pipeline: dags/silver_compras.py (Airflow), fora da célula."""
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

# [livro:269]
# pipeline: dags/silver_compras.py (Airflow)
with DAG("silver_compras", schedule="*/10 * * * *", start_date=datetime(2026, 1, 1), catchup=False):
    etl = BashOperator(task_id="etl", bash_command="dbt run --select silver")
# [/livro:269]
