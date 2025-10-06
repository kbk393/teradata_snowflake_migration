#!/usr/bin/env python3
"""
TPC-DS Benchmark Runner for Snowflake

Purpose:
- Execute TPC-DS query set (e.g., q1.sql ... q99.sql) against a Snowflake database/warehouse
- Collect timings, basic stats, and optional cost metadata per run
- Persist results to JSON and/or CSV for dashboarding and comparison

Notes:
- This runner assumes TPC-DS tables are already loaded in Snowflake.
- Query text files should be provided via --queries_dir.
- Minimal dependencies: standard library + snowflake-connector-python

Example:
    python scripts/benchmarks/tpcds_runner.py \
      --config config/tpch_snowflake.json \
      --queries_dir benchmarks/tpcds/queries/sf10 \
      --output_json logs/tpcds_results_sf10.json \
      --output_csv logs/tpcds_results_sf10.csv \
      --runs 2 --warmups 1 --scale_factor SF10
"""

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import snowflake.connector


@dataclass
class QueryResult:
    query_name: str
    run_index: int
    elapsed_seconds: float
    start_time: str
    end_time: str
    rowcount: Optional[int]
    warehouse: Optional[str]
    database: Optional[str]
    schema: Optional[str]
    success: bool
    error: Optional[str]


@dataclass
class BenchmarkSummary:
    benchmark: str
    scale_factor: Optional[str]
    total_queries: int
    total_runs: int
    started_at: str
    finished_at: str
    total_elapsed_seconds: float
    concurrency: int


def load_config(config_path: str) -> Dict[str, Any]:
    with open(config_path, "r") as f:
        return json.load(f)


def discover_queries(queries_dir: str) -> List[Path]:
    root = Path(queries_dir)
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"queries_dir not found: {queries_dir}")
    # Expect files like q1.sql ... qNN.sql; sort by numeric suffix if present
    candidates = [p for p in root.glob("*.sql")]
    def key_func(p: Path) -> Any:
        stem = p.stem.lower().lstrip("q")
        return (int(stem) if stem.isdigit() else 9999, p.name)
    return sorted(candidates, key=key_func)


def read_sql(path: Path) -> str:
    with path.open("r", encoding="utf-8") as f:
        return f.read().strip()


def connect_snowflake(conn_params: Dict[str, Any]):
    return snowflake.connector.connect(**conn_params)


def ensure_output_dirs(*paths: str) -> None:
    for p in paths:
        if p:
            Path(p).parent.mkdir(parents=True, exist_ok=True)


def run_tpcds(
    conn,
    queries: List[Path],
    runs: int,
    warmups: int,
    warehouse: Optional[str],
    database: Optional[str],
    schema: Optional[str],
) -> List[QueryResult]:
    results: List[QueryResult] = []
    cursor = conn.cursor()
    try:
        if warehouse:
            cursor.execute(f"USE WAREHOUSE {warehouse}")
        if database:
            cursor.execute(f"USE DATABASE {database}")
        if schema:
            cursor.execute(f"USE SCHEMA {schema}")

        # Warmups (not recorded)
        for _ in range(max(0, warmups)):
            for qpath in queries:
                sql = read_sql(qpath)
                try:
                    cursor.execute(sql)
                    _ = cursor.fetchall() if cursor.rowcount != -1 else None
                except Exception:
                    # Ignore warmup failures to avoid blocking main runs
                    pass

        # Recorded runs
        for run_idx in range(runs):
            for qpath in queries:
                sql = read_sql(qpath)
                qname = qpath.stem.lower()
                start_ts = datetime.utcnow().isoformat()
                t0 = time.perf_counter()
                rowcount = None
                success = True
                error_msg = None
                try:
                    cursor.execute(sql)
                    if cursor.rowcount != -1:
                        rows = cursor.fetchall()
                        rowcount = len(rows)
                except Exception as e:
                    success = False
                    error_msg = str(e)
                finally:
                    elapsed = time.perf_counter() - t0
                    end_ts = datetime.utcnow().isoformat()
                    results.append(
                        QueryResult(
                            query_name=qname,
                            run_index=run_idx + 1,
                            elapsed_seconds=elapsed,
                            start_time=start_ts,
                            end_time=end_ts,
                            rowcount=rowcount,
                            warehouse=warehouse,
                            database=database,
                            schema=schema,
                            success=success,
                            error=error_msg,
                        )
                    )
    finally:
        cursor.close()
    return results


def write_json(path: Optional[str], results: List[QueryResult], summary: BenchmarkSummary) -> None:
    if not path:
        return
    ensure_output_dirs(path)
    payload = {
        "summary": asdict(summary),
        "results": [asdict(r) for r in results],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def write_csv(path: Optional[str], results: List[QueryResult]) -> None:
    if not path:
        return
    ensure_output_dirs(path)
    import csv
    fieldnames = list(asdict(results[0]).keys()) if results else [
        "query_name","run_index","elapsed_seconds","start_time","end_time","rowcount",
        "warehouse","database","schema","success","error"
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow(asdict(r))


def main():
    parser = argparse.ArgumentParser(description="TPC-DS Benchmark Runner for Snowflake")
    parser.add_argument("--config", required=True, help="JSON config with Snowflake connection details")
    parser.add_argument("--queries_dir", required=True, help="Directory containing q*.sql for TPC-DS")
    parser.add_argument("--output_json", default="", help="Path to write JSON results")
    parser.add_argument("--output_csv", default="", help="Path to write CSV results")
    parser.add_argument("--runs", type=int, default=1, help="Number of recorded runs per query")
    parser.add_argument("--warmups", type=int, default=0, help="Number of warmup passes (not recorded)")
    parser.add_argument("--scale_factor", default="", help="Optional label (e.g., SF10, SF100)")
    parser.add_argument("--concurrency", type=int, default=1, help="Number of parallel sessions (reserved for future)")

    args = parser.parse_args()

    try:
        config = load_config(args.config)
        conn_params = {
            "account": config["snowflake"]["account"],
            "user": config["snowflake"]["user"],
            "password": config["snowflake"]["password"],
            "warehouse": config["snowflake"].get("warehouse"),
            "database": config["snowflake"].get("database"),
            "schema": config["snowflake"].get("schema"),
        }

        queries = discover_queries(args.queries_dir)
        if not queries:
            raise RuntimeError("No .sql queries found in queries_dir")

        started_at = datetime.utcnow().isoformat()
        t0 = time.perf_counter()
        with connect_snowflake(conn_params) as conn:
            results = run_tpcds(
                conn=conn,
                queries=queries,
                runs=max(1, args.runs),
                warmups=max(0, args.warmups),
                warehouse=conn_params.get("warehouse"),
                database=conn_params.get("database"),
                schema=conn_params.get("schema"),
            )
        total_elapsed = time.perf_counter() - t0
        finished_at = datetime.utcnow().isoformat()

        summary = BenchmarkSummary(
            benchmark="TPC-DS",
            scale_factor=args.scale_factor or None,
            total_queries=len(queries),
            total_runs=max(1, args.runs),
            started_at=started_at,
            finished_at=finished_at,
            total_elapsed_seconds=total_elapsed,
            concurrency=max(1, args.concurrency),
        )

        write_json(args.output_json, results, summary)
        write_csv(args.output_csv, results)

        print(json.dumps({
            "summary": asdict(summary),
            "result_count": len(results)
        }, indent=2))

    except Exception as e:
        print(f"Benchmark failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
