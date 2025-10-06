# CDC Apply Runbook

**Purpose:** Apply Change Data Capture (CDC) changes to Snowflake  
**Frequency:** Every 15 minutes (configurable)  
**Duration:** 2-5 minutes per cycle  

---

## Pre-Execution Checklist

### Environment Validation
- [ ] Snowflake connectivity verified
- [ ] S3 CDC staging area accessible
- [ ] Target tables ready in Snowflake
- [ ] CDC apply scripts tested
- [ ] Monitoring and alerting configured
- [ ] Error handling procedures defined

### Data Validation
- [ ] CDC files available in S3
- [ ] Target table schemas match
- [ ] MERGE statements validated
- [ ] Data quality checks configured
- [ ] Rollback procedures tested

### Configuration Validation
- [ ] CDC apply schedule configured
- [ ] MERGE templates validated
- [ ] Error retry logic configured
- [ ] Logging and monitoring enabled
- [ ] Alerting thresholds set

---

## Execution Steps

### Step 1: Pre-Apply Validation

#### 1.1 Connectivity Test
```bash
# Test Snowflake connectivity
python scripts/utilities/connectivity_test.py --target snowflake

# Test S3 connectivity
python scripts/utilities/connectivity_test.py --target s3

# Test CDC file access
python scripts/cdc/cdc_manifest.py --test-access
```

#### 1.2 CDC File Validation
```bash
# Check CDC files in S3
aws s3 ls s3://bucket/cdc-delta/ --recursive

# Validate CDC manifest
python scripts/cdc/cdc_manifest.py --validate-manifest

# Check file integrity
python scripts/validation/validate_checksums.py --source s3 --target s3 --prefix cdc-delta/
```

#### 1.3 Target Table Validation
```sql
-- Check target table status
SELECT 
    table_name,
    row_count,
    last_modified,
    table_status
FROM information_schema.tables
WHERE table_schema = 'PROD'
  AND table_name IN ('table1', 'table2');
```

### Step 2: CDC Apply Execution

#### 2.1 Start CDC Apply
```bash
# Start CDC apply for all tables
python scripts/cdc/cdc_apply_scheduler.py --config config/cdc_apply_config.json --tables all

# Start CDC apply for specific tables
python scripts/cdc/cdc_apply_scheduler.py --config config/cdc_apply_config.json --tables table1,table2
```

#### 2.2 Monitor Apply Progress

**Key Metrics to Monitor:**
- Apply throughput (records/second)
- MERGE success rate
- Error rates
- Snowflake credit usage
- Apply lag

**Monitoring Commands:**
```bash
# Real-time CDC apply monitoring
python scripts/monitoring/cdc_lag_monitor.py --real-time --apply

# Check CDC apply logs
tail -f logs/cdc/cdc_apply.log

# Monitor Snowflake query history
python scripts/monitoring/snowflake_credits_monitor.py --real-time
```

#### 2.3 Handle Apply Issues

**Common Issues and Resolutions:**

| Issue | Symptoms | Resolution |
|-------|----------|------------|
| **MERGE Failures** | Apply failing, errors in logs | Check data quality, fix MERGE statements |
| **Connection Timeout** | Apply failing, timeout errors | Restart apply, check network |
| **Data Quality Issues** | Validation failures | Fix data quality, re-apply |
| **Credit Exhaustion** | Apply failing, credit errors | Scale warehouse, optimize queries |

**Issue Resolution Commands:**
```bash
# Restart failed applies
python scripts/cdc/cdc_apply_scheduler.py --restart-failed

# Retry specific table apply
python scripts/cdc/cdc_apply_scheduler.py --retry-table table1

# Check apply status
python scripts/cdc/cdc_apply_scheduler.py --status
```

### Step 3: Data Validation

#### 3.1 Apply Validation
```sql
-- Validate apply results
SELECT 
    table_name,
    operation_type,
    records_processed,
    success_count,
    error_count
FROM cdc_apply_summary
WHERE apply_date = CURRENT_DATE();
```

#### 3.2 Data Quality Check
```bash
# Run data quality checks
python scripts/validation/validate_counts.py --source s3 --target snowflake --tables all

# Check data integrity
python scripts/validation/validate_checksums.py --source s3 --target snowflake --prefix cdc-delta/
```

