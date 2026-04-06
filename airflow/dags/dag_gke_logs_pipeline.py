# /airflow/dags/dag_gke_logs_pipeline.py

from __future__ import annotations

import pendulum

from airflow.models.dag import DAG
from airflow.operators.bash import BashOperator
from airflow.providers.google.cloud.operators.dataform import (
    DataformCreateCompilationResultOperator,
    DataformCreateWorkflowInvocationOperator,
)
from airflow.models.variable import Variable

# --- Variables ---
# These are set in the docker-compose.yml file and loaded as Airflow Variables
GCP_PROJECT_ID = Variable.get("GCP_PROJECT", "your-gcp-project-id")
GCP_LOCATION = Variable.get("GCP_LOCATION", "US")
DATAFORM_REPOSITORY_ID = Variable.get("DATAFORM_REPOSITORY_ID", "your-dataform-repo-id")
DATAFORM_REGION = Variable.get("DATAFORM_REGION", "us-central1") # The region of your Dataform repo

# --- Default Arguments ---
default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": pendulum.duration(minutes=5),
    "gcp_conn_id": "google_cloud_default",
}

# --- DAG Definition ---
with DAG(
    dag_id="gke_logs_pipeline",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    catchup=False,
    schedule="@daily",
    tags=["gke", "data-engineering", "sre"],
    default_args=default_args,
    description="End-to-end pipeline for generating, loading, and transforming GKE logs.",
) as dag:
    # Task 1: Generate fake data
    # The project directory is mounted at /opt/airflow/project in the container
    generate_data = BashOperator(
        task_id="generate_fake_data",
        bash_command="python3 generate.py",
        cwd="/opt/airflow/project",
        doc_md="Executes the Python script to generate raw .jsonl log files.",
    )

    # Task 2: Load data into BigQuery's 'original' layer
    load_raw_data_to_bq = BashOperator(
        task_id="load_raw_data_to_bq",
        bash_command=f"./load_to_bq.sh --project {GCP_PROJECT_ID} --location {GCP_LOCATION}",
        cwd="/opt/airflow/project",
        doc_md="Runs the shell script to create BQ datasets and load data into the 'original' layer.",
    )

    # Task 3: Compile the Dataform project
    create_compilation_result = DataformCreateCompilationResultOperator(
        task_id="create_dataform_compilation",
        project_id=GCP_PROJECT_ID,
        region=DATAFORM_REGION,
        repository_id=DATAFORM_REPOSITORY_ID,
        compilation_result={
            "git_commitish": "main", # Assumes you are running from the main branch
        },
        doc_md="Compiles the Dataform repository code to create a runnable workflow.",
    )

    # Task 4: Run the compiled Dataform workflow
    run_dataform_workflow = DataformCreateWorkflowInvocationOperator(
        task_id="run_dataform_workflow",
        project_id=GCP_PROJECT_ID,
        region=DATAFORM_REGION,
        repository_id=DATAFORM_REPOSITORY_ID,
        workflow_invocation={
            "compilation_result": "{{ task_instance.xcom_pull('create_dataform_compilation')['name'] }}",
        },
        doc_md="Invokes the compiled Dataform workflow to run the Silver and Gold transformations.",
    )

    # --- Task Dependencies ---
    generate_data >> load_raw_data_to_bq >> create_compilation_result >> run_dataform_workflow
