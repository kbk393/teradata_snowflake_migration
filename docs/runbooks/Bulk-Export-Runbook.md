# Bulk Export Runbook

**Purpose:** Execute bulk data export from Teradata to S3  
**Duration:** 2-4 hours for 5TB  
**Prerequisites:** Schema migration complete, S3 staging ready  

---

## Pre-Execution Checklist

### Environment Validation
- [ ] Teradata connectivity verified
- [ ] S3 bucket and permissions configured
- [ ] Snowflake staging areas ready
- [ ] Export scripts tested and validated
- [ ] Monitoring and alerting configured
- [ ] Backup procedures in place

### Resource Validation
- [ ] Sufficient disk space on export servers
- [ ] Network bandwidth adequate (≥1 Gbps)
- [ ] Teradata resources available
- [ ] S3 storage quota sufficient
- [ ] Export workers configured and tested

### Data Validation
- [ ] Source data quality assessed
- [ ] Table dependencies mapped
- [ ] Export order determined
- [ ] Partitioning strategy defined
- [ ] Compression settings optimized

---

## Execution Steps

### Step 1: Pre-Export Validation

#### 1.1 Connectivity Test
```bash
# Test Teradata connectivity
python scripts/utilities/connectivity_test.py --source teradata

# Test S3 connectivity
python scripts/utilities/connectivity_test.py --target s3

# Test Snowflake connectivity
python scripts/utilities/connectivity_test.py --target snowflake
```

#### 1.2 Resource Check
```bash
# Check available disk space
df -h /export/staging

# Check network bandwidth
iperf3 -c s3-endpoint

# Check Teradata resources
python scripts/monitoring/td_resource_check.py
```

#### 1.3 Data Validation
```bash
# Validate source data counts
python scripts/validation/validate_counts.py --source teradata --tables all

# Check for data quality issues
python scripts/validation/data_profiler.py --tables all --output quality_report.json
```

### Step 2: Export Execution

#### 2.1 Start Export Workers
```bash
# Start bulk export orchestration
python scripts/bulk_export/export_worker.py --config config/export_config.json --tables all --parallel 10

# Monitor export progress
python scripts/monitoring/export_monitor.py --real-time
```

#### 2.2 Monitor Export Progress

**Key Metrics to Monitor:**
- Export throughput (MB/s)
- Error rates
- Disk space usage
- Network utilization
- Teradata resource usage

**Monitoring Commands:**
```bash
# Real-time progress monitoring
python scripts/monitoring/export_monitor.py --real-time

# Check export logs
tail -f logs/bulk_export/export_worker.log

# Monitor S3 upload progress
aws s3 ls s3://bucket/bulk-load/ --recursive --summarize
```

#### 2.3 Handle Export Issues

**Common Issues and Resolutions:**

| Issue | Symptoms | Resolution |
|-------|----------|------------|
| **Connection Timeout** | Export workers failing | Restart workers, check network |
| **Disk Space Full** | Export failing | Clean up temp files, add storage |
| **Memory Issues** | Workers crashing | Reduce parallelism, increase memory |
| **Network Issues** | Slow uploads | Check bandwidth, retry failed uploads |

**Issue Resolution Commands:**
```bash
# Restart failed workers
python scripts/bulk_export/export_worker.py --restart-failed

# Clean up temporary files
python scripts/utilities/cleanup.py --temp-files

# Retry failed uploads
python scripts/bulk_export/s3_uploader.py --retry-failed
```

### Step 3: Export Validation

#### 3.1 File Validation
```bash
# Validate exported files
python scripts/validation/validate_files.py --s3-prefix s3://bucket/bulk-load/

# Check file integrity
python scripts/validation/validate_checksums.py --source teradata --target s3
```

#### 3.2 Manifest Validation
```bash
# Validate export manifests
python scripts/validation/validate_manifests.py --manifest-dir s3://bucket/manifests/

# Check for missing files
python scripts/validation/check_missing_files.py --manifest-dir s3://bucket/manifests/
```

### Step 4: Post-Export Tasks

#### 4.1 Generate Export Summary
```bash
# Generate export summary report
python scripts/utilities/export_summary.py --output export_summary.json

# Create export manifest
python scripts/bulk_export/manifest_writer.py --output s3://bucket/manifests/export_manifest.json
```

