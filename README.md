# Production-Ready Fake GKE Logs Pipeline

This project generates a realistic synthetic dataset of GKE logs and provides a production-ready framework for orchestrating its ingestion and transformation using a multi-layered BigQuery architecture.

## Architecture Overview

- **Orchestration**:
    - **Makefile**: For simple, end-to-end local runs.
    - **Apache Airflow**: For robust, production-grade scheduling, retries, and monitoring (via Docker Compose).
- **Data Platform**:
    - **BigQuery**: A 3-layer medallion architecture is used for storing the data.
        - `gke_logs_original` (Bronze): Raw, unprocessed logs.
        - `gke_logs_silver` (Silver): Cleaned and parsed logs for analytics.
        - `gke_logs_gold` (Gold): Aggregated data for SRE reporting.
    - **Dataform**: Manages the SQL-based transformation logic between the BigQuery layers.

---

## 1. Prerequisites

- **Docker & Docker Compose**: For running the Airflow environment.
- **Google Cloud SDK**: The `gcloud` CLI must be installed and authenticated (`gcloud auth application-default login`).
- **Dataform CLI**: Required for the `make` workflow (`npm install -g @dataform/cli`).
- **A GCP Project**: With the BigQuery and Dataform APIs enabled.
- **A Dataform Repository**: You must create a repository in the Dataform UI in your GCP project.

---

## 2. Quickstart & Configuration

1.  **Clone the Repository**:
    ```bash
    # git clone ...
    # cd fake-gke-logs
    ```

2.  **Configure Environment**:
    - Edit the `.env` file and set your `GCP_PROJECT_ID`.
    - Find your user ID and group ID by running `id -u` and `id -g` and set `AIRFLOW_UID` and `AIRFLOW_GID` in the `.env` file to match. This prevents permission errors with Docker.

3.  **Configure Dataform**:
    - Edit `dataform/dataform.json` and set `"defaultDatabase"` to your `GCP_PROJECT_ID`.
    - Note the **Region** and **Repository ID** from the Dataform UI.

4.  **Configure Airflow Variables (for Docker)**:
    - Edit the `docker-compose.yml` file.
    - Under `x-airflow-common.environment`, update the following variables with your Dataform details:
        - `AIRFLOW_VAR_DATAFORM_REPOSITORY_ID`: Your Dataform repository ID.
        - `AIRFLOW_VAR_DATAFORM_REGION`: The region of your Dataform repository (e.g., `us-central1`).

---

## 3. How to Run the Pipeline

You have two options for running the end-to-end pipeline.

### Option A: Local Orchestration with Make

This is the simplest way to run the entire pipeline from your local command line. It's great for testing and development.

```bash
# Make sure to pass your GCP_PROJECT_ID
make run-all PROJECT_ID=<your-gcp-project-id>
```

**What it does:**
1.  `make generate`: Runs `generate.py` to create the log files in `data/`.
2.  `make load`: Runs `load_to_bq.sh` to create the BigQuery datasets and upload the raw data.
3.  `make transform`: Runs `dataform compile` and `dataform run` to execute the silver and gold transformations.

### Option B: Production Orchestration with Airflow

This method uses Docker Compose to spin up a local Airflow environment that mimics a production setup (like Cloud Composer).

1.  **Initialize Airflow**:
    - This command builds the services, initializes the database, and creates a default `admin` user.
    ```bash
    docker-compose up airflow-init
    ```

2.  **Start all Airflow services**:
    ```bash
    docker-compose up
    ```

3.  **Access the Airflow UI**:
    - Go to `http://localhost:8080` in your browser.
    - Log in with username `admin` and password `admin`.

4.  **Run the DAG**:
    - In the Airflow UI, find the `gke_logs_pipeline` DAG.
    - Un-pause the DAG and trigger a new run manually.
    - You can watch as the tasks for generating, loading, and transforming the data are executed in sequence.

---
## Project Structure

- **`Makefile`**: Orchestrates local runs.
- **`docker-compose.yml`**: Defines the local Airflow environment.
- **`.env`**: Configuration for GCP Project and Airflow user.
- **`airflow/`**: Contains the Airflow DAGs.
- **`generate.py` & `distributions.py`**: Generate the raw fake data.
- **`load_to_bq.sh`**: Prepares the BigQuery environment.
- **`dataform/`**: Contains the Dataform project for data transformation.
- **`schemas/`**: Contains the BigQuery table schemas for the raw data.

