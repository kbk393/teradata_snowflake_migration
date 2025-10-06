-- CDC Monitoring Dashboard
-- Purpose: Monitor CDC lag, performance, and health
-- Usage: Execute in Snowflake for real-time CDC monitoring

-- =============================================
-- CDC Lag Monitoring
-- =============================================

-- Current CDC lag by table
CREATE OR REPLACE VIEW cdc_lag_monitoring AS
SELECT 
    table_name,
    last_watermark,
    current_timestamp() as current_time,
    DATEDIFF('minute', last_watermark, current_timestamp()) as lag_minutes,
    CASE 
        WHEN lag_minutes <= 5 THEN 'GREEN'
        WHEN lag_minutes <= 10 THEN 'YELLOW'
        ELSE 'RED'
    END as status,
    last_extraction_time,
    last_apply_time
FROM (
    SELECT 
        table_name,
        MAX(watermark_timestamp) as last_watermark,
        MAX(extraction_time) as last_extraction_time,
        MAX(apply_time) as last_apply_time
    FROM cdc_watermark_log
    WHERE extraction_date = CURRENT_DATE()
    GROUP BY table_name
);

-- CDC lag summary
CREATE OR REPLACE VIEW cdc_lag_summary AS
SELECT 
    COUNT(*) as total_tables,
    SUM(CASE WHEN status = 'GREEN' THEN 1 ELSE 0 END) as green_tables,
    SUM(CASE WHEN status = 'YELLOW' THEN 1 ELSE 0 END) as yellow_tables,
    SUM(CASE WHEN status = 'RED' THEN 1 ELSE 0 END) as red_tables,
    AVG(lag_minutes) as avg_lag_minutes,
    MAX(lag_minutes) as max_lag_minutes
FROM cdc_lag_monitoring;

-- =============================================
-- CDC Performance Monitoring
-- =============================================

-- CDC extraction performance
CREATE OR REPLACE VIEW cdc_extraction_performance AS
SELECT 
    table_name,
    extraction_date,
    extraction_hour,
    records_extracted,
    extraction_duration_seconds,
    records_per_second,
    CASE 
        WHEN records_per_second >= 1000 THEN 'GREEN'
        WHEN records_per_second >= 500 THEN 'YELLOW'
        ELSE 'RED'
    END as performance_status
FROM (
    SELECT 
        table_name,
        DATE(extraction_time) as extraction_date,
        HOUR(extraction_time) as extraction_hour,
        records_processed as records_extracted,
        DATEDIFF('second', extraction_start_time, extraction_end_time) as extraction_duration_seconds,
        records_processed / NULLIF(DATEDIFF('second', extraction_start_time, extraction_end_time), 0) as records_per_second
    FROM cdc_extraction_log
    WHERE extraction_date >= CURRENT_DATE() - 7
);

-- CDC apply performance
CREATE OR REPLACE VIEW cdc_apply_performance AS
SELECT 
    table_name,
    apply_date,
    apply_hour,
    records_applied,
    apply_duration_seconds,
    records_per_second,
    merge_success_rate,
    CASE 
        WHEN merge_success_rate >= 99 AND records_per_second >= 1000 THEN 'GREEN'
        WHEN merge_success_rate >= 95 AND records_per_second >= 500 THEN 'YELLOW'
        ELSE 'RED'
    END as performance_status
FROM (
    SELECT 
        table_name,
        DATE(apply_time) as apply_date,
        HOUR(apply_time) as apply_hour,
        records_processed as records_applied,
        DATEDIFF('second', apply_start_time, apply_end_time) as apply_duration_seconds,
        records_processed / NULLIF(DATEDIFF('second', apply_start_time, apply_end_time), 0) as records_per_second,
        (successful_merges * 100.0 / NULLIF(total_merges, 0)) as merge_success_rate
    FROM cdc_apply_log
    WHERE apply_date >= CURRENT_DATE() - 7
);

-- =============================================
-- CDC Error Monitoring
-- =============================================

-- CDC extraction errors
CREATE OR REPLACE VIEW cdc_extraction_errors AS
SELECT 
    table_name,
    error_date,
    error_hour,
    error_type,
    error_count,
    error_message,
    CASE 
        WHEN error_count <= 5 THEN 'GREEN'
        WHEN error_count <= 20 THEN 'YELLOW'
        ELSE 'RED'
    END as error_status
FROM cdc_extraction_error_log
WHERE error_date >= CURRENT_DATE() - 7;

-- CDC apply errors
CREATE OR REPLACE VIEW cdc_apply_errors AS
SELECT 
    table_name,
    error_date,
    error_hour,
    error_type,
    error_count,
    error_message,
    CASE 
        WHEN error_count <= 5 THEN 'GREEN'
        WHEN error_count <= 20 THEN 'YELLOW'
        ELSE 'RED'
    END as error_status
FROM cdc_apply_error_log
WHERE error_date >= CURRENT_DATE() - 7;