#### 4.2 Cleanup
```bash
# Clean up temporary files
python scripts/utilities/cleanup.py --temp-files --logs

# Archive export logs
python scripts/utilities/archive_logs.py --source logs/bulk_export/ --target s3://bucket/logs/
```

---

## Monitoring and Alerting

### Real-Time Monitoring

**Key Metrics:**
- Export throughput (target: ≥1 Gbps)
- Error rate (target: <1%)
- Disk space usage (alert: >80%)
- Network utilization (alert: >90%)
- Teradata resource usage (alert: >80%)

**Monitoring Dashboard:**
```sql
-- Export progress monitoring
SELECT 
    table_name,
    total_size_mb,
    exported_size_mb,
    export_percentage,
    estimated_completion_time
FROM export_progress_view
WHERE export_status = 'RUNNING';
```

### Alerting Rules

| Condition | Action | Recipients |
|-----------|--------|------------|
| **Export throughput <500 Mbps** | Email + Slack | Operations Team |
| **Error rate >5%** | Email + Phone | On-call Engineer |
| **Disk space >90%** | Email + Slack | Operations Team |
| **Export stalled >30 min** | Email + Phone | On-call Engineer |

---

## Troubleshooting

### Common Issues

#### Issue 1: Export Workers Failing
**Symptoms:** Workers crashing, export not progressing
**Resolution:**
1. Check worker logs: `tail -f logs/bulk_export/worker_*.log`
2. Restart failed workers: `python scripts/bulk_export/export_worker.py --restart-failed`
3. Check resource usage: `python scripts/monitoring/resource_monitor.py`

#### Issue 2: Slow Export Performance
**Symptoms:** Export throughput below target
**Resolution:**
1. Check network bandwidth: `iperf3 -c s3-endpoint`
2. Optimize parallelism: Adjust `--parallel` parameter
3. Check Teradata resources: `python scripts/monitoring/td_resource_check.py`

#### Issue 3: S3 Upload Failures
**Symptoms:** Files not appearing in S3
**Resolution:**
1. Check S3 permissions: `aws s3 ls s3://bucket/`
2. Retry failed uploads: `python scripts/bulk_export/s3_uploader.py --retry-failed`
3. Check network connectivity: `ping s3-endpoint`

#### Issue 4: Data Quality Issues
**Symptoms:** Validation failures, checksum mismatches
**Resolution:**
1. Re-run data quality assessment: `python scripts/validation/data_profiler.py`
2. Check source data: `python scripts/validation/validate_counts.py --source teradata`
3. Re-export affected tables: `python scripts/bulk_export/export_worker.py --tables affected_tables`

---

## Rollback Procedures

### Export Rollback
```bash
# Stop all export workers
python scripts/bulk_export/export_worker.py --stop-all

# Clean up exported files
aws s3 rm s3://bucket/bulk-load/ --recursive

# Restart from checkpoint
python scripts/bulk_export/export_worker.py --resume-from-checkpoint
```

### Partial Rollback
```bash
# Rollback specific tables
python scripts/bulk_export/export_worker.py --rollback-tables table1,table2

# Clean up specific table files
aws s3 rm s3://bucket/bulk-load/schema/table1/ --recursive
```

---

## Success Criteria

### Export Completion
- [ ] All tables exported successfully
- [ ] Export manifests generated
- [ ] File integrity validated
- [ ] Export summary report created
- [ ] No critical errors in logs

### Performance Targets
- [ ] Export throughput ≥1 Gbps
- [ ] Error rate <1%
- [ ] Export completed within 4 hours
- [ ] All files uploaded to S3
- [ ] Manifests accurate and complete

### Quality Targets
- [ ] Data integrity validated
- [ ] Checksums match
- [ ] No data loss detected
- [ ] All business rules validated
- [ ] Export ready for Snowflake loading

---

## Post-Execution

### Documentation
- [ ] Export summary report archived
- [ ] Logs archived to S3
- [ ] Issues and resolutions documented
- [ ] Performance metrics recorded
- [ ] Lessons learned captured

### Handover
- [ ] Export status communicated to stakeholders
- [ ] Next phase (Snowflake loading) prepared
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
