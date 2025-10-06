## Teradata → Snowflake: Step-by-Step Migration Guide

This is a practical, copy-and-run playbook tailored to this repository. It walks you from zero to cutover with minimal downtime using the recommended Hybrid approach (bulk load + CDC + 5–10 minute cutover).

### High-level architecture

```
Teradata  ──► Export Workers (Parquet) ──► S3 ──► Snowflake Stages ──► COPY INTO (Historical)
    │                                         │
    └──► CDC Extract (interval) ──────────────┴──► MERGE (Deltas)

Control plane: Airflow DAGs (bulk, cdc) orchestrate export, load, merge, and validation.
Observability: CDC lag monitor, performance and credit monitors, validation checks.
```

```mermaid
flowchart LR
  TD[(Teradata)] -->|Bulk Export (Parquet)| EXPORT[Export Workers]
  EXPORT --> S3[(Amazon S3)]
  S3 --> STAGE[Snowflake Stage]
  STAGE -->|COPY INTO| HIST[Historical Tables]

  TD -->|CDC Extract (interval)| CDC_EX[CDC Files]
  CDC_EX --> S3
  S3 -->|MANIFEST| MERGE[MERGE Apply]
  MERGE --> TARGET[(Snowflake Target)]

  subgraph Orchestration
    AF[Airflow DAGs: bulk, cdc]
  end
  AF -. triggers .-> EXPORT
  AF -. triggers .-> MERGE
  AF -. monitors .-> MON[CDC Lag/Validation]
```

### Who should use this
- **You want**: Clear steps, minimal theory
- **Your target**: 5–10 minute downtime window
- **Your stack**: Teradata → S3 → Snowflake, using the scripts in `scripts/` and orchestration in `orchestration/`

---

## 1) Prerequisites (One-time)

- Snowflake account with warehouse, database, schema
- AWS account: S3 bucket + IAM role for Snowflake External Stage
- Network: ≥ 1 Gbps from Teradata/export host to S3
- Windows or Linux jump host with Python 3.8+ and access to Teradata

### 1.1 Prepare local environment (Windows PowerShell)
```powershell
# From repo root
python -V
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 1.2 Configure Snowflake + AWS
```powershell
# Copy and fill Snowflake config (do NOT commit filled file)
copy config\tpch_snowflake.json.template config\tpch_snowflake.json
copy config\tpcds_snowflake.json.template config\tpcds_snowflake.json

# Review IAM policy example for S3 (adjust bucket ARN)
notepad config\s3_iam_policy.json

# Apply Snowflake setup (roles, stages, integration) after filling placeholders inside the SQL
notepad config\snowflake_setup.sql
# Run the SQL in Snowsight or snowsql
```

### 1.3 Set environment variables
```powershell
# Fill values in vars.env, then load them into your shell session
notepad config\vars.env

# Example (PowerShell) to set for current session
$env:SNOWFLAKE_ACCOUNT="<acct>"
$env:SNOWFLAKE_USER="<user>"
$env:SNOWFLAKE_PASSWORD="<password>"
$env:SNOWFLAKE_WAREHOUSE="<wh>"
$env:SNOWFLAKE_DATABASE="<db>"
$env:SNOWFLAKE_SCHEMA="<schema>"
$env:S3_BUCKET="s3://your-bucket/path"
```

---

## 2) Schema Migration

Goal: discover and generate Snowflake-ready DDL, create objects, and validate types.

```powershell
# Discover schema from a specific Teradata database and export inventory
python scripts\schema\schema_discovery.py --database <YOUR_TD_DATABASE> --output logs\schema_inventory.json

# Generate Snowflake DDL from the discovered inventory
python scripts\schema\ddl_generator.py --input logs\schema_inventory.json --output logs\generated_ddl.sql

# Review and run the generated SQL in Snowflake
notepad logs\generated_ddl.sql
```

Refer to `docs/Schema-Migration-Strategy.md` and `docs/Advanced-SQL-Edge-Cases.md` for nuanced cases.

---

## 3) Bulk Historical Load (No Downtime)

Export full tables from Teradata to Parquet, upload to S3, and COPY into Snowflake.

### 3.1 Export, stage, and load
The bulk export utilities in `scripts/bulk_export/` and loader in `scripts/bulk_load/` may be used directly or orchestrated via Airflow. If a script lacks a CLI, use the Airflow DAGs or consult the script header/`--help` for usage.

Option A — Orchestrate (recommended):
```powershell
# Use Airflow DAG `bulk_load` (see orchestration/airflow_dags/dag_bulk.py)
# Configure connection/env and trigger the DAG for end-to-end bulk load.
```

Option B — Manual (adjust to available flags):
```powershell
# Partition planning (if CLI exposed)
python scripts\bulk_export\partition_plan.py --help

