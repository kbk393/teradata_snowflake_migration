# Advanced SQL Edge Cases: Teradata → Snowflake

This cheat sheet summarizes common differences and migration tips.

## Recursive CTEs
- Snowflake supports `WITH RECURSIVE`; ensure termination predicates and guard against explosion.
- Consider materializing intermediate levels for large hierarchies.

## Window/OLAP Functions
- Most functions map directly; verify default frames. Be explicit with `ROWS BETWEEN`.
- Distinct aggregates may require rewrites or pre-aggregation.

## Join Indexes and Secondary Indexes
- Not supported. Replace with:
  - Clustering keys for large tables with skewed predicates.
  - Materialized views for frequent aggregations/projections.
  - Result cache and warehouse sizing policies.

## Partitioned Tables
- Use clustering keys and micro-partition pruning; monitor `bytes scanned` and recluster if needed.

## Query Bands
- Replace with session variables and context tables for auditing.

## Temporaries & Volatile Tables
- Use `TEMP`/`TRANSIENT` tables; manage lifecycle explicitly.

## UDFs/Procedures
- Rewrite in Snowflake SQL/JavaScript; test for side-effect differences.

## XML/JSON/Semi-Structured
- Use VARIANT; flatten with `LATERAL FLATTEN`; store as Parquet+Snappy where possible.

## Performance Tips
- Prefer Parquet staging; minimize casts at load.
- Start SMALL warehouse; scale up only if bottlenecked; watch spills.
- Limit cross-database references in hot paths; leverage local schemas.