-- =============================================
-- CDC Data Quality Monitoring
-- =============================================

-- CDC data quality metrics
CREATE OR REPLACE VIEW cdc_data_quality AS
SELECT 
    table_name,
    quality_check_date,
    total_records,
    valid_records,
    invalid_records,
    quality_score,
    CASE 
        WHEN quality_score >= 95 THEN 'GREEN'
        WHEN quality_score >= 90 THEN 'YELLOW'
        ELSE 'RED'
    END as quality_status
FROM (
    SELECT 
        table_name,
        DATE(quality_check_time) as quality_check_date,
        total_records,
        valid_records,
        invalid_records,
        (valid_records * 100.0 / NULLIF(total_records, 0)) as quality_score
    FROM cdc_quality_log
    WHERE quality_check_date >= CURRENT_DATE() - 7
);

-- =============================================
-- CDC Resource Usage Monitoring
-- =============================================

-- CDC credit usage
CREATE OR REPLACE VIEW cdc_credit_usage AS
SELECT 
    table_name,
    usage_date,
    usage_hour,
    credits_used,
    warehouse_size,
    credits_per_hour,
    CASE 
        WHEN credits_per_hour <= 5 THEN 'GREEN'
        WHEN credits_per_hour <= 10 THEN 'YELLOW'
        ELSE 'RED'
    END as usage_status
FROM (
    SELECT 
        table_name,
        DATE(query_start_time) as usage_date,
        HOUR(query_start_time) as usage_hour,
        credits_used,
        warehouse_size,
        credits_used / NULLIF(DATEDIFF('hour', query_start_time, query_end_time), 0) as credits_per_hour
    FROM cdc_query_log
    WHERE usage_date >= CURRENT_DATE() - 7
);

-- =============================================
-- CDC Health Dashboard
-- =============================================

-- Overall CDC health status
CREATE OR REPLACE VIEW cdc_health_dashboard AS
SELECT 
    'CDC Lag' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM cdc_lag_monitoring WHERE status = 'RED') > 0 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM cdc_lag_monitoring WHERE status = 'YELLOW') > 0 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM cdc_lag_monitoring WHERE status = 'RED') as red_count,
    (SELECT COUNT(*) FROM cdc_lag_monitoring WHERE status = 'YELLOW') as yellow_count,
    (SELECT COUNT(*) FROM cdc_lag_monitoring WHERE status = 'GREEN') as green_count

UNION ALL

SELECT 
    'CDC Performance' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM cdc_extraction_performance WHERE performance_status = 'RED') > 0 
          OR (SELECT COUNT(*) FROM cdc_apply_performance WHERE performance_status = 'RED') > 0 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM cdc_extraction_performance WHERE performance_status = 'YELLOW') > 0 
          OR (SELECT COUNT(*) FROM cdc_apply_performance WHERE performance_status = 'YELLOW') > 0 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM cdc_extraction_performance WHERE performance_status = 'RED') + 
    (SELECT COUNT(*) FROM cdc_apply_performance WHERE performance_status = 'RED') as red_count,
    (SELECT COUNT(*) FROM cdc_extraction_performance WHERE performance_status = 'YELLOW') + 
    (SELECT COUNT(*) FROM cdc_apply_performance WHERE performance_status = 'YELLOW') as yellow_count,
    (SELECT COUNT(*) FROM cdc_extraction_performance WHERE performance_status = 'GREEN') + 
    (SELECT COUNT(*) FROM cdc_apply_performance WHERE performance_status = 'GREEN') as green_count

UNION ALL

SELECT 
    'CDC Errors' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM cdc_extraction_errors WHERE error_status = 'RED') > 0 
          OR (SELECT COUNT(*) FROM cdc_apply_errors WHERE error_status = 'RED') > 0 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM cdc_extraction_errors WHERE error_status = 'YELLOW') > 0 
          OR (SELECT COUNT(*) FROM cdc_apply_errors WHERE error_status = 'YELLOW') > 0 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM cdc_extraction_errors WHERE error_status = 'RED') + 
    (SELECT COUNT(*) FROM cdc_apply_errors WHERE error_status = 'RED') as red_count,
    (SELECT COUNT(*) FROM cdc_extraction_errors WHERE error_status = 'YELLOW') + 
    (SELECT COUNT(*) FROM cdc_apply_errors WHERE error_status = 'YELLOW') as yellow_count,
    (SELECT COUNT(*) FROM cdc_extraction_errors WHERE error_status = 'GREEN') + 
    (SELECT COUNT(*) FROM cdc_apply_errors WHERE error_status = 'GREEN') as green_count

UNION ALL

SELECT 
    'CDC Data Quality' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM cdc_data_quality WHERE quality_status = 'RED') > 0 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM cdc_data_quality WHERE quality_status = 'YELLOW') > 0 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM cdc_data_quality WHERE quality_status = 'RED') as red_count,
    (SELECT COUNT(*) FROM cdc_data_quality WHERE quality_status = 'YELLOW') as yellow_count,
    (SELECT COUNT(*) FROM cdc_data_quality WHERE quality_status = 'GREEN') as green_count

