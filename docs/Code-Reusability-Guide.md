# Code Reusability Guide: Switching Between Migration Approaches

This document explains what code can be reused if you decide to switch from one migration approach to another.

---

## Overview

The Hybrid approach (Option 5) you're implementing has significant code reusability across other approaches. This guide helps you understand:
- What code transfers directly
- What needs modification
- What must be rewritten
- Effort estimates for switching

---

## Code Reusability Matrix

### From Hybrid (Option 5) → To Other Approaches

#### → Option 1 (Baseline Python)
**✅ Directly Reusable (100%):**
- `config/vars.env` - All environment variables
- `config/snowflake_setup.sql` - Warehouse, stages, file format
- `scripts/utilities/` - Logging, config loader, retry logic
- `scripts/validation/` - Count, checksum, KPI validation
- `scripts/monitoring/` - CDC lag, Snowflake credits monitoring
- S3 IAM policy and bucket structure

**⚠️ Modifiable (needs simplification):**
- `scripts/bulk_export/` - Remove partitioning; simplify to cursor iteration
- `scripts/bulk_load/copy_driver.py` - Simplify for single-threaded loads

**❌ Not Reusable (discard):**
- `scripts/cdc/` - Entire CDC extraction and merge logic
- Watermark management
- Parallel orchestration (ThreadPoolExecutor becomes simpler)

**Effort to Switch:** Low (1-2 days)

---

#### → Option 2 (Enhanced Python + FASTEXPORT)
**✅ Directly Reusable (80%):**
- `config/vars.env` - All credentials and settings
- `config/snowflake_setup.sql` - Complete Snowflake setup
- `scripts/bulk_export/partition_plan.py` - Partition logic
- `scripts/bulk_export/parquet_writer.py` - Parquet generation
- `scripts/bulk_export/s3_uploader.py` - S3 upload logic
- `scripts/bulk_export/manifest_writer.py` - Manifest tracking
- `scripts/bulk_load/` - Entire COPY orchestration
- `scripts/validation/` - All validation scripts
- `scripts/monitoring/` - All monitoring scripts
- `scripts/utilities/` - All utility functions

**⚠️ Modifiable (swap export engine):**
- `scripts/bulk_export/export_worker.py` - Replace cursor iteration with FASTEXPORT subprocess calls

**❌ Optional (keep or discard):**
- `scripts/cdc/` - Keep if you want minimal downtime; discard for big-bang

**Effort to Switch:** Low-Medium (3-5 days)

---

#### → Option 3 (TPT Enterprise)
**✅ Directly Reusable (50%):**
- `config/vars.env` - Teradata, AWS, Snowflake credentials
- `config/snowflake_setup.sql` - Complete Snowflake setup
- `scripts/bulk_load/copy_driver.py` - COPY orchestration
- `scripts/bulk_load/copy_sql_templates.sql` - COPY SQL
- `scripts/validation/` - All validation scripts
- `scripts/monitoring/` - All monitoring scripts
- `scripts/utilities/` - Logging, config, retry
- S3 bucket structure and prefixes
- Manifest pattern (adapt format)

**❌ Complete Rewrite:**
- All `scripts/bulk_export/*.py` - Replace with TPT `.tpt` script files

**Effort to Switch:** Medium-High (2-3 weeks)

---

#### → Option 4 (Direct/Vendor Tool)
**✅ Directly Reusable (30%):**
- `config/vars.env` - Credentials (may need vendor-specific format)
- `config/snowflake_setup.sql` - Warehouse setup (may not need stages)
- `scripts/validation/` - Validation scripts
- `scripts/monitoring/snowflake_credits_monitor.py` - Credit monitoring

**❌ Not Reusable (vendor replaces):**
- All `scripts/bulk_export/` - Vendor tool handles extraction
- All `scripts/bulk_load/` - Vendor tool handles loading
- All `scripts/cdc/` - Vendor tool provides real-time replication
- S3 staging (unless vendor uses S3 as intermediary)
- Orchestration scripts

**Effort to Switch:** High (4-6 weeks)

---

