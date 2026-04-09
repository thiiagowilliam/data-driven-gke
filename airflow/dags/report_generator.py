import pandas as pd
from jinja2 import Environment, FileSystemLoader
from google.cloud import bigquery
from airflow.providers.google.common.hooks.base_google import GoogleBaseHook

def create_sre_report(gcp_conn_id: str, project_id: str, start_date: str, end_date: str):
    print(f"Gerando relatório para o período de {start_date} a {end_date}")
    hook = GoogleBaseHook(gcp_conn_id=gcp_conn_id)
    credentials = hook.get_credentials()
    bq_client = bigquery.Client(project=project_id, credentials=credentials)

    query_health = f"""
        SELECT service_name, AVG(success_rate) as avg_success_rate, AVG(error_5xx_rate) as avg_error_5xx_rate, SUM(total_requests) as total_requests
        FROM `{project_id}.gke_logs_gold.gold_gke_service_health_timeseries`
        WHERE time_window BETWEEN '{start_date}' AND '{end_date}'
        GROUP BY service_name ORDER BY total_requests DESC LIMIT 10
    """
    query_infra = f"""
        SELECT involved_name, SUM(count_oom_killed) as total_oom_killed, SUM(count_evicted) as total_evicted
        FROM `{project_id}.gke_logs_gold.gold_infrastructure_stability_matrix`
        WHERE time_window BETWEEN '{start_date}' AND '{end_date}'
        GROUP BY involved_name HAVING total_oom_killed > 0 OR total_evicted > 0 ORDER BY total_oom_killed DESC
    """
    df_health = bq_client.query(query_health).to_dataframe()
    df_infra = bq_client.query(query_infra).to_dataframe()

    top_5xx_service = df_health.sort_values(by="avg_error_5xx_rate", ascending=False).iloc[0]
    top_oom_pod = df_infra.sort_values(by="total_oom_killed", ascending=False).iloc[0] if not df_infra.empty else None

    report_data = {
        "start_date": pd.to_datetime(start_date).strftime('%Y-%m-%d'),
        "end_date": pd.to_datetime(end_date).strftime('%Y-%m-%d'),
        "top_5xx_service_name": top_5xx_service['service_name'],
        "top_5xx_service_rate": f"{top_5xx_service['avg_error_5xx_rate']:.2%}",
        "top_oom_pod_name": top_oom_pod['involved_name'] if top_oom_pod is not None else "N/A",
        "top_oom_pod_count": top_oom_pod['total_oom_killed'] if top_oom_pod is not None else 0,
        "health_table": df_health.to_html(classes='table table-striped', index=False, float_format='{:.2%}'.format),
    }

    env = Environment(loader=FileSystemLoader("airflow/dags/templates"))
    template = env.get_template("report_template.html")
    html_content = template.render(report_data)
    
    report_filename = f"airflow/logs/sre_report_{pd.to_datetime(start_date).strftime('%Y%m%d')}.html"
    with open(report_filename, "w") as f:
        f.write(html_content)
    print(f"Relatório salvo em: {report_filename}")
