# TPC-DS Benchmarking for Snowflake

This folder provides guidance and placeholders to run TPC-DS style benchmarks on Snowflake.

## Data Generation
- Use `tpcds-kit` to generate data with fixed RNG seed.
- Convert generated flat files to Parquet (Snappy) for optimal Snowflake load.
- Stage in S3 (Standard class), then `COPY` into Snowflake.

## Queries
- Place canonical TPC-DS queries (Snowflake-compatible) under `queries/<scale>/` (e.g., `queries/sf10/q*.sql`).
- Keep only minimal syntax adjustments for Snowflake.

## Recommended Protocol
- Scale factors: SF10, SF100 (document chosen scale).
- Concurrency: 1, 8, 16 sessions (serial per session), record warmups separately.
- Metrics: p50/p90 latency per query, total elapsed, credits used, bytes scanned, spill/partition stats.
- Warehouse sizing: Start SMALL; scale to MEDIUM/LARGE only if bottlenecked; record changes.

## Runners
- CLI runner: `scripts/benchmarks/tpcds_runner.py` (mirrors TPC-H runner flags; adds optional concurrency control).
- Airflow DAG: `orchestration/airflow_dags/dag_tpcds.py`.

## Validation
- After load, validate table row counts vs generator, and sample checksums.

## Reproducibility
- Pin RNG seed, capture session parameters, and ensure warehouse isolation during runs.