#### 3.3 Business Rule Validation
```sql
-- Validate business rules
SELECT 
    rule_name,
    violation_count,
    violation_percentage,
    status
FROM business_rule_validation
WHERE validation_date = CURRENT_DATE();
```

### Step 4: Post-Apply Tasks

#### 4.1 Generate Apply Summary
```bash
# Generate apply summary report
python scripts/utilities/apply_summary.py --output apply_summary.json

# Create apply manifest
python scripts/cdc/cdc_manifest.py --output s3://bucket/manifests/apply_manifest.json
```

#### 4.2 Cleanup
```bash
# Clean up processed CDC files
python scripts/utilities/cleanup.py --cdc-files --processed

# Archive apply logs
python scripts/utilities/archive_logs.py --source logs/cdc/ --target s3://bucket/logs/
```

---

## Monitoring and Alerting

### Real-Time Monitoring

**Key Metrics:**
- Apply lag (target: <5 minutes)
- Apply throughput (target: >1000 records/second)
- MERGE success rate (target: >99%)
- Error rate (target: <1%)
- Snowflake credit usage (target: <10 credits/hour)

**Monitoring Dashboard:**
```sql
-- CDC apply monitoring
SELECT 
    table_name,
    last_apply_time,
    current_timestamp,
    apply_lag_minutes,
    apply_status
FROM cdc_apply_lag_view
WHERE apply_lag_minutes > 5;
```

### Alerting Rules

| Condition | Action | Recipients |
|-----------|--------|------------|
| **Apply lag >10 minutes** | Email + Phone | On-call Engineer |
| **MERGE success rate <95%** | Email + Slack | Operations Team |
| **Apply error rate >5%** | Email + Phone | On-call Engineer |
| **Credit usage >20/hour** | Email + Slack | Operations Team |

---

## Troubleshooting

### Common Issues

#### Issue 1: MERGE Failures
**Symptoms:** Apply failing, MERGE errors in logs
**Resolution:**
1. Check MERGE logs: `tail -f logs/cdc/merge_*.log`
2. Validate data quality: `python scripts/validation/data_profiler.py --tables affected_tables`
3. Fix MERGE statements: Review and update MERGE templates
4. Re-apply failed changes: `python scripts/cdc/cdc_apply_scheduler.py --retry-failed`

#### Issue 2: Apply Lag Exceeding Target
**Symptoms:** Apply lag >5 minutes, data not being applied
**Resolution:**
1. Check apply logs: `tail -f logs/cdc/cdc_apply.log`
2. Restart apply: `python scripts/cdc/cdc_apply_scheduler.py --restart`
3. Check Snowflake resources: `python scripts/monitoring/snowflake_credits_monitor.py`
4. Optimize MERGE queries: Review and optimize MERGE statements

#### Issue 3: Data Quality Issues
**Symptoms:** Validation failures, data integrity issues
**Resolution:**
1. Check data quality: `python scripts/validation/data_profiler.py --tables affected_tables`
2. Fix data quality issues: Apply data cleansing rules
3. Re-apply changes: `python scripts/cdc/cdc_apply_scheduler.py --retry-table table1`
4. Validate business rules: Run business rule validation

#### Issue 4: Snowflake Credit Exhaustion
**Symptoms:** Apply failing, credit limit exceeded
**Resolution:**
1. Check credit usage: `python scripts/monitoring/snowflake_credits_monitor.py`
2. Scale warehouse: `ALTER WAREHOUSE MIG_CDC_WH SET WAREHOUSE_SIZE = MEDIUM;`
3. Optimize queries: Review and optimize MERGE statements
4. Schedule apply during off-peak hours: Adjust apply schedule

---

## MERGE Statement Management

### MERGE Template Validation

#### Standard MERGE Template
```sql
-- Standard CDC MERGE template
MERGE INTO target_table t
USING (
    SELECT * FROM @cdc_stage
    WHERE metadata$filename LIKE '%table1%'
      AND metadata$file_row_number > 0
) s
ON t.primary_key = s.primary_key
WHEN MATCHED AND s.operation_type = 'D' THEN DELETE
WHEN MATCHED AND s.operation_type IN ('U', 'I') THEN UPDATE SET
    column1 = s.column1,
    column2 = s.column2,
    last_update_ts = s.last_update_ts
WHEN NOT MATCHED AND s.operation_type IN ('I', 'U') THEN INSERT (
    primary_key,
    column1,
    column2,
    last_update_ts
) VALUES (
    s.primary_key,
    s.column1,
    s.column2,
    s.last_update_ts
);
```

