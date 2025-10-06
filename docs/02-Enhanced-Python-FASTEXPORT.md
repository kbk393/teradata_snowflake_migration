# 02. Enhanced Python with FASTEXPORT + Parquet

## Overview
Use Teradata FASTEXPORT via subprocess for parallel extracts, convert to Parquet+Snappy with PyArrow, upload to S3, then Snowflake `COPY`.

## Architecture
```
Teradata FASTEXPORT (many ranges) → CSV temp → Parquet+Snappy → S3 → Snowflake COPY
```

## When to choose
- Need 10–20x faster than baseline without full TPT/EMR
- Have access to Teradata client tools on runners
- Moderate budget and effort
- 100GB - 5TB datasets

## Prerequisites
- Teradata client tools (BTEQ/FASTEXPORT) installed on workers
- PyArrow, boto3, adequate local NVMe temp space
- Network 10–25 Gbps preferred
- AWS S3 + Snowflake stage/integration

## Key design choices
- Partition by PI hash ranges to engage all AMPs
- Target Parquet part sizes 100–250MB (compressed)
- Use process-based parallelism across many workers/hosts

## Implementation

### Export with FASTEXPORT
```python
import subprocess
import pyarrow.parquet as pq
import pyarrow as pa
import boto3
from concurrent.futures import ProcessPoolExecutor

class FastExportExtractor:
    def export_partition(self, table, hash_range):
        """Use FASTEXPORT for parallel extraction by PI hash"""
        cmd = f"""
        .logon {os.getenv('TERADATA_HOST')}/{os.getenv('TERADATA_USER')},{os.getenv('TERADATA_PASS')}
        .export data file=/tmp/{table}_part_{hash_range[0]}_{hash_range[1]}.csv
        .set record vartext ','
        .set recordmode on
        SELECT * FROM {table}
        WHERE HASHROW(PrimaryKey) BETWEEN {hash_range[0]} AND {hash_range[1]};
        .export reset
        .logoff
        """
        
        result = subprocess.run(['bteq'], input=cmd, text=True, capture_output=True)
        
        if result.returncode == 0:
            self.convert_to_parquet(f'/tmp/{table}_part_{hash_range[0]}_{hash_range[1]}.csv')
            return True
        return False
    
    def convert_to_parquet(self, csv_file):
        """Convert CSV to Parquet with Snappy compression"""
        table = pa.csv.read_csv(csv_file)
        parquet_file = csv_file.replace('.csv', '.parquet')
        pq.write_table(table, parquet_file, compression='snappy')
        
        # Upload to S3
        s3_key = f"exports/{os.path.basename(parquet_file)}"
        self.s3_client.upload_file(parquet_file, os.getenv('S3_BUCKET'), s3_key)
        
        # Cleanup
        os.remove(csv_file)
        os.remove(parquet_file)
```

### Orchestration
```python
def parallel_export():
    """Export with maximum parallelism across hash ranges"""
    exporter = FastExportExtractor()
    
    # Split by PI hash ranges for parallel processing
    hash_ranges = [(i, i+1000) for i in range(0, 100000, 1000)]
    
    with ProcessPoolExecutor(max_workers=100) as executor:
        futures = []
        
        for table in tables:
            for hash_range in hash_ranges:
                future = executor.submit(
                    exporter.export_partition, 
                    table, 
                    hash_range
                )
                futures.append(future)
        
        completed = 0
        for future in as_completed(futures):
            if future.result():
                completed += 1
                print(f"Completed {completed}/{len(futures)} exports")
```

## Snowflake setup
```sql
CREATE STAGE td_stage_parquet
 URL='s3://bucket/td-parquet/'
 STORAGE_INTEGRATION=s3_int
 FILE_FORMAT=(TYPE=PARQUET COMPRESSION=SNAPPY);

COPY INTO db.schema.table FROM @td_stage_parquet
  PATTERN='table/part-.*\.parquet' ON_ERROR=ABORT_STATEMENT;
```

## Positives
✅ 10–20x faster than baseline  
✅ Columnar compression reduces bytes moved and load time  
✅ Good balance of speed and complexity  
✅ Leverages Teradata's parallel architecture  

## Negatives
❌ Requires Teradata tools and host provisioning  
❌ Conversion step CSV→Parquet adds temp IO  
❌ More complex orchestration and error handling  
❌ Still no CDC for minimal downtime  

## Performance targets
- 5TB → 30–60 minutes with 10–25 Gbps and 200–800 parallel ranges

## Validation
- Range-level counts; aggregate vs Teradata table
- Snowflake `COPY` history and error returns
- Optional end-to-end checksums per range

## Security
- Limit-list S3 prefixes; KMS; instance roles
- Least-privileged Snowflake integration

## Cost
- Moderate Snowflake compute (COPY Parquet is efficient)
- EC2 runners (compute + NVMe)
- S3 storage + transfer
- **Total: ~$150-300 for 5TB**

## Rollback
- Delete partially loaded files or use `COPY` with manifest
- Re-run failed ranges; idempotent S3 keys

## When to Use This
- ✅ Need better performance than baseline
- ✅ Can't justify TPT enterprise costs
- ✅ Have Teradata client tools available
- ✅ Comfortable with Python and moderate complexity

## When NOT to Use This
- ❌ Need minimal downtime (use Option 5 with CDC)
- ❌ Maximum speed required (use Option 3 TPT)
- ❌ Want simplest approach (use Option 1)
