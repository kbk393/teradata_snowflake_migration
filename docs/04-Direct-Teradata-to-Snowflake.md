# 04. Direct Teradata → Snowflake (Minimal Staging)

## Overview
Stream data from Teradata directly into Snowflake with minimal or no S3 staging. Simplifies architecture; good for medium volumes and steady pipelines.

## Architecture
```
Teradata → (Connector/Custom pipelines) → Snowflake External Stage / Direct COPY
```

Note: Exact "direct" options vary; most robust paths still leverage staging or partner tools (e.g., Fivetran, Matillion, custom JDBC pipelines). This guide covers a minimal-staging design.

## When to choose
- Medium datasets (≤ 2TB per window)
- Desire for simpler operations
- Stable, high-quality network connectivity
- Ongoing sync needs (not just one-time)

## Prerequisites
- Stable network path between Teradata and Snowflake region
- Connector/tooling or custom job that partitions pulls in parallel
- Adequate Snowflake warehouse sizing for ingest

## Implementation Options

### Option A: Vendor Tools (Recommended for ongoing sync)
- **Fivetran**: Managed ELT, automatic schema changes
- **Matillion**: ETL orchestration with UI
- **Qlik/HVR**: Real-time CDC replication
- **AWS DMS**: Database Migration Service

### Option B: Custom JDBC Pipeline
```python
import jaydebeapi
import snowflake.connector
from concurrent.futures import ThreadPoolExecutor

class DirectLoader:
    def __init__(self):
        self.td_conn = jaydebeapi.connect(
            "com.teradata.jdbc.TeraDriver",
            f"jdbc:teradata://{os.getenv('TERADATA_HOST')}",
            [os.getenv('TERADATA_USER'), os.getenv('TERADATA_PASS')],
            "/path/to/terajdbc.jar"
        )
        
        self.sf_conn = snowflake.connector.connect(
            user=os.getenv('SNOWFLAKE_USER'),
            password=os.getenv('SNOWFLAKE_PASS'),
            account=os.getenv('SNOWFLAKE_ACCOUNT'),
            warehouse='LOADING_WH',
            database='TARGET_DB',
            schema='TARGET_SCHEMA'
        )
    
    def stream_table(self, table, partition_range):
        """Stream data with minimal staging"""
        # Extract from Teradata
        query = f"""
        SELECT * FROM {table}
        WHERE HASHROW(pk) BETWEEN {partition_range[0]} AND {partition_range[1]}
        """
        
        td_cursor = self.td_conn.cursor()
        td_cursor.execute(query)
        
        # Write to temp Parquet on S3 (minimal staging)
        batch = []
        for row in td_cursor:
            batch.append(row)
            if len(batch) >= 10000:
                self.write_batch_to_s3(table, batch)
                batch = []
        
        if batch:
            self.write_batch_to_s3(table, batch)
        
        # Load from S3 to Snowflake
        self.copy_to_snowflake(table)
```

## Design highlights
- Partition extracts by PI/hash or time slices
- Push multiple parallel JDBC/ODBC readers (or use a vendor ELT tool)
- Optional transient S3 stage for resilience; otherwise stream batches

## Snowflake setup (with minimal staging)
```sql
CREATE STAGE td_min_stage
  URL='s3://bucket/td-min/'
  STORAGE_INTEGRATION=s3_int
  FILE_FORMAT=(TYPE=PARQUET COMPRESSION=SNAPPY);

COPY INTO db.schema.table FROM @td_min_stage
  ON_ERROR=ABORT_STATEMENT;
```

## Positives
✅ Simplest dataflow; fewer moving parts  
✅ Lower ops overhead; fast to operationalize  
✅ Good for incremental/near-real-time pipelines  
✅ Vendor tools provide professional support  

## Negatives
❌ Hard to reach extreme throughput; JDBC/ODBC limits  
❌ Less resilience without staging (restart complexity)  
❌ Potential load on Teradata if not carefully throttled  
❌ Vendor tool costs can add up  

## Performance targets
- 5TB → 15–30+ minutes with robust parallelism and network
- More typical: 45–90 minutes depending on infra

## Validation
- End-to-end row counts by window
- Snowflake load history + SQL checks
- Optional CDC reconciliation if used

## Security
- Private network, IP allowlists, TLS everywhere
- Snowflake roles least-privileged

## Cost
- Snowflake compute for sustained load
- Minimal S3 (if staging avoided)
- Tooling subscription if using vendor connectors
- **Total: ~$100-200 for one-time migration**
- **Ongoing: $500-2000/month for vendor tools**

## Rollback
- Re-pull affected windows (by time/hash)
- If staging used, re-run `COPY` on specific keys

## When to Use This
- ✅ Need ongoing sync (not one-time migration)
- ✅ Want to simplify architecture
- ✅ Have budget for vendor tools
- ✅ Medium data volumes (<2TB per window)
- ✅ Stable network connectivity

## When NOT to Use This
- ❌ One-time large migration (use Option 5)
- ❌ Need maximum speed (use Option 3)
- ❌ Very large datasets (>5TB) (use Option 2 or 3)
- ❌ Want to minimize costs (use Option 1 or 5)

## Vendor Tool Comparison

| Tool | Best For | Cost | Complexity |
|------|----------|------|------------|
| Fivetran | Simplest setup | $$$$ | Low |
| Matillion | ETL orchestration | $$$ | Medium |
| Qlik/HVR | Real-time CDC | $$$$ | High |
| AWS DMS | AWS-native | $$ | Medium |
| Custom JDBC | Full control | $ | High |

## Recommendation
- **One-time migration**: Use Option 5 (Hybrid CDC) instead
- **Ongoing sync**: Fivetran or Matillion
- **Real-time**: Qlik/HVR
- **AWS ecosystem**: AWS DMS