#### MERGE Validation
```bash
# Validate MERGE templates
python scripts/cdc/merge_templates.py --validate-templates

# Test MERGE statements
python scripts/cdc/merge_templates.py --test-merge --table table1
```

### MERGE Optimization

#### Performance Optimization
```sql
-- Optimized MERGE with clustering
MERGE INTO target_table t
USING (
    SELECT * FROM @cdc_stage
    WHERE metadata$filename LIKE '%table1%'
      AND metadata$file_row_number > 0
) s
ON t.primary_key = s.primary_key
WHEN MATCHED AND s.operation_type = 'D' THEN DELETE
WHEN MATCHED AND s.operation_type IN ('U', 'I') THEN UPDATE SET
    column1 = s.column1,
    column2 = s.column2,
    last_update_ts = s.last_update_ts
WHEN NOT MATCHED AND s.operation_type IN ('I', 'U') THEN INSERT (
    primary_key,
    column1,
    column2,
    last_update_ts
) VALUES (
    s.primary_key,
    s.column1,
    s.column2,
    s.last_update_ts
);
```

---

## Performance Optimization

### Apply Optimization

#### Query Optimization
```sql
-- Optimized CDC apply query
SELECT 
    operation_type,
    COUNT(*) as record_count
FROM @cdc_stage
WHERE metadata$filename LIKE '%table1%'
GROUP BY operation_type;
```

#### Parallelism Configuration
```bash
# Configure apply parallelism
python scripts/cdc/cdc_apply_scheduler.py --parallel 5 --batch-size 10000

# Optimize for large tables
python scripts/cdc/cdc_apply_scheduler.py --parallel 10 --batch-size 5000
```

### Snowflake Optimization

#### Warehouse Scaling
```sql
-- Scale warehouse for CDC apply
ALTER WAREHOUSE MIG_CDC_WH SET WAREHOUSE_SIZE = MEDIUM;

-- Auto-scale warehouse
ALTER WAREHOUSE MIG_CDC_WH SET 
    MIN_CLUSTER_COUNT = 1,
    MAX_CLUSTER_COUNT = 4,
    SCALING_POLICY = ECONOMY;
```

#### Clustering Optimization
```sql
-- Optimize clustering for CDC apply
ALTER TABLE target_table CLUSTER BY (primary_key, last_update_ts);
```

---

## Rollback Procedures

### CDC Apply Rollback
```bash
# Stop CDC apply
python scripts/cdc/cdc_apply_scheduler.py --stop

# Rollback to previous state
python scripts/cdc/cdc_apply_scheduler.py --rollback

# Clean up applied changes
python scripts/cdc/cdc_apply_scheduler.py --cleanup
```

### Partial Rollback
```bash
# Rollback specific table
python scripts/cdc/cdc_apply_scheduler.py --rollback-table table1

# Rollback specific time range
python scripts/cdc/cdc_apply_scheduler.py --rollback-time "2024-01-15 10:30:00"
```

---

## Success Criteria

### Apply Completion
- [ ] All CDC changes applied successfully
- [ ] MERGE statements executed without errors
- [ ] Data validation passed
- [ ] No critical errors in logs
- [ ] Apply summary generated

### Performance Targets
- [ ] Apply lag <5 minutes
- [ ] Apply throughput >1000 records/second
- [ ] MERGE success rate >99%
- [ ] Error rate <1%
- [ ] Snowflake credit usage <10 credits/hour

### Quality Targets
- [ ] Data integrity validated
- [ ] Business rules validated
- [ ] No data loss detected
- [ ] All changes applied correctly
- [ ] CDC apply ready for next cycle

---

## Post-Execution

### Documentation
- [ ] CDC apply summary archived
- [ ] Logs archived to S3
- [ ] Issues and resolutions documented
- [ ] Performance metrics recorded
- [ ] Lessons learned captured

### Handover
- [ ] CDC apply status communicated to stakeholders
- [ ] Next cycle prepared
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