UNION ALL

SELECT 
    'CDC Resource Usage' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM cdc_credit_usage WHERE usage_status = 'RED') > 0 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM cdc_credit_usage WHERE usage_status = 'YELLOW') > 0 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM cdc_credit_usage WHERE usage_status = 'RED') as red_count,
    (SELECT COUNT(*) FROM cdc_credit_usage WHERE usage_status = 'YELLOW') as yellow_count,
    (SELECT COUNT(*) FROM cdc_credit_usage WHERE usage_status = 'GREEN') as green_count;

-- =============================================
-- CDC Alerting Queries
-- =============================================

-- Critical CDC alerts
CREATE OR REPLACE VIEW cdc_critical_alerts AS
SELECT 
    'CDC_LAG_CRITICAL' as alert_type,
    table_name,
    lag_minutes,
    'CDC lag exceeds 10 minutes' as alert_message,
    current_timestamp() as alert_time
FROM cdc_lag_monitoring
WHERE lag_minutes > 10

UNION ALL

SELECT 
    'CDC_ERROR_CRITICAL' as alert_type,
    table_name,
    error_count,
    'CDC error count exceeds 20' as alert_message,
    current_timestamp() as alert_time
FROM cdc_extraction_errors
WHERE error_count > 20

UNION ALL

SELECT 
    'CDC_QUALITY_CRITICAL' as alert_type,
    table_name,
    quality_score,
    'CDC data quality below 90%' as alert_message,
    current_timestamp() as alert_time
FROM cdc_data_quality
WHERE quality_score < 90;

-- =============================================
-- CDC Trend Analysis
-- =============================================

-- CDC lag trends
CREATE OR REPLACE VIEW cdc_lag_trends AS
SELECT 
    table_name,
    DATE(extraction_time) as trend_date,
    AVG(DATEDIFF('minute', watermark_timestamp, extraction_time)) as avg_lag_minutes,
    MAX(DATEDIFF('minute', watermark_timestamp, extraction_time)) as max_lag_minutes,
    MIN(DATEDIFF('minute', watermark_timestamp, extraction_time)) as min_lag_minutes
FROM cdc_watermark_log
WHERE extraction_date >= CURRENT_DATE() - 30
GROUP BY table_name, DATE(extraction_time)
ORDER BY trend_date DESC;

-- CDC performance trends
CREATE OR REPLACE VIEW cdc_performance_trends AS
SELECT 
    table_name,
    DATE(extraction_time) as trend_date,
    AVG(records_processed / NULLIF(DATEDIFF('second', extraction_start_time, extraction_end_time), 0)) as avg_records_per_second,
    MAX(records_processed / NULLIF(DATEDIFF('second', extraction_start_time, extraction_end_time), 0)) as max_records_per_second,
    MIN(records_processed / NULLIF(DATEDIFF('second', extraction_start_time, extraction_end_time), 0)) as min_records_per_second
FROM cdc_extraction_log
WHERE extraction_date >= CURRENT_DATE() - 30
GROUP BY table_name, DATE(extraction_time)
ORDER BY trend_date DESC;

-- =============================================
-- Usage Instructions
-- =============================================

/*
USAGE INSTRUCTIONS:

1. Execute all views to create the monitoring dashboard
2. Use the following queries for monitoring:

   -- Check overall CDC health
   SELECT * FROM cdc_health_dashboard;

   -- Check CDC lag status
   SELECT * FROM cdc_lag_monitoring;

   -- Check CDC performance
   SELECT * FROM cdc_extraction_performance;
   SELECT * FROM cdc_apply_performance;

   -- Check CDC errors
   SELECT * FROM cdc_extraction_errors;
   SELECT * FROM cdc_apply_errors;

   -- Check CDC data quality
   SELECT * FROM cdc_data_quality;

   -- Check CDC resource usage
   SELECT * FROM cdc_credit_usage;

   -- Check critical alerts
   SELECT * FROM cdc_critical_alerts;

   -- Check trends
   SELECT * FROM cdc_lag_trends;
   SELECT * FROM cdc_performance_trends;

3. Set up alerts based on the critical alerts view
4. Schedule regular monitoring queries
5. Use the health dashboard for executive reporting

MONITORING SCHEDULE:
- Real-time: Every 5 minutes
- Hourly: Performance and error summaries
- Daily: Trend analysis and health reports
- Weekly: Comprehensive health assessment

ALERT THRESHOLDS:
- CDC Lag: >10 minutes (Critical), >5 minutes (Warning)
- Error Rate: >20 errors (Critical), >5 errors (Warning)
- Data Quality: <90% (Critical), <95% (Warning)
- Resource Usage: >10 credits/hour (Critical), >5 credits/hour (Warning)
*/
