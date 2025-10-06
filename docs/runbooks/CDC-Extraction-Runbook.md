# CDC Extraction Runbook

**Purpose:** Execute Change Data Capture (CDC) extraction from Teradata  
**Frequency:** Every 15 minutes (configurable)  
**Duration:** 2-5 minutes per cycle  

---

## Pre-Execution Checklist

### Environment Validation
- [ ] Teradata connectivity verified
- [ ] S3 CDC staging area ready
- [ ] Watermark files accessible
- [ ] CDC extraction scripts tested
- [ ] Monitoring and alerting configured
- [ ] Error handling procedures defined

### Data Validation
- [ ] Source tables have timestamp columns
- [ ] Watermark tracking configured
- [ ] CDC extraction queries validated
- [ ] Delta data volume estimated
- [ ] S3 staging capacity sufficient

### Configuration Validation
- [ ] CDC extraction schedule configured
- [ ] Watermark update procedures tested
- [ ] Error retry logic configured
- [ ] Logging and monitoring enabled
- [ ] Alerting thresholds set

---

## Execution Steps

### Step 1: Pre-Extraction Validation

#### 1.1 Connectivity Test
```bash
# Test Teradata connectivity
python scripts/utilities/connectivity_test.py --source teradata

# Test S3 connectivity
python scripts/utilities/connectivity_test.py --target s3

# Test watermark file access
python scripts/cdc/cdc_watermark.py --test-access
```

#### 1.2 Watermark Validation
```bash
# Check current watermarks
python scripts/cdc/cdc_watermark.py --list-watermarks

# Validate watermark consistency
python scripts/cdc/cdc_watermark.py --validate-consistency

# Check for watermark drift
python scripts/cdc/cdc_watermark.py --check-drift
```

#### 1.3 Resource Check
```bash
# Check available disk space
df -h /cdc/staging

# Check network bandwidth
iperf3 -c s3-endpoint

# Check Teradata resources
python scripts/monitoring/td_resource_check.py
```

### Step 2: CDC Extraction Execution

#### 2.1 Start CDC Extraction
```bash
# Start CDC extraction for all tables
python scripts/cdc/cdc_extract.py --config config/cdc_config.json --tables all

# Start CDC extraction for specific tables
python scripts/cdc/cdc_extract.py --config config/cdc_config.json --tables table1,table2
```

#### 2.2 Monitor Extraction Progress

**Key Metrics to Monitor:**
- Extraction throughput (records/second)
- Delta data volume
- Error rates
- Watermark lag
- S3 upload progress

**Monitoring Commands:**
```bash
# Real-time CDC monitoring
python scripts/monitoring/cdc_lag_monitor.py --real-time

# Check CDC extraction logs
tail -f logs/cdc/cdc_extract.log

# Monitor S3 upload progress
aws s3 ls s3://bucket/cdc-delta/ --recursive --summarize
```

#### 2.3 Handle Extraction Issues

**Common Issues and Resolutions:**

| Issue | Symptoms | Resolution |
|-------|----------|------------|
| **Watermark Drift** | Extraction missing data | Reset watermark, re-extract |
| **Connection Timeout** | Extraction failing | Restart extraction, check network |
| **Large Delta Volume** | Extraction taking too long | Optimize queries, increase parallelism |
| **S3 Upload Failures** | Files not appearing in S3 | Retry uploads, check permissions |

**Issue Resolution Commands:**
```bash
# Restart failed extractions
python scripts/cdc/cdc_extract.py --restart-failed

# Reset watermark for specific table
python scripts/cdc/cdc_watermark.py --reset-watermark --table table1

# Retry failed S3 uploads
python scripts/cdc/s3_uploader.py --retry-failed
```

### Step 3: Watermark Update

#### 3.1 Update Watermarks
```bash
# Update watermarks after successful extraction
python scripts/cdc/cdc_watermark.py --update-watermarks

# Validate watermark updates
python scripts/cdc/cdc_watermark.py --validate-updates
```

