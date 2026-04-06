#!/bin/bash

set -e

# Default values
PROJECT_ID="resolve-ai-407701"
DATASET_ORIGINAL="gke_logs_original"
DATASET_SILVER="gke_logs_silver"
DATASET_GOLD="gke_logs_gold"
LOCATION="US"

# Parse command line arguments
while [[ "$#" -gt 0 ]]; do
    case $1 in
        --project) PROJECT_ID="$2"; shift ;;
        --original) DATASET_ORIGINAL="$2"; shift ;;
        --silver) DATASET_SILVER="$2"; shift ;;
        --gold) DATASET_GOLD="$2"; shift ;;
        --location) LOCATION="$2"; shift ;;
        *) echo "Unknown parameter passed: $1"; exit 1 ;;
    esac
    shift
done

if [[ -z "$PROJECT_ID" ]]; then
    echo "Error: --project is required."
    echo "Usage: ./load_to_bq.sh --project YOUR_PROJECT [--original gke_logs_original] [--silver gke_logs_silver] [--gold gke_logs_gold] [--location US]"
    exit 1
fi

echo "Using Project: $PROJECT_ID"
echo "Location: $LOCATION"
echo "Original Dataset: $DATASET_ORIGINAL"
echo "Silver Dataset: $DATASET_SILVER"
echo "Gold Dataset: $DATASET_GOLD"


# Create the datasets
echo "Creating datasets if they don't exist..."
bq --location=$LOCATION --project_id=$PROJECT_ID mk --dataset --description "Raw GKE Logs" $DATASET_ORIGINAL || echo "Dataset $DATASET_ORIGINAL already exists."
bq --location=$LOCATION --project_id=$PROJECT_ID mk --dataset --description "Processed GKE Logs for Analytics" $DATASET_SILVER || echo "Dataset $DATASET_SILVER already exists."
bq --location=$LOCATION --project_id=$PROJECT_ID mk --dataset --description "Aggregated GKE Logs for SRE Reporting" $DATASET_GOLD || echo "Dataset $DATASET_GOLD already exists."


# Get a list of tables from the filenames in the schemas directory
TABLES=$(ls schemas | sed -e 's/\.json$//')

# Create tables and load data into the original dataset
for table in $TABLES; do
    TABLE_ID="$PROJECT_ID:$DATASET_ORIGINAL.$table"
    SCHEMA_FILE="schemas/$table.json"
    DATA_FILE="data/$table.jsonl"

    if [[ ! -f "$SCHEMA_FILE" ]]; then
        echo "Warning: Schema file $SCHEMA_FILE not found. Skipping table $table."
        continue
    fi
    
    if [[ ! -f "$DATA_FILE" ]]; then
        echo "Warning: Data file $DATA_FILE not found. Skipping table $table."
        continue
    fi

    echo "Creating table $TABLE_ID..."
    bq --project_id=$PROJECT_ID mk --table --time_partitioning_field timestamp --time_partitioning_type DAY --description "Fake $table logs" "$TABLE_ID" "$SCHEMA_FILE" || echo "Table $TABLE_ID already exists."

    echo "Loading data into $TABLE_ID from $DATA_FILE..."
    bq --project_id=$PROJECT_ID load --source_format=NEWLINE_DELIMITED_JSON --autodetect=false "$TABLE_ID" "$DATA_FILE"
done

echo "All tables loaded successfully into $DATASET_ORIGINAL."
echo "You can now set up your Dataform project to transform this data."
echo "Example query on raw data:"
echo "bq query --project_id=$PROJECT_ID --use_legacy_sql=false 'SELECT severity, COUNT(*) FROM $DATASET_ORIGINAL.stdout GROUP BY 1'"

