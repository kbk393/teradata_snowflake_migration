"""
Airflow DAG: TPC-DS Benchmark Runner

This DAG runs the TPC-DS benchmark using the lightweight runner at
scripts/benchmarks/tpcds_runner.py. It assumes an Airflow connection to
Snowflake credentials is provided via a JSON file path or environment-managed
mounted secret.
"""

from datetime import datetime, timedelta
import os

from airflow import DAG
from airflow.operators.bash import BashOperator


DEFAULT_ARGS = {
    "owner": "data-platform",
    "depends_on_past": False,
    "retries": 0,
    "retry_delay": timedelta(minutes=5),
}


DOC = """
Runs TPC-DS benchmark against Snowflake.
Expect the following variables (env or defaults):
- TPCDS_CONFIG: path to JSON with Snowflake creds
- TPCDS_QUERIES_DIR: directory containing q*.sql
- TPCDS_OUTPUT_JSON: output JSON path for results
- TPCDS_OUTPUT_CSV: output CSV path for results
- TPCDS_RUNS: number of recorded runs per query (default 1)
- TPCDS_WARMUPS: warmup passes before recorded runs (default 0)
- TPCDS_SCALE: label like SF10/SF100 (optional)
- TPCDS_CONCURRENCY: number of parallel sessions (reserved; default 1)
"""


with DAG(
    dag_id="tpcds_benchmark",
    default_args=DEFAULT_ARGS,
    description="Run TPC-DS benchmark against Snowflake",
    start_date=datetime(2024, 1, 1),
    schedule_interval=None,
    catchup=False,
    doc_md=DOC,
) as dag:

    project_root = os.environ.get("PROJECT_ROOT", "/opt/airflow/workspace")
    py = os.environ.get("PYTHON_BIN", "python")

    tpcds_config = os.environ.get("TPCDS_CONFIG", os.path.join(project_root, "config", "tpch_snowflake.json"))
    tpcds_queries = os.environ.get("TPCDS_QUERIES_DIR", os.path.join(project_root, "benchmarks", "tpcds", "queries"))
    tpcds_out_json = os.environ.get("TPCDS_OUTPUT_JSON", os.path.join(project_root, "logs", "tpcds_results.json"))
    tpcds_out_csv = os.environ.get("TPCDS_OUTPUT_CSV", os.path.join(project_root, "logs", "tpcds_results.csv"))
    tpcds_runs = os.environ.get("TPCDS_RUNS", "1")
    tpcds_warmups = os.environ.get("TPCDS_WARMUPS", "0")
    tpcds_scale = os.environ.get("TPCDS_SCALE", "")
    tpcds_concurrency = os.environ.get("TPCDS_CONCURRENCY", "1")

    cmd = (
        f"cd {project_root} && "
        f"{py} scripts/benchmarks/tpcds_runner.py "
        f"--config {tpcds_config} "
        f"--queries_dir {tpcds_queries} "
        f"--output_json {tpcds_out_json} "
        f"--output_csv {tpcds_out_csv} "
        f"--runs {tpcds_runs} "
        f"--warmups {tpcds_warmups} "
        f"--scale_factor {tpcds_scale} "
        f"--concurrency {tpcds_concurrency}"
    )

    run_tpcds = BashOperator(
        task_id="run_tpcds_benchmark",
        bash_command=cmd,
        env=os.environ,
    )

    run_tpcds
