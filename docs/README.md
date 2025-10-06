# Teradata → Snowflake Migration Documentation

## 🎯 Start Here

**Brand new?** → Read [EXECUTIVE-SUMMARY.md](EXECUTIVE-SUMMARY.md) (5 min)

**Need quick answers?** → Read [QUICK-START.md](QUICK-START.md) (10 min)

**Ready to implement?** → Read [05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md) (30 min) ⭐

**Want all options?** → See below ↓

---

## 📚 Complete Documentation

### Executive Documents
- **[EXECUTIVE-SUMMARY.md](EXECUTIVE-SUMMARY.md)** - 1-page overview for stakeholders
- **[QUICK-START.md](QUICK-START.md)** - Visual decision guide with charts
- **[Comparison-and-Recommendation.md](Comparison-and-Recommendation.md)** - Detailed analysis of all options
- **[INDEX.md](INDEX.md)** - Complete documentation index

### Implementation Guides (5 Approaches)

1. **[01-Baseline-Python.md](01-Baseline-Python.md)** - Current Python approach
   - Cost: <$50 | Downtime: 2-4 hours | Complexity: Low

2. **[02-Enhanced-Python-FASTEXPORT.md](02-Enhanced-Python-FASTEXPORT.md)** - Optimized Python
   - Cost: $150-300 | Downtime: 30-60 min | Complexity: Medium

3. **[03-Teradata-TPT-to-S3-to-Snowflake.md](03-Teradata-TPT-to-S3-to-Snowflake.md)** - Enterprise TPT
   - Cost: $3,800+ | Downtime: 10-20 min | Complexity: High

4. **[04-Direct-Teradata-to-Snowflake.md](04-Direct-Teradata-to-Snowflake.md)** - Direct streaming
   - Cost: $100-200 | Downtime: 15-30 min | Complexity: Low-Med

5. **[05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md)** ⭐ **RECOMMENDED**
   - Cost: <$100 | Downtime: 5-10 min | Complexity: Medium
   - **Best for your use case: 5TB with 10-minute downtime requirement**

### Strategy Documents (Bulletproof Implementation)

- **[Schema-Migration-Strategy.md](Schema-Migration-Strategy.md)** - Complete schema conversion approach
- **[Data-Quality-Strategy.md](Data-Quality-Strategy.md)** - Data quality assessment and cleansing
- **[Performance-Optimization-Strategy.md](Performance-Optimization-Strategy.md)** - Performance tuning and optimization
- **[Disaster-Recovery-Strategy.md](Disaster-Recovery-Strategy.md)** - DR and business continuity
- **[Change-Management-Strategy.md](Change-Management-Strategy.md)** - User training and adoption
- **[SnowConvert-Decision-Guide.md](SnowConvert-Decision-Guide.md)** - When to use SnowConvert vs Python
- **[ACID-and-Temporal-Migration.md](ACID-and-Temporal-Migration.md)** - Streams/tasks, time travel, and transactional patterns
- **[Advanced-SQL-Edge-Cases.md](Advanced-SQL-Edge-Cases.md)** - Recursive, OLAP, indexes/partitioning mappings
- **[Cutover-and-Guardrails-Checklist.md](Cutover-and-Guardrails-Checklist.md)** - Decision gates, cost guardrails, rollback
- **[CDC-SLOs-and-Alerts.md](CDC-SLOs-and-Alerts.md)** - SLOs, measurements, thresholds, and runbooks

---

## ⚡ Quick Decision Matrix

| Your Priority | Choose This Option | Cost | Downtime | Complexity |
|---------------|-------------------|------|----------|------------|
| **Minimize perceived downtime + cost** ⭐ | **Option 5 (Hybrid)** | **<$100** | **5-10 min** | **Medium** |
| Minimize everything (pilot) | Option 1 (Baseline) | <$50 | 2+ hours | Low |
| Balance speed/cost | Option 2 (Enhanced) | $150-300 | 30-60 min | Medium |
| Maximum speed (enterprise) | Option 3 (TPT) | $3,800+ | 10-20 min | High |
| Simplify architecture | Option 4 (Direct) | $100-200 | 15-30 min | Low-Med |

