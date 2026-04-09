from __future__ import annotations

import pendulum
from airflow.models.dag import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from report_generator import create_sre_report

with DAG(
    dag_id="dag_weekly_sre_report",
    schedule="@weekly",
    start_date=pendulum.datetime(2023, 1, 1, tz="UTC"),
    catchup=False,
    doc_md="""# Relatório Semanal de SRE""",
    tags=["sre", "reporting", "dataform"],
) as dag:
    generate_data = BashOperator(
        task_id="generate_weekly_data",
        bash_command=(
            "python generate.py "
            "--start-date {{ data_interval_start.to_date_string() }} "
            "--end-date {{ data_interval_end.to_date_string() }}"
        ),
    )
    load_to_bronze = BashOperator(
        task_id="load_data_to_bronze",
        bash_command="bash load_to_bq.sh",
    )
    run_dataform = BashOperator(
        task_id="run_dataform_silver_and_gold",
        bash_command="cd dataform && dataform run --full-refresh",
    )
    generate_report = PythonOperator(
        task_id="generate_html_report",
        python_callable=create_sre_report,
        op_kwargs={
            "gcp_conn_id": "gcp_conn",
            "project_id": "resolve-ai-407701",
            "start_date": "{{ data_interval_start.to_iso8601_string() }}",
            "end_date": "{{ data_interval_end.to_iso8601_string() }}",
        },
    )
    generate_data >> load_to_bronze >> run_dataform >> generate_report