## Core Reusable Components (Across ALL Approaches)

### Always Reusable (100% portable)
- **Configuration**: `config/vars.env`, Teradata connection parameters, AWS credentials, Snowflake account
- **Snowflake Infrastructure**: `config/snowflake_setup.sql`, warehouse definitions, file formats, storage integrations
- **Validation Scripts**: `scripts/validation/validate_counts.py`, `scripts/validation/validate_checksums.py`, `scripts/validation/validate_kpis.sql`
- **Monitoring**: `scripts/monitoring/snowflake_credits_monitor.py`, CDC lag monitoring, alert configurations
- **Utilities**: `scripts/utilities/logging.py`, `scripts/utilities/config_loader.py`, `scripts/utilities/retry.py`

### Usually Reusable (80% portable, minor tweaks)
- **S3 Operations**: `scripts/bulk_export/s3_uploader.py`, S3 bucket structure, IAM policies
- **Manifest and Watermark Patterns**: `scripts/bulk_export/manifest_writer.py`, `scripts/cdc/cdc_watermark.py`
- **Snowflake COPY Templates**: `scripts/bulk_load/copy_sql_templates.sql`, error handling patterns

### Approach-Specific (NOT reusable)
- **Hybrid CDC (Option 5 only)**: `scripts/cdc/cdc_extract.py`, `scripts/cdc/cdc_apply_scheduler.sql`, `scripts/cdc/merge_templates.sql`
- **TPT Scripts (Option 3 only)**: `.tpt` job definition files, TPT operator configurations
- **FASTEXPORT (Option 2 only)**: BTEQ script templates, FASTEXPORT subprocess management
- **Vendor Tool Config (Option 4 only)**: Vendor-specific connector definitions, UI-based transformation mappings

---

## Migration Path Summary

| From Hybrid To → | Code Reuse | Effort | Timeline | Best When |
|------------------|------------|--------|----------|-----------|
| **Baseline Python** | 70% | Low | 1-2 days | Simplify/pilot |
| **Enhanced Python** | 80% | Low-Med | 3-5 days | Faster bulk, no CDC |
| **TPT Enterprise** | 50% | Medium-High | 2-3 weeks | Maximum speed, budget |
| **Vendor Tool** | 30% | High | 4-6 weeks | Ongoing sync |

---

## Decision Framework: When to Switch?

### Stay with Hybrid (Option 5) if:
- ✅ You need 5-10 minute perceived downtime
- ✅ Budget is constrained (<$100-200)
- ✅ Tables have `last_update_ts` columns
- ✅ Python skills available on team
- ✅ One-time migration focus

### Switch to Enhanced Python (Option 2) if:
- ⚠️ CDC is overkill (can accept 30-60 min downtime)
- ⚠️ Have Teradata client tools (BTEQ/FASTEXPORT)
- ⚠️ Need faster bulk without enterprise investment

### Switch to TPT (Option 3) if:
- ⚠️ Budget approved for enterprise tools
- ⚠️ Need absolute maximum speed (10-20 min total time)
- ⚠️ Have TPT licensing and expertise
- ⚠️ Can provision 40-100 Gbps network

### Switch to Vendor Tool (Option 4) if:
- ⚠️ Need ongoing real-time sync (not one-time)
- ⚠️ Want to outsource maintenance
- ⚠️ Have budget for $500-2000/month subscription
- ⚠️ Prefer UI-based configuration

---

## Conclusion

**Your Hybrid approach investment is low-risk:**
- 70-80% of code reusable if switching to other Python approaches
- 50% reusable if switching to TPT
- 30% reusable if switching to vendor tools
- Core components (config, validation, monitoring, Snowflake setup) are 100% portable

**Recommendation:** Proceed with Hybrid (Option 5) as planned. The foundational code you build will transfer to any future approach if requirements change.

---

## Related Documentation
- [05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md) - Full Hybrid implementation
- [Comparison-and-Recommendation.md](Comparison-and-Recommendation.md) - All approaches compared
- [Hybrid-Task-Plan.md](../tasks/Hybrid-Task-Plan.md) - Task list