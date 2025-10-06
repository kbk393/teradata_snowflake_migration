# Hybrid Migration Task Plan (Bulk Pre-Stage + CDC + 10-Min Cutover)

This is a complete, ordered task list to execute the Hybrid approach (Option 5) end-to-end.

---

## 0. Governance and Alignment

0.1 Confirm scope and sign-offs
- Define downtime target (5–10 min), bulk window, dates
- Confirm budget guardrails and rollback policy
- Success criteria: counts, KPIs, downtime, cost
- Review and approve all strategy documents

0.2 Risk register
- Capture risks (network, CDC lag, schema drifts)
- Define mitigations and owners; review weekly
- Include disaster recovery and business continuity risks
- **📋 Use:** `docs/templates/Risk-Register-Template.md`

0.3 Strategy document review
- Review Schema Migration Strategy
- Review Data Quality Strategy  
- Review Performance Optimization Strategy
- Review Disaster Recovery Strategy
- Review Change Management Strategy

---

## 1. Foundations and Access

1.1 AWS S3 and IAM
- Create bucket (same region as Snowflake account)
- Prefixes: `bulk-load/`, `cdc-delta/`, `manifests/`, `watermarks/`, `logs/`
- IAM role/policy (least privilege), SSE-S3 or SSE-KMS
- Lifecycle: avoid IA/Glacier until post-cutover

1.2 Snowflake setup
- Roles: `MIGRATION_ADMIN`, `MIGRATION_LOADER`
- Warehouse: `MIG_BULK_WH` (SMALL, auto-resume/suspend)
- STORAGE INTEGRATION for S3
- External stages: `@bulk_stage`, `@cdc_stage`
- FILE FORMAT: Parquet + Snappy

1.3 Teradata connectivity
- Validate JDBC/ODBC from runner(s)
- Service account SELECT on source objects
- Baseline throughput (target ≥1 Gbps sustained)

Acceptance for Section 1: All connections verified; `LIST` on stages works; encryption enforced.

---

## 2. Schema Migration and Data Modeling

2.1 Schema discovery and inventory
- Export complete schemas, PKs, FKs, indexes, constraints
- Document data types, nullability, defaults, comments
- Identify presence of `last_update_ts` (or equivalent)
- Map table dependencies and relationships
- **🔧 Use:** `scripts/schema/schema_discovery.py`
- **📋 Use:** `docs/templates/Schema-Inventory-Template.md`

2.2 Data type mapping and conversion
- TD→SF type mapping (DECIMAL, TIMESTAMP, CHAR, VARCHAR, etc.)
- Handle Teradata-specific types (PERIOD, JSON, XML)
- Define conversion rules for precision/scale adjustments
- Document any data loss risks or truncation scenarios

2.3 DDL generation and validation
- Generate Snowflake DDL scripts for all tables
- Validate syntax and compatibility
- Test DDL execution in Snowflake dev environment
- Document any manual adjustments required
- **🔧 Use:** `scripts/schema/ddl_generator.py`
- **📋 Use:** `docs/templates/DDL-Validation-Checklist.md`

2.4 Data quality assessment
- Profile data for nulls, duplicates, invalid formats
- Identify data quality issues and cleansing rules
- Document business rules and constraints
- Plan data cleansing during migration
- **🔧 Use:** `scripts/validation/data_profiler.py`
- **📋 Use:** `docs/templates/Data-Quality-Assessment-Template.md`

Acceptance: Complete schema mapping, DDL generated and tested, data quality baseline established.

---

## 3. Pilot (100GB)

3.1 Export pilot
- Choose representative large table(s)
- Partition (PI hash/time) → Parquet → S3
- Record compression ratio and throughput

3.2 Load pilot
- Execute DDL scripts in Snowflake
- COPY from `@bulk_stage` into staging tables
- Validate counts, sampled checksums, and data quality
- Record credits, elapsed time, and performance metrics

3.3 Performance baseline and tuning
- Measure query performance on sample data
- Test clustering key effectiveness
- Adjust parallelism, file size, warehouse sizing
- Document performance baselines and optimization opportunities

3.4 Data quality validation
- Run data quality checks on migrated sample
- Validate data type conversions and precision
- Test business rule compliance
- Document any data quality issues and remediation

Acceptance: Schema deployed, counts/KPIs match, performance baselines documented, data quality validated.

---

### 3.5 Benchmarking (TPC-H)
- Execute standard TPC-H queries against Snowflake to validate performance and cost baselines
- Use scale factor matching pilot data volume when possible (e.g., SF1/SF10)
- Capture timings, variance, and credits; store results under `logs/`
- Compare against targets and adjust warehouse sizing or clustering as needed
- **🔧 Use:** `scripts/benchmarks/tpch_runner.py` (local) or `orchestration/airflow_dags/dag_tpch.py` (Airflow)
- **📋 See:** `docs/README.md` → Benchmarking (TPC-H)

Acceptance: Benchmark completed; results recorded; recommendations captured.

---

### 3.6 (Optional) Benchmarking (TPC-DS)
- Only include if analytics workloads match TPC-DS patterns and you need coverage beyond TPC-H
- Reuse the same process as TPC-H: standardized queries, multiple runs, capture timings/credits
- Keep scope lean (e.g., a representative subset at SF1) to avoid complexity
- If adopted, mirror the TPC-H runner/DAG pattern
- **📋 See:** `docs/README.md` → Benchmarking guidance

Acceptance (if included): Representative TPC-DS subset executed; results recorded; added insights captured.

