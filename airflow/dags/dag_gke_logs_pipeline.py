from __future__ import annotations

import pendulum
import json

from airflow.models.dag import DAG
from airflow.providers.standard.operators.bash import BashOperator  # <-- Importação corrigida
from airflow.operators.python import PythonOperator                 # <-- Novo import
from airflow.hooks.base import BaseHook                             # <-- Novo import
from airflow.providers.google.cloud.operators.dataform import (
    DataformCreateCompilationResultOperator,
    DataformCreateWorkflowInvocationOperator,
)
from airflow.models.variable import Variable

# --- Variables ---
GCP_PROJECT_ID = "resolve-ai-407701"
GCP_LOCATION = Variable.get("GCP_LOCATION", "US")
DATAFORM_REPOSITORY_ID = Variable.get("DATAFORM_REPOSITORY_ID", "pager_duty")
DATAFORM_REGION = Variable.get("DATAFORM_REGION", "northamerica-northeast1") 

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

# --- Função Auxiliar ---
def _setup_gcp_credentials():
    """
    Extrai o JSON da Service Account salvo na interface do Airflow (google_cloud_default)
    e cria um arquivo temporário para o comando `bq` usar de forma segura.
    """
    conn = BaseHook.get_connection("google_cloud_default")
    extra = conn.extra_dejson
    
    key_dict = extra.get("keyfile_dict")
    if not key_dict:
        raise ValueError("Credenciais não encontradas. Verifique a conexão 'google_cloud_default' na UI do Airflow.")
        
    # Salva no disco temporário do container
    with open("/tmp/gcp_key.json", "w") as f:
        json.dump(key_dict, f)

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
    generate_data = BashOperator(
        task_id="generate_fake_data",
        bash_command="python3 generate.py",
        cwd="/opt/airflow/project",
        doc_md="Executes the Python script to generate raw .jsonl log files.",
    )

    # Task 2 (Nova): Prepara as credenciais extraindo da UI do Airflow
    setup_credentials = PythonOperator(
        task_id="setup_gcp_credentials",
        python_callable=_setup_gcp_credentials,
        doc_md="Extracts GCP credentials from Airflow connection and saves them to a temp file for the BQ CLI.",
    )

    # Task 3: Load data into BigQuery's 'original' layer
    load_raw_data_to_bq = BashOperator(
        task_id="load_raw_data_to_bq",
        # Adicionamos o comando "gcloud auth activate-service-account" e um "&&" antes do seu script
        bash_command=f"gcloud auth activate-service-account --key-file=/tmp/gcp_key.json && ./load_to_bq.sh --project {GCP_PROJECT_ID} --location {GCP_LOCATION}",
        cwd="/opt/airflow/project",
        doc_md="Runs the shell script to create BQ datasets and load data into the 'original' layer.",
        env={
            "CLOUDSDK_CONFIG": "/tmp/.config/gcloud", # Mantemos apenas a permissão de cache do gcloud
        },
    )

    # Task 4: Compile the Dataform project
    create_compilation_result = DataformCreateCompilationResultOperator(
        task_id="create_dataform_compilation",
        project_id=GCP_PROJECT_ID,
        region=DATAFORM_REGION,
        repository_id=DATAFORM_REPOSITORY_ID,
        compilation_result={
            "git_commitish": "main", 
        },
        doc_md="Compiles the Dataform repository code to create a runnable workflow.",
    )

    # Task 5: Run the compiled Dataform workflow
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
    generate_data >> setup_credentials >> load_raw_data_to_bq >> create_compilation_result >> run_dataform_workflow