# Export to local parquet (check available flags)
python scripts\bulk_export\export_worker.py --help

# Upload to S3
python scripts\bulk_export\s3_uploader.py --help

# Review COPY SQL templates
notepad scripts\bulk_load\copy_sql_templates.sql

# Run COPY driver (if CLI exposed)
python scripts\bulk_load\copy_driver.py --help
```

### 3.4 Validate counts and checksums
```powershell
# Option A: Run provided KPI SQL directly in Snowflake
notepad scripts\validation\validate_kpis.sql

# Option B: Use validation helpers if CLIs are exposed
python scripts\validation\validate_counts.py --help
python scripts\validation\validate_checksums.py --help
```

---

## 4) Continuous CDC Sync (No Downtime)

Keep Snowflake within minutes of Teradata by extracting deltas and MERGE-ing.

### 4.1 Initialize CDC watermarks
```powershell
python scripts\cdc\cdc_watermark.py init --tables logs\schema_inventory.json --out logs\cdc_watermarks.json
```

### 4.2 Start CDC extraction and apply
Prefer orchestration via the CDC DAG (`orchestration/airflow_dags/dag_cdc.py`). If running manually, check each script’s `--help` to confirm flags.

```powershell
# Extract deltas to S3 at a fixed interval (via DAG or manual loop)
python scripts\cdc\cdc_extract.py --help

# Review MERGE templates
notepad scripts\cdc\merge_templates.sql

# Build manifest for apply
python scripts\cdc\cdc_manifest.py --help

# Apply into Snowflake (COPY + MERGE)
python scripts\bulk_load\copy_driver.py --help
```

### 4.4 Monitor CDC lag
```powershell
python scripts\monitoring\cdc_lag_monitor.py --watermarks logs\cdc_watermarks.json --threshold_minutes 5
```

For SLOs and alerting, see `docs/CDC-SLOs-and-Alerts.md`.

---

## 5) Cutover (5–10 Minute Window)

Target: stop writes, apply final delta, validate, switch.

```powershell
# T-0: Freeze Teradata writes (application maintenance window)

# T+0–3 min: Final CDC extract and apply (use CDC DAG one-shot task or manual)
python scripts\cdc\cdc_extract.py --help
python scripts\cdc\cdc_manifest.py --help
python scripts\bulk_load\copy_driver.py --help

# T+3–7 min: Validate critical KPIs
# Open and run in Snowflake
notepad scripts\validation\validate_kpis.sql

# T+7–10 min: Point apps to Snowflake and resume writes
```

Use `docs/Cutover-and-Guardrails-Checklist.md` as the go/no-go gate.

---

## 6) Post-Cutover Hardening

- Run `docs/Performance-Optimization-Strategy.md` recommendations (clustering, file sizing, warehouse sizing)
- Enable cost/credit monitoring: `scripts/monitoring/snowflake_credits_monitor.py`
- Establish DR: follow `docs/Disaster-Recovery-Strategy.md`
- Train users: see `docs/training/`

---

## 7) Optional: Orchestrate with Airflow

You can run the same phases with the provided DAGs in `orchestration/airflow_dags/`.

- `dag_bulk.py` – partition plan → export → S3 → COPY → validations
- `dag_cdc.py` – CDC extract/apply cycles, lag monitoring
- `dag_tpch.py`, `dag_tpcds.py` – workload benchmarks for performance baselining

Use the Windows helpers under `orchestration/scheduler/` or your Airflow environment.

### 7.1 Benchmark DAGs (provided)

```text
DAG IDs
- tpch_benchmark (from dag_tpch.py)
- tpcds_benchmark (from dag_tpcds.py)

Env vars consumed in DAGs (with defaults):
- PROJECT_ROOT: /opt/airflow/workspace
- PYTHON_BIN: python

TPCH
- TPCH_CONFIG: <PROJECT_ROOT>/config/tpch_snowflake.json
- TPCH_QUERIES_DIR: <PROJECT_ROOT>/benchmarks/tpch/queries
- TPCH_OUTPUT_JSON: <PROJECT_ROOT>/logs/tpch_results.json
- TPCH_OUTPUT_CSV: <PROJECT_ROOT>/logs/tpch_results.csv
- TPCH_RUNS: 1
- TPCH_WARMUPS: 0
- TPCH_SCALE: ""

