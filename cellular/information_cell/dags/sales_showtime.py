from datetime import datetime

try:
    from airflow import DAG
    from airflow.operators.bash import BashOperator
except ImportError:
    from contextlib import nullcontext

    def DAG(*args, **kwargs):                          # noqa: N802
        return nullcontext()

    class BashOperator:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def __rshift__(self, other):
            return other

# [book:271]
with DAG("sales_showtime", schedule="*/15 * * * *", start_date=datetime(2026, 1, 1), catchup=False):
    etl = BashOperator(task_id="etl", bash_command="dbt run --select sales_showtime")
    contract = BashOperator(task_id="contract",
                            bash_command="datacontract test contracts/sales_showtime.odcs.yaml --server production")
    etl >> contract
# [/book:271]
