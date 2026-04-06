# fake-gke-logs/distributions.py

"""
This file contains the distributions and weights for generating fake GKE logs.
The data is based on the EDA of the real pr-pro-trade-credit.pr_pro_trade_credit_gke_logs dataset.
"""

TABLE_TARGETS = {
    "stdout": 10000,
    "stderr": 5000,
    "cloudaudit_googleapis_com_activity": 5000,
    "container_runtime": 1000,
    "events": 2000,
    "kubelet": 1000,
    "node_problem_detector": 500,
    "GCEGuestAgent": 300,
    "OSConfigAgent": 300,
    "export_errors": 200,
    "container_googleapis_com_cluster_autoscaler_visibility": 500,
    "kube_node_configuration": 100,
    "kube_node_installation": 100,
    "container_googleapis_com_notifications": 50,
    "kubelet_monitor": 50,
    "google_metadata_script_runner": 50,
    "docker": 100,
    "diagnostic_log": 50,
    "kube_container_runtime_monitor": 30,
    "maintenance_googleapis_com_maintenance_events": 30,
    "monitoring_googleapis_com_ViolationOpenEventv1": 10,
}

# Infrastructure Topology
CLUSTERS = {
    "ptc-us-ce1-gke-1": 0.79,
    "ptc-us-ea1-gke-1": 0.16,
    "ptc-us-ea4-gke-1": 0.05,
}

NAMESPACES = [
    "pec2-prod", "pec2-beta", "otb-live", "hd-outbound-prod",
    "pic-agnt-srch-prod", "bectran-receive-prod", "ptc-loc-service-prod",
    "gmp-public", "kube-system", "sre", "rundeck", "wiz",
    "pec2-batch-beta", "pec2-batch-prod"
]

# Container distribution with payload type
CONTAINERS = {
    "ptc-invoice-receiver": {"namespace": "hd-outbound-prod", "p": 0.31, "payload": "json"},
    "pic-search-chatbot": {"namespace": "pic-agnt-srch-prod", "p": 0.127, "payload": "text"},
    "pic-agentic-search": {"namespace": "pic-agnt-srch-prod", "p": 0.118, "payload": "text"},
    "pec-orchestrator": {"namespace": "pec2-prod", "p": 0.094, "payload": "json"},
    "opentobuy": {"namespace": "otb-live", "p": 0.063, "payload": "json"},
    "ptc-payment-receiver": {"namespace": "hd-outbound-prod", "p": 0.062, "payload": "json"},
    "ptc-loc-service": {"namespace": "ptc-loc-service-prod", "p": 0.034, "payload": "json"},
    "alloydb-auth-proxy": {"namespace": "various", "p": 0.05, "payload": "text"},
    "install-cni": {"namespace": "kube-system", "p": 0.04, "payload": "text"},
    "kube-prometheus-stack": {"namespace": "gmp-public", "p": 0.03, "payload": "text"},
    "wiz-sensor": {"namespace": "wiz", "p": 0.02, "payload": "json"},
    "ptc-customer-handler": {"namespace": "hd-outbound-prod", "p": 0.01, "payload": "json"},
    "ptc-claims-payments-handler": {"namespace": "hd-outbound-prod", "p": 0.01, "payload": "json"},
    "pecdebezium": {"namespace": "pec2-batch-prod", "p": 0.01, "payload": "json"},
    "rundeck-runner": {"namespace": "rundeck", "p": 0.01, "payload": "json"},
    # Add some kube-system containers
    "kube-proxy": {"namespace": "kube-system", "p": 0.01, "payload": "text"},
    "gke-metrics-agent": {"namespace": "kube-system", "p": 0.01, "payload": "text"},
}

SEVERITY_DISTRIBUTION = {
    "INFO": 0.906,
    "WARNING": 0.059,
    "ERROR": 0.018,
    "DEBUG": 0.017,
}

# Payload Patterns
PAYLOAD_TYPE_DISTRIBUTION = {
    "jsonPayload": 0.93,
    "textPayload": 0.07,
}

TEXT_PAYLOAD_PATTERNS = {
    "pic-search-chatbot": '[{timestamp}] "GET /health" "kube-probe/1.33"',
    "pic-agentic-search": 'INFO:     {ip}:{port} - "GET /docs HTTP/1.1" 200 OK',
    "alloydb-auth-proxy": "Successfully connected to instance...",
    "install-cni": "CNI plugin version {version} installed on {node}",
    "kube-prometheus-stack": 'level=info ts={timestamp} caller=main.go:652 msg="Starting Prometheus" version="(version=2.33.5, branch=HEAD, revision=d53513b41813459403f28352695f3697b489a52d)"',
}

JSON_PAYLOAD_PATTERNS = {
    "ptc-invoice-receiver": {"message": "Processing invoice...", "invoice_id": "{uuid}"},
    "pec-orchestrator": {
        "event_name": "ApiRequest",
        "response_status": "{status_code}",
        "pec_orch_request_id": "{uuid}",
        "request_method": "{http_method}",
        "api_name": "customers",
        "source_system": "some-source",
        "error_code": None,
    },
    "opentobuy": {"message": "User {user_id} requested item {item_id}", "user_id": "{uuid}", "item_id": "{uuid}"},
    "ptc-loc-service": {
        "request_method": "{http_method}",
        "path": "/v1/locations",
        "status": 200,
        "latency": "0.123s",
        "go_version": "go1.21.5",
    },
    "wiz-sensor": {
        "message": "Wiz sensor telemetry",
        "fields": {
            "deep": {
                "sub-tree": "value"
            }
        }
    }
}

# Temporal Patterns
WEEKDAY_MULTIPLIER = 1.0
WEEKEND_MULTIPLIER = 0.5
BUSINESS_HOUR_MULTIPLIER = 1.5
OFF_HOUR_MULTIPLIER = 0.8

# Audit Log Patterns
AUDIT_LOG_SERVICES = [
    "bigquery.googleapis.com",
    "storage.googleapis.com",
    "iam.googleapis.com",
]
AUDIT_LOG_METHODS = {
    "bigquery.googleapis.com": [
        "jobservice.jobcompleted",
        "tableservice.get",
        "tableservice.list",
    ],
    "storage.googleapis.com": [
        "storage.objects.create",
        "storage.objects.get",
        "storage.objects.delete",
    ],
    "iam.googleapis.com": [
        "serviceaccounts.get",
        "serviceaccounts.create",
    ]
}
AUDIT_LOG_PRINCIPALS = [
    "user1@example.com",
    "user2@example.com",
    "service-account@project.iam.gserviceaccount.com"
]

# K8s Event Patterns
K8S_EVENT_REASONS = ["Scheduled", "Pulled", "Created", "Started", "Killing"]
K8S_EVENT_KINDS = ["Pod", "Node", "ReplicaSet"]