TPCDS
- TPCDS_CONFIG: <PROJECT_ROOT>/config/tpch_snowflake.json (intentional reuse)
- TPCDS_QUERIES_DIR: <PROJECT_ROOT>/benchmarks/tpcds/queries
- TPCDS_OUTPUT_JSON: <PROJECT_ROOT>/logs/tpcds_results.json
- TPCDS_OUTPUT_CSV: <PROJECT_ROOT>/logs/tpcds_results.csv
- TPCDS_RUNS: 1
- TPCDS_WARMUPS: 0
- TPCDS_SCALE: ""
- TPCDS_CONCURRENCY: 1
```

In Airflow, set these Variables/Env and trigger the DAGs `tpch_benchmark` or `tpcds_benchmark`.

### 7.2 Airflow setup (quick)

```text
Option A — Environment variables (docker-compose or k8s env):
- PROJECT_ROOT=/opt/airflow/workspace
- PYTHON_BIN=python
- TPCH_CONFIG=/opt/airflow/workspace/config/tpch_snowflake.json
- TPCH_QUERIES_DIR=/opt/airflow/workspace/benchmarks/tpch/queries
- TPCH_OUTPUT_JSON=/opt/airflow/workspace/logs/tpch_results.json
- TPCH_OUTPUT_CSV=/opt/airflow/workspace/logs/tpch_results.csv
- TPCH_RUNS=1
- TPCH_WARMUPS=0
- TPCH_SCALE=SF1
- TPCDS_CONFIG=/opt/airflow/workspace/config/tpch_snowflake.json
- TPCDS_QUERIES_DIR=/opt/airflow/workspace/benchmarks/tpcds/queries
- TPCDS_OUTPUT_JSON=/opt/airflow/workspace/logs/tpcds_results.json
- TPCDS_OUTPUT_CSV=/opt/airflow/workspace/logs/tpcds_results.csv
- TPCDS_RUNS=1
- TPCDS_WARMUPS=0
- TPCDS_SCALE=SF10
- TPCDS_CONCURRENCY=1

Option B — Airflow Variables (UI → Admin → Variables):
- Key: TPCH_CONFIG, Value: /opt/airflow/workspace/config/tpch_snowflake.json
- ...repeat for the rest (Values as above)

Local test (PowerShell):
$env:PROJECT_ROOT="C:/path/to/YourRepo"
$env:TPCH_CONFIG="$env:PROJECT_ROOT/config/tpch_snowflake.json"
# Set the others similarly, then trigger in the UI or via the CLI

Linux shell:
export PROJECT_ROOT=/opt/airflow/workspace
export TPCH_CONFIG=$PROJECT_ROOT/config/tpch_snowflake.json
# Set the others similarly
```

---

## 8) Troubleshooting Quick Wins

- Export slow: reduce row group size, increase `--parallel`, check network
- COPY slow: use larger files (128–256MB), increase warehouse size temporarily
- Merge conflicts: confirm PK/business keys, review `merge_templates.sql`
- CDC lag > 5 min: shorten interval, scale warehouse to MEDIUM, increase workers
- Cost spikes: pause warehouses when idle, delete S3 intermediates after validation

---

## 9) What to read next

- High-level overview: `docs/README.md`, `docs/QUICK-START.md`
- Recommended architecture: `docs/05-Cost-Optimized-Hybrid.md`
- Quality guardrails: `docs/Data-Quality-Strategy.md`
- Edge cases: `docs/Advanced-SQL-Edge-Cases.md`, `docs/ACID-and-Temporal-Migration.md`

---

## Appendix: Minimal Command Index (Windows)

```powershell
# Setup
venv\Scripts\activate
pip install -r requirements.txt

# Schema
python scripts\schema\schema_discovery.py --database <YOUR_TD_DATABASE> --output logs\schema_inventory.json
python scripts\schema\ddl_generator.py --input logs\schema_inventory.json --output logs\generated_ddl.sql

# Bulk (prefer Airflow DAGs). For manual usage, check each script's --help
python scripts\bulk_export\partition_plan.py --help
python scripts\bulk_export\export_worker.py --help
python scripts\bulk_export\s3_uploader.py --help
python scripts\bulk_load\copy_driver.py --help

# CDC (prefer Airflow DAG). For manual usage, check --help
python scripts\cdc\cdc_watermark.py --help
python scripts\cdc\cdc_extract.py --help
python scripts\cdc\cdc_manifest.py --help
python scripts\monitoring\cdc_lag_monitor.py --help

# Cutover (one-shot via DAG task or manual) — check --help
python scripts\cdc\cdc_extract.py --help
python scripts\cdc\cdc_manifest.py --help
python scripts\bulk_load\copy_driver.py --help
```

---

Need a 60-second orientation? See `docs/QUICK-START.md`.


