import json
import random
import datetime
import uuid
import string
import argparse

from distributions import (
    TABLE_TARGETS, CLUSTERS, NAMESPACES, CONTAINERS, SEVERITY_DISTRIBUTION,
    TEXT_PAYLOAD_PATTERNS, JSON_PAYLOAD_PATTERNS, WEEKDAY_MULTIPLIER,
    WEEKEND_MULTIPLIER, BUSINESS_HOUR_MULTIPLIER, OFF_HOUR_MULTIPLIER,
    AUDIT_LOG_SERVICES, AUDIT_LOG_METHODS, AUDIT_LOG_PRINCIPALS,
    K8S_EVENT_REASONS, K8S_EVENT_KINDS
)

# ... (todas as funções auxiliares como weighted_choice, generate_stdout_stderr, etc. permanecem aqui) ...
def weighted_choice(choices):
    """Chooses from a dictionary of items with weights."""
    total = sum(choices.values())
    r = random.uniform(0, total)
    upto = 0
    for c, w in choices.items():
        if upto + w >= r:
            return c
        upto += w
    assert False, "Shouldn't get here"

def generate_timestamp(start_date, end_date):
    """Generates a random timestamp within a date range, biased by time of day/week."""
    time_delta = end_date - start_date
    random_seconds = random.randrange(int(time_delta.total_seconds()))
    ts = start_date + datetime.timedelta(seconds=random_seconds)

    # Apply temporal biases
    multiplier = 1.0
    if ts.weekday() >= 5:  # Saturday or Sunday
        multiplier *= WEEKEND_MULTIPLIER
    else:
        multiplier *= WEEKDAY_MULTIPLIER

    if 9 <= ts.hour <= 17:  # Business hours (approx)
        multiplier *= BUSINESS_HOUR_MULTIPLIER
    else:
        multiplier *= OFF_HOUR_MULTIPLIER

    # This is a simplification; a true generative model would be more complex.
    # We'll just use this to slightly skew the distribution.
    if random.random() > 1 / multiplier:
        return generate_timestamp(start_date, end_date) # Retry for a more likely timestamp

    return ts.isoformat() + "Z"

def generate_pod_name(container_name):
    """Generates a realistic-looking pod name."""
    return f"{container_name}-" + ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))

def generate_stdout_stderr(timestamp, severity, container_name, pod_name, cluster_name, namespace):
    """Generates a stdout or stderr log entry."""
    container_info = CONTAINERS[container_name]
    payload_type = container_info["payload"]

    entry = {
        "timestamp": timestamp,
        "severity": severity,
        "insertId": str(uuid.uuid4()),
        "resource": {
            "type": "k8s_container",
            "labels": {
                "project_id": "fake-project",
                "cluster_name": cluster_name,
                "namespace_name": namespace,
                "pod_name": pod_name,
                "container_name": container_name,
            }
        },
        "labels": {
            "k8s_pod_app": container_name,
            # ... other realistic labels
        },
    }

    if payload_type == "text":
        pattern = TEXT_PAYLOAD_PATTERNS.get(container_name, "Generic text payload")
        entry["textPayload"] = pattern.format(
            timestamp=timestamp, ip="1.2.3.4", port=12345, version="1.2.3", node="gke-node-1"
        )
    else: # json
        pattern = JSON_PAYLOAD_PATTERNS.get(container_name, {"message": "Generic json payload"})
        # A real implementation would have more sophisticated template substitution
        json_payload = pattern.copy()
        json_payload['uuid'] = str(uuid.uuid4())
        json_payload['status_code'] = random.choice([200, 201, 400, 404, 500])
        json_payload['http_method'] = random.choice(["GET", "POST", "PUT", "DELETE"])
        json_payload['user_id'] = str(uuid.uuid4())
        json_payload['item_id'] = str(uuid.uuid4())
        entry["jsonPayload"] = json_payload

    return entry

def generate_cloudaudit(timestamp, severity):
    """Generates a cloudaudit log entry."""
    service = random.choice(AUDIT_LOG_SERVICES)
    method = random.choice(AUDIT_LOG_METHODS[service])
    principal = random.choice(AUDIT_LOG_PRINCIPALS)
    return {
        "timestamp": timestamp,
        "severity": severity,
        "insertId": str(uuid.uuid4()),
        "resource": {"type": "gcp_project", "labels": {"project_id": "fake-project"}},
        "protoPayload": {
            "@type": "type.googleapis.com/google.cloud.audit.AuditLog",
            "serviceName": service,
            "methodName": method,
            "authenticationInfo": {
                "principalEmail": principal,
            },
            "requestMetadata": {
                "callerIp": "1.2.3.4",
            }
        }
    }

def generate_events(timestamp, severity):
    """Generates a k8s event log."""
    return {
        "timestamp": timestamp,
        "severity": severity,
        "insertId": str(uuid.uuid4()),
        "resource": {"type": "k8s_node", "labels": {"node_name": "gke-node-1"}},
        "jsonPayload": {
            "kind": "Event",
            "involvedObject": {
                "kind": weighted_choice({"Pod": 0.6, "Node": 0.3, "ReplicaSet": 0.1}),
                "name": "some-resource-name",
            },
            "reason": random.choice(K8S_EVENT_REASONS),
            "message": "Some event message",
        }
    }

def main():
    """Main function to generate all log files for a specific date range."""
    parser = argparse.ArgumentParser(description="Generate GKE logs for a date range.")
    parser.add_argument("--start-date", required=True, help="Start date in YYYY-MM-DD format.")
    parser.add_argument("--end-date", required=True, help="End date in YYYY-MM-DD format.")
    args = parser.parse_args()

    start_date = datetime.datetime.fromisoformat(args.start_date)
    end_date = datetime.datetime.fromisoformat(args.end_date)
    
    print(f"Generating logs from {args.start_date} to {args.end_date}")

    for table_name, num_rows in TABLE_TARGETS.items():
        print(f"Generating {num_rows} rows for {table_name}...")
        with open(f"data/{table_name}.jsonl", "w") as f:
            for _ in range(num_rows):
                ts = generate_timestamp(start_date, end_date)
                severity = weighted_choice(SEVERITY_DISTRIBUTION)
                
                if table_name in ["stdout", "stderr"]:
                    container = weighted_choice({k: v['p'] for k, v in CONTAINERS.items()})
                    cluster = weighted_choice(CLUSTERS)
                    namespace = CONTAINERS[container]['namespace']
                    if namespace == 'various':
                        namespace = random.choice(NAMESPACES)
                    pod = generate_pod_name(container)
                    log_entry = generate_stdout_stderr(ts, severity, container, pod, cluster, namespace)
                elif table_name == "cloudaudit_googleapis_com_activity":
                    log_entry = generate_cloudaudit(ts, severity)
                elif table_name == "events":
                    log_entry = generate_events(ts, severity)
                else:
                    # Generic entry for other tables
                    log_entry = {
                        "timestamp": ts,
                        "severity": severity,
                        "insertId": str(uuid.uuid4()),
                        "jsonPayload": {"message": f"Log for {table_name}"}
                    }

                f.write(json.dumps(log_entry) + "\\n")

    print("Done generating fake data.")

if __name__ == "__main__":
    main()
