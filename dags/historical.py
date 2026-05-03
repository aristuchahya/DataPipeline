from airflow.providers.standard.operators.bash import BashOperator
from datetime import datetime, timedelta

from airflow.sdk import DAG

with DAG(
    dag_id="stamet_historical",
    default_args={
        "depends_on_past": False,
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    },
    description="Scheduler for BMKG Stamet Historical",
    schedule="0 9 * * *",
    start_date=datetime(2021, 1, 1),
    catchup=False,
    tags=["aristu_airflow"],
) as dag:

    t1 = BashOperator(
        task_id="run_crawler_stamet_historical",
        bash_command="""
        cd /opt/airflow/dags &&
        uv sync &&
        uv run python bmkg/main.py --destination=kafka --output=test-aristu --bootstrap-servers=kafka:9092 crawler --mode=statemet --type=historical
        """,
    )