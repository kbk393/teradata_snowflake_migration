# 01. Baseline Python (Cursor → CSV/gzip → S3 → Snowflake COPY)

## Overview
Simple Python extractor using `teradatasql`, batching rows, writing CSV+gzip to S3, then Snowflake `COPY`.

## Architecture
```
Teradata → Python cursor → CSV.gz files → S3 → Snowflake COPY
```

## When to choose
- Small/medium data or pilots (< 500GB)
- Lowest cost, fastest to implement
- Loose time requirements (2+ hours for 5TB typical)
- Learning/testing phase

## Prerequisites
- Network access from runtime to Teradata and S3
- AWS credentials for S3
- Snowflake account and warehouse
- Python 3.10+, `teradatasql`, `boto3`

## Implementation

Your existing script at `Teradata_to_S3_Extract.py` is this approach. It works, just slowly.

### Key Components
```python
# Current approach (simplified)
def export_table_batches(self, table):
    query = f"SELECT * FROM {self.database}.{table};"
    with teradatasql.connect(**self.conn_params) as conn:
        cursor = conn.cursor()
        cursor.execute(query)
        
        for i, row in enumerate(cursor):  # Single-threaded iteration
            batch.append(",".join(map(str, row)))  # String operations
            if (i + 1) % batch_size == 0:
                buffer, row_count = self._create_gzip_buffer(header, batch)
                yield i + 1, buffer, row_count
```

### Steps
1) Configure env in `config/vars.env` (Teradata, AWS, Snowflake).  
2) Run Python extraction to S3 per-table.  
3) In Snowflake, create storage integration and stage.  
4) Run `COPY INTO` tables.

## Snowflake setup (example)
```sql
CREATE STORAGE INTEGRATION s3_int TYPE=EXTERNAL_STAGE ENABLED=TRUE
  STORAGE_PROVIDER=S3
  STORAGE_AWS_ROLE_ARN='arn:aws:iam::123:role/snowflake-role'
  STORAGE_ALLOWED_LOCATIONS=('s3://bucket/td-exports/');

CREATE STAGE td_stage URL='s3://bucket/td-exports/' STORAGE_INTEGRATION=s3_int
  FILE_FORMAT=(TYPE=CSV FIELD_OPTIONALLY_ENCLOSED_BY='"' COMPRESSION=GZIP);

COPY INTO db.schema.table FROM @td_stage PATTERN='table/.*\.csv\.gz' ON_ERROR=CONTINUE;
```

## Operational runbook
- Schedule per-table jobs; monitor S3 object growth and Python logs.
- Retry failed batches using status file checkpoints.
- Validate counts and sample checksums.

## Positives
✅ Simple, low-cost, minimal moving parts  
✅ Easy to operate and debug  
✅ Works without Teradata client utilities  
✅ Good for learning and pilots  

## Negatives
❌ Slow: single cursor iteration + CSV/gzip  
❌ CPU-heavy string/CSV work; higher S3 bytes and COPY time  
❌ Limited parallelism; not AMP-aware  
❌ No CDC strategy for minimal downtime  

## Performance targets (indicative)
- 5TB → 2–4 hours (network/CPU dependent)
- File size: 50–100MB gz to keep COPY parallel

## Validation
- Row counts per table
- Optional checksums (SUM over numeric columns)
- Snowflake `VALIDATION_MODE=RETURN_ERRORS` dry run

## Security
- RBAC for S3 access; KMS encryption at rest
- Use Snowflake external stage with storage integration

## Cost
- Low Snowflake compute (COPY on CSV is heavier)
- S3 storage + PUT/GET ops
- Minimal runtime infra
- **Total: ~$50-80 for 5TB**

## Rollback
- Re-run failed batches; S3 serves as immutable history
- Truncate and re-COPY if needed

## When to Use This
- ✅ Pilot projects (test 100GB first)
- ✅ Learning the migration process
- ✅ One-time historical loads with flexible timeline
- ✅ Budget is extremely constrained

## When NOT to Use This
- ❌ Need minimal downtime (use Option 5)
- ❌ Large datasets with time constraints (use Option 2 or 3)
- ❌ Production migration (too risky without CDC)