---
## 4. Bulk Implementation

4.1 Bulk export orchestration
- Partition generator per table
- Extract → Parquet (Snappy) → S3
- Manifest per table for idempotency and checkpointing
- Retries with backoff; structured logging to `logs/`
- **🔧 Use:** `scripts/bulk_export/export_worker.py`
- **📋 Use:** `docs/runbooks/Bulk-Export-Runbook.md`

4.2 Bulk COPY orchestration
- Dependency order (parents first) or stage + swap
- COPY patterns or manifests; handle ON_ERROR policy
- Auto resume/suspend warehouse

4.3 Scheduling
- Night/Weekend windows; stagger heavy tables

Acceptance: Dry-run for 2–3 tables green; manifests accurate.

---

## 5. CDC Implementation

5.1 Extraction
- Watermark per table in `watermarks/<table>.json`
- Query deltas `WHERE last_update_ts > :watermark`
- Land to `cdc-delta/<table>/dt=<YYYYMMDD>/part-*.parquet`
- **🔧 Use:** `scripts/cdc/cdc_extract.py`
- **📋 Use:** `docs/runbooks/CDC-Extraction-Runbook.md`

5.2 Apply (Snowflake)
- MERGE per table (upsert + delete handling)
- TASK schedule (15 min; 5 min if needed)
- Idempotency and late arrival handling
- **🔧 Use:** `scripts/cdc/cdc_apply_scheduler.sql`
- **📋 Use:** `docs/runbooks/CDC-Apply-Runbook.md`

5.3 Monitoring
- CDC lag (<5 min target)
- Row count deltas
- Credit usage and COPY errors
- **🔧 Use:** `scripts/monitoring/cdc_lag_monitor.py`
- **📋 Use:** `docs/dashboards/CDC-Monitoring-Dashboard.sql`

Acceptance: No backlog; TASK success >99%; lag within SLO.

---

## 6. Bulk Weekend Execution

6.1 Run exports; monitor throughput/error rates
6.2 COPY in waves; validate interim counts; keep apps on Teradata
6.3 Stakeholder sign-off to proceed

Acceptance: 100% partitions exported/loaded or exception-listed.

---

## 7. Cutover Readiness

7.1 Disaster recovery and business continuity
- Test backup and restore procedures
- Validate cross-region replication (if applicable)
- Document RTO/RPO targets and procedures
- Test business continuity during migration window
- **📋 Use:** `docs/runbooks/Disaster-Recovery-Runbook.md`

7.2 Change management and training
- Complete user training sessions
- Distribute user documentation and guides
- Set up support channels and escalation procedures
- Conduct change management communications
- **📋 Use:** `docs/training/User-Training-Materials/`

7.3 Rehearsal in lower env: final delta + validation
7.4 Final checklist: comms, owners, rollback tested, DR validated

Acceptance: DR tested, users trained, rehearsal time/quality targets met; Go/No-Go sign-off.

---

## 8. Post-Migration Optimization

9.1 Performance optimization
- Implement clustering key recommendations
- Optimize query performance based on usage patterns
- Right-size warehouses based on actual usage
- Monitor and tune CDC performance

9.2 Cost optimization
- Review and optimize warehouse schedules
- Implement auto-suspend and auto-resume
- Monitor credit usage and costs
- Optimize storage costs

9.3 User adoption and training
- Monitor user adoption metrics
- Provide additional training as needed
- Collect and act on user feedback
- Celebrate migration success

Acceptance: Performance optimized, costs minimized, users fully adopted.

---

## 9. Cutover (Target 5–10 Minutes)

8.1 Freeze writes to Teradata (read-only)
8.2 Final CDC extraction and MERGE
8.3 Validate counts/KPIs on critical tables
8.4 Switch application connections to Snowflake; resume writes

Acceptance: Downtime ≤10 min; validations green; communications sent.

---

## 10. Post-Cutover (24–48h)

9.1 Monitor app health, CDC anomalies
9.2 Reconciliation reports; address discrepancies
9.3 Cleanup S3 staging; right-size warehouses; close rollback window

Acceptance: No critical discrepancies; costs within plan; formal closure.

---

## 11. Documentation and Handover

10.1 Archive runbooks, manifests, configs
10.2 Knowledge transfer with ops/dev/BI

Acceptance: Docs stored; KT sign-off.

---

## Checklists

Pre-Pilot
- [ ] S3/IAM ready; Snowflake stages available
- [ ] Teradata connectivity verified; inventory complete
- [ ] Mapping/naming conventions approved

Pre-Bulk Weekend
- [ ] Performance plan finalized
- [ ] Orchestrations E2E tested
- [ ] Monitoring and alerting enabled

Pre-Cutover
- [ ] Dry-run rehearsal passed
- [ ] Comms scheduled; rollback verified
- [ ] On-call owners confirmed

Post-Cutover
- [ ] Reconciliation clean
- [ ] S3 cleaned; warehouses right-sized
- [ ] Documentation handed over

---

## Guardrails
- Network ≥1 Gbps (prefer 5–10 Gbps)
- Parquet 100–250MB compressed
- Warehouse SMALL default; MEDIUM for short bursts
- Total cost target: <$100 (bulk + CDC + cutover)

---

## Dependencies and Ordering
- Honor referential dependencies or stage+swap
- MERGE apply ordered by dependencies
- Use manifests to ensure idempotency across retries

References: `05-Cost-Optimized-Hybrid.md`, `QUICK-START.md`, `Comparison-and-Recommendation.md`.