---

## 🎓 Reading Path by Role

**Business Stakeholders** → [EXECUTIVE-SUMMARY.md](EXECUTIVE-SUMMARY.md)

**Project Managers** → [QUICK-START.md](QUICK-START.md) → [Comparison-and-Recommendation.md](Comparison-and-Recommendation.md)

**Developers** → [QUICK-START.md](QUICK-START.md) → [05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md)

**Architects** → [Comparison-and-Recommendation.md](Comparison-and-Recommendation.md) → [INDEX.md](INDEX.md)

---

## 📞 Getting Help

### If You're Stuck
1. Check [QUICK-START.md](QUICK-START.md) - Common Questions section
2. Review [Comparison-and-Recommendation.md](Comparison-and-Recommendation.md) - Misconceptions section
3. Re-read your implementation guide's Prerequisites section

### If Results Don't Match Expectations
1. Verify prerequisites are met
2. Check pilot results for actual compression ratio
3. Measure network bandwidth
4. Review [05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md) - Risk Mitigation section

### Benchmarking (TPC-H)
To benchmark end-to-end performance and cost with standard workloads:

- Prepare Snowflake creds: copy `config/tpch_snowflake.json.template` → `config/tpch_snowflake.json` and fill `snowflake.account,user,password,warehouse,database,schema`. Do not commit the filled file.
- Place TPC-H queries `q1.sql` .. `q22.sql` under a directory (e.g., `benchmarks/tpch/queries/sf1`).
- Run locally:
  - `python scripts/benchmarks/tpch_runner.py --config config/tpch_snowflake.json --queries_dir benchmarks/tpch/queries/sf1 --output_json logs/tpch_results_sf1.json --output_csv logs/tpch_results_sf1.csv --runs 3 --warmups 1 --scale_factor SF1`
- Run in Airflow:
  - Use DAG `tpch_benchmark` (`orchestration/airflow_dags/dag_tpch.py`). Configure via env vars `TPCH_CONFIG, TPCH_QUERIES_DIR, TPCH_OUTPUT_JSON, TPCH_OUTPUT_CSV, TPCH_RUNS, TPCH_WARMUPS, TPCH_SCALE`.
 
### Benchmarking (TPC-DS)
To evaluate decision-support workloads with higher realism:

- Prepare Snowflake creds: reuse `config/tpch_snowflake.json` (or a copy).
- Place TPC-DS queries `q1.sql` .. under `benchmarks/tpcds/queries/<scale>/` (e.g., `sf10`).
- Run locally:
  - `python scripts/benchmarks/tpcds_runner.py --config config/tpch_snowflake.json --queries_dir benchmarks/tpcds/queries/sf10 --output_json logs/tpcds_results_sf10.json --output_csv logs/tpcds_results_sf10.csv --runs 2 --warmups 1 --scale_factor SF10`
- Run in Airflow:
  - Use DAG `tpcds_benchmark` (`orchestration/airflow_dags/dag_tpcds.py`). Configure via env vars `TPCDS_CONFIG, TPCDS_QUERIES_DIR, TPCDS_OUTPUT_JSON, TPCDS_OUTPUT_CSV, TPCDS_RUNS, TPCDS_WARMUPS, TPCDS_SCALE, TPCDS_CONCURRENCY`.

See `benchmarks/tpcds/README.md` for data generation, metrics, and reproducibility guidance.

Security/ignores:
- Keep `config/tpch_snowflake.json` out of version control (see `.gitignore`).
- Benchmark outputs under `logs/` are large and transient; they are ignored by default.

## 🎯 Your Next Step

**Based on your requirements (5TB, 10-minute downtime, cost-conscious):**

→ Read [05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md)

This gives you:
- ✅ 5-10 minute perceived downtime
- ✅ <$100 total cost
- ✅ Low risk with validation checkpoints
- ✅ Complete implementation code

---

*Last Updated: Based on BRD requirements and comprehensive analysis of all approaches*