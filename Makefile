# Makefile for the Fake GKE Logs Generator Project

.PHONY: all clean generate load transform run-all

# Variables
# The GCP Project ID must be passed from the command line.
# Example: make run-all PROJECT_ID=your-gcp-project-id
ifndef PROJECT_ID
    $(error PROJECT_ID is not set. Please run with 'make run-all PROJECT_ID=<your-gcp-project-id>')
endif

# Default location for GCP services
LOCATION ?= US

# Dataform project directory relative to this Makefile
DATAFORM_DIR := ./dataform

# --- Main Targets ---

# Run the entire pipeline end-to-end
run-all: generate load transform
	@echo "✅ Pipeline finished successfully."

# --- Individual Steps ---

# 1. Generate fake data
generate:
	@echo "📦 Generating fake log data..."
	@python3 generate.py
	@echo "✔️ Data generation complete."

# 2. Load data into BigQuery
# This target depends on the data being generated first.
load: generate
	@echo "☁️  Loading data into BigQuery Original layer..."
	@chmod +x ./load_to_bq.sh
	@./load_to_bq.sh --project $(PROJECT_ID) --location $(LOCATION)
	@echo "✔️ Data loading complete."

# 3. Transform data using Dataform
transform:
	@echo "🔄 Transforming data with Dataform..."
	@echo "   - Compiling Dataform project..."
	@dataform compile --project-dir=$(DATAFORM_DIR)
	@echo "   - Running Dataform workflow..."
	@dataform run --project-dir=$(DATAFORM_DIR) --vars=PROJECT_ID=$(PROJECT_ID)
	@echo "✔️ Data transformation complete."

# --- Utility Targets ---

# Clean up generated data
clean:
	@echo "🧹 Cleaning up generated data..."
	@rm -rf data/*.jsonl
	@echo "✔️ Cleanup complete."

# Help message
help:
	@echo "Usage:"
	@echo "  make run-all PROJECT_ID=<your-gcp-project-id>  - Run the full data pipeline."
	@echo "  make generate                                  - Generate fake log files."
	@echo "  make load PROJECT_ID=<your-gcp-project-id>     - Load generated data into BigQuery."
	@echo "  make transform PROJECT_ID=<your-gcp-project-id>- Run Dataform transformations."
	@echo "  make clean                                     - Remove generated data files."
