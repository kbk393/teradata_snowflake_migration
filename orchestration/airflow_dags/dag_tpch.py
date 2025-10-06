"""
Airflow DAG: TPC-H Benchmark Runner

This DAG runs the TPC-H benchmark using the lightweight runner at
scripts/benchmarks/tpch_runner.py. It assumes an Airflow connection to
Snowflake credentials is provided via a JSON file path or environment-managed
mounted secret. Keep this simple and self-contained.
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
Runs TPC-H benchmark against Snowflake.
Expect the following variables (env or defaults):
- TPCH_CONFIG: path to JSON with Snowflake creds
- TPCH_QUERIES_DIR: directory containing q1.sql ... q22.sql
- TPCH_OUTPUT_JSON: output JSON path for results
- TPCH_OUTPUT_CSV: output CSV path for results
- TPCH_RUNS: number of recorded runs per query (default 1)
- TPCH_WARMUPS: warmup passes before recorded runs (default 0)
- TPCH_SCALE: label like SF1/SF10 (optional)
"""


with DAG(
    dag_id="tpch_benchmark",
    default_args=DEFAULT_ARGS,
    description="Run TPC-H benchmark against Snowflake",
    start_date=datetime(2024, 1, 1),
    schedule_interval=None,
    catchup=False,
    doc_md=DOC,
) as dag:

    project_root = os.environ.get("PROJECT_ROOT", "/opt/airflow/workspace")
    py = os.environ.get("PYTHON_BIN", "python")

    tpch_config = os.environ.get("TPCH_CONFIG", os.path.join(project_root, "config", "tpch_snowflake.json"))
    tpch_queries = os.environ.get("TPCH_QUERIES_DIR", os.path.join(project_root, "benchmarks", "tpch", "queries"))
    tpch_out_json = os.environ.get("TPCH_OUTPUT_JSON", os.path.join(project_root, "logs", "tpch_results.json"))
    tpch_out_csv = os.environ.get("TPCH_OUTPUT_CSV", os.path.join(project_root, "logs", "tpch_results.csv"))
    tpch_runs = os.environ.get("TPCH_RUNS", "1")
    tpch_warmups = os.environ.get("TPCH_WARMUPS", "0")
    tpch_scale = os.environ.get("TPCH_SCALE", "")

    cmd = (
        f"cd {project_root} && "
        f"{py} scripts/benchmarks/tpch_runner.py "
        f"--config {tpch_config} "
        f"--queries_dir {tpch_queries} "
        f"--output_json {tpch_out_json} "
        f"--output_csv {tpch_out_csv} "
        f"--runs {tpch_runs} "
        f"--warmups {tpch_warmups} "
        f"--scale_factor {tpch_scale}"
    )

    run_tpch = BashOperator(
        task_id="run_tpch_benchmark",
        bash_command=cmd,
        env=os.environ,
    )

    run_tpch