#### 3.2 Watermark Consistency Check
```bash
# Check watermark consistency across tables
python scripts/cdc/cdc_watermark.py --check-consistency

# Generate watermark report
python scripts/cdc/cdc_watermark.py --generate-report
```

### Step 4: Post-Extraction Tasks

#### 4.1 Generate CDC Manifest
```bash
# Generate CDC manifest
python scripts/cdc/cdc_manifest.py --output s3://bucket/manifests/cdc_manifest.json

# Validate CDC manifest
python scripts/cdc/cdc_manifest.py --validate-manifest
```

#### 4.2 Cleanup
```bash
# Clean up temporary files
python scripts/utilities/cleanup.py --temp-files --cdc

# Archive CDC logs
python scripts/utilities/archive_logs.py --source logs/cdc/ --target s3://bucket/logs/
```

---

## Monitoring and Alerting

### Real-Time Monitoring

**Key Metrics:**
- CDC lag (target: <5 minutes)
- Extraction throughput (target: >1000 records/second)
- Error rate (target: <1%)
- Watermark consistency (target: 100%)
- S3 upload success rate (target: >99%)

**Monitoring Dashboard:**
```sql
-- CDC lag monitoring
SELECT 
    table_name,
    last_watermark,
    current_timestamp,
    lag_minutes,
    extraction_status
FROM cdc_lag_view
WHERE lag_minutes > 5;
```

### Alerting Rules

| Condition | Action | Recipients |
|-----------|--------|------------|
| **CDC lag >10 minutes** | Email + Phone | On-call Engineer |
| **Extraction error rate >5%** | Email + Slack | Operations Team |
| **Watermark drift detected** | Email + Phone | On-call Engineer |
| **S3 upload failures >10** | Email + Slack | Operations Team |

---

## Troubleshooting

### Common Issues

#### Issue 1: CDC Lag Exceeding Target
**Symptoms:** CDC lag >5 minutes, data not being extracted
**Resolution:**
1. Check extraction logs: `tail -f logs/cdc/cdc_extract.log`
2. Restart extraction: `python scripts/cdc/cdc_extract.py --restart`
3. Check Teradata resources: `python scripts/monitoring/td_resource_check.py`
4. Optimize extraction queries: Review and optimize CDC queries

#### Issue 2: Watermark Drift
**Symptoms:** Missing data, watermark inconsistent with source
**Resolution:**
1. Check watermark consistency: `python scripts/cdc/cdc_watermark.py --check-drift`
2. Reset watermark: `python scripts/cdc/cdc_watermark.py --reset-watermark --table table1`
3. Re-extract missing data: `python scripts/cdc/cdc_extract.py --backfill --table table1`

#### Issue 3: Large Delta Volume
**Symptoms:** Extraction taking too long, timeout errors
**Resolution:**
1. Check delta volume: `python scripts/cdc/cdc_extract.py --check-delta-volume`
2. Optimize extraction queries: Add filters, use indexes
3. Increase parallelism: Adjust `--parallel` parameter
4. Split large extractions: Extract in smaller batches

#### Issue 4: S3 Upload Failures
**Symptoms:** Files not appearing in S3, upload errors
**Resolution:**
1. Check S3 permissions: `aws s3 ls s3://bucket/cdc-delta/`
2. Retry failed uploads: `python scripts/cdc/s3_uploader.py --retry-failed`
3. Check network connectivity: `ping s3-endpoint`
4. Verify S3 bucket capacity: `aws s3 ls s3://bucket/ --recursive --summarize`

---

## Watermark Management

### Watermark Operations

#### Check Current Watermarks
```bash
# List all watermarks
python scripts/cdc/cdc_watermark.py --list-watermarks

# Check specific table watermark
python scripts/cdc/cdc_watermark.py --get-watermark --table table1
```

