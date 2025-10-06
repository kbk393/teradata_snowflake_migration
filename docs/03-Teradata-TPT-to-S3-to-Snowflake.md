# 03. Teradata TPT → S3 Parquet → Snowflake COPY

## Overview
Use Teradata Parallel Transporter (TPT) to export with hundreds/thousands of sessions directly to Parquet, land on S3, and `COPY` into Snowflake with a multi-cluster warehouse.

## Architecture
```
Teradata (AMP-parallel) → TPT Export Operators → Parquet+Snappy → S3 → Snowflake COPY (multi-cluster)
```

## When to choose
- Enterprise performance goals (10–20 minutes for 5TB)
- Teradata licensing + expertise available
- Ability to provision high-bandwidth links (40–100 Gbps) and multiple runners
- Mission-critical migrations with budget

## Prerequisites
- TPT licenses/binaries
- High-throughput network (DX 40–100 Gbps ideal)
- EC2 c5n/c7gn class runners with NVMe
- S3 in same region as Snowflake account
- Teradata expertise on team

## TPT Script Example
```tpt
DEFINE JOB EXPORT_TABLE
(
  DEFINE SCHEMA source_schema
    (
      col1 VARCHAR(100),
      col2 INTEGER,
      col3 DECIMAL(10,2)
    );

  DEFINE OPERATOR export_op
    TYPE EXPORT
    SCHEMA source_schema
    ATTRIBUTES
    (
      VARCHAR PrivateLogName = 'export.log',
      VARCHAR TdpId = 'teradata_host',
      VARCHAR UserName = 'user',
      VARCHAR UserPassword = 'password',
      VARCHAR SelectStmt = 'SELECT * FROM database.table',
      VARCHAR FileName = '/tmp/export_%PID%.parquet',
      VARCHAR Format = 'PARQUET',
      VARCHAR Compression = 'SNAPPY',
      INTEGER MaxSessions = 1000
    );

  DEFINE OPERATOR file_writer
    TYPE DATACONNECTOR CONSUMER
    SCHEMA source_schema
    ATTRIBUTES
    (
      VARCHAR DirectoryPath = '/tmp/',
      VARCHAR FileName = 'table_part_%PID%.parquet',
      VARCHAR Format = 'PARQUET',
      VARCHAR Compression = 'SNAPPY'
    );

  APPLY TO OPERATOR (file_writer)
    SELECT * FROM OPERATOR (export_op);
);
```

## Running TPT
```bash
# Launch TPT job
tbuild -f export_script.tpt -j table_export

# Upload to S3 with parallelism
aws s3 sync /tmp/exports/ s3://bucket/td-parquet/ \
  --expected-size 5368709120000 \
  --max-concurrent-requests 1000
```

## TPT design highlights
- Split export by PI hash/AMP ranges
- MaxSessions 500–1000+ (as infra allows)
- Output Parquet+Snappy with 100–250MB parts
- Write locally then multi-part upload to S3

## Snowflake setup
```sql
CREATE WAREHOUSE mig_wh WAREHOUSE_SIZE=X4LARGE
  MIN_CLUSTER_COUNT=4 MAX_CLUSTER_COUNT=8 AUTO_SUSPEND=60 AUTO_RESUME=TRUE;

CREATE STAGE td_stage_parquet
 URL='s3://bucket/td-parquet/'
 STORAGE_INTEGRATION=s3_int
 FILE_FORMAT=(TYPE=PARQUET COMPRESSION=SNAPPY);

COPY INTO db.schema.table FROM @td_stage_parquet
  PATTERN='table/part-.*\.parquet' ON_ERROR=ABORT_STATEMENT;
```

## Positives
✅ Fastest practical option; leverages all AMPs  
✅ Minimal CPU overhead vs Python; highly scalable  
✅ Mature, enterprise-grade reliability  
✅ Professional Teradata vendor support  
✅ Proven at petabyte scale  

## Negatives
❌ Highest complexity and cost to stand up  
❌ Requires TPT expertise and tuning  
❌ Network becomes the limiting factor; needs planning  
❌ Expensive licensing and infrastructure  
❌ Overkill for smaller datasets  

## Performance targets
- 5TB → 10–20 minutes with 100 Gbps, 1k+ sessions, multi-cluster COPY

## Validation
- TPT logs per operator; range-level counts
- Snowflake load history; `COPY` error diagnostics
- Spot data sampling / checksums

## Security
- Private connectivity (DX/VPN), S3 KMS encryption
- Scoped IAM roles for upload; Snowflake storage integration

## Cost Breakdown (5TB)
- Direct Connect 100Gbps (1 month): ~$3,000
- EC2 fleet (c5n.18xlarge × 10, 1 day): ~$500
- S3 storage + transfer: ~$50
- Snowflake X4LARGE multi-cluster (2 hours): ~$256
- TPT licensing: (varies, often already owned)
- **Total: ~$3,800+ for infrastructure**

## Rollback
- Re-run failed operators/ranges
- Immutable S3 staging allows selective re-COPY

## When to Use This
- ✅ Enterprise budget available ($5K+)
- ✅ Maximum speed is critical business requirement
- ✅ Have Teradata TPT expertise
- ✅ Can provision 40-100 Gbps network
- ✅ Mission-critical migration with support

## When NOT to Use This
- ❌ Cost-conscious (use Option 5 instead)
- ❌ Don't have TPT licensing/expertise
- ❌ Limited network bandwidth (<10 Gbps)
- ❌ Can accept 30-60 minute timeline (use Option 2)