#### Update Watermarks
```bash
# Update watermark for specific table
python scripts/cdc/cdc_watermark.py --update-watermark --table table1 --timestamp "2024-01-15 10:30:00"

# Update all watermarks
python scripts/cdc/cdc_watermark.py --update-all-watermarks
```

#### Reset Watermarks
```bash
# Reset watermark for specific table
python scripts/cdc/cdc_watermark.py --reset-watermark --table table1

# Reset all watermarks
python scripts/cdc/cdc_watermark.py --reset-all-watermarks
```

### Watermark Validation

#### Consistency Check
```bash
# Check watermark consistency
python scripts/cdc/cdc_watermark.py --check-consistency

# Validate watermark against source
python scripts/cdc/cdc_watermark.py --validate-against-source
```

#### Drift Detection
```bash
# Check for watermark drift
python scripts/cdc/cdc_watermark.py --check-drift

# Generate drift report
python scripts/cdc/cdc_watermark.py --drift-report
```

---

## Performance Optimization

### Extraction Optimization

#### Query Optimization
```sql
-- Optimized CDC extraction query
SELECT *
FROM source_table
WHERE last_update_ts > :watermark
  AND last_update_ts <= :current_timestamp
ORDER BY last_update_ts
LIMIT 10000;
```

#### Parallelism Configuration
```bash
# Configure extraction parallelism
python scripts/cdc/cdc_extract.py --parallel 5 --batch-size 10000

# Optimize for large tables
python scripts/cdc/cdc_extract.py --parallel 10 --batch-size 5000
```

### S3 Upload Optimization

#### Upload Configuration
```bash
# Configure S3 upload settings
python scripts/cdc/s3_uploader.py --multipart --chunk-size 64MB --parallel 5

# Optimize for large files
python scripts/cdc/s3_uploader.py --multipart --chunk-size 128MB --parallel 10
```

---

## Rollback Procedures

### CDC Rollback
```bash
# Stop CDC extraction
python scripts/cdc/cdc_extract.py --stop

# Rollback watermarks
python scripts/cdc/cdc_watermark.py --rollback-watermarks

# Clean up CDC files
aws s3 rm s3://bucket/cdc-delta/ --recursive
```

### Partial Rollback
```bash
# Rollback specific table
python scripts/cdc/cdc_extract.py --rollback-table table1

# Reset specific watermark
python scripts/cdc/cdc_watermark.py --reset-watermark --table table1
```

---

## Success Criteria

### Extraction Completion
- [ ] All tables extracted successfully
- [ ] Watermarks updated correctly
- [ ] CDC manifests generated
- [ ] No critical errors in logs
- [ ] S3 files uploaded successfully

### Performance Targets
- [ ] CDC lag <5 minutes
- [ ] Extraction throughput >1000 records/second
- [ ] Error rate <1%
- [ ] Watermark consistency 100%
- [ ] S3 upload success rate >99%

### Quality Targets
- [ ] No data loss detected
- [ ] Watermark accuracy validated
- [ ] Delta data integrity verified
- [ ] All business rules validated
- [ ] CDC ready for Snowflake apply

---

## Post-Execution

### Documentation
- [ ] CDC extraction summary archived
- [ ] Logs archived to S3
- [ ] Issues and resolutions documented
- [ ] Performance metrics recorded
- [ ] Lessons learned captured

### Handover
- [ ] CDC status communicated to stakeholders
- [ ] Next phase (Snowflake apply) prepared
- [ ] Monitoring and alerting configured
- [ ] Support team briefed
- [ ] Documentation updated

---

## Emergency Contacts

| Role | Name | Phone | Email |
|------|------|-------|-------|
| **On-call Engineer** | [NAME] | [PHONE] | [EMAIL] |
| **Operations Manager** | [NAME] | [PHONE] | [EMAIL] |
| **Database Administrator** | [NAME] | [PHONE] | [EMAIL] |
| **Project Manager** | [NAME] | [PHONE] | [EMAIL] |

---

**Document Version:** 1.0  
**Last Updated:** [DATE]  
**Next Review:** [DATE]
