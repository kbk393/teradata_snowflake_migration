-- Performance Monitoring Dashboard
-- Purpose: Monitor query performance, system performance, and optimization opportunities
-- Usage: Execute in Snowflake for real-time performance monitoring

-- =============================================
-- Query Performance Monitoring
-- =============================================

-- Query performance summary
CREATE OR REPLACE VIEW query_performance_summary AS
SELECT 
    query_id,
    query_text,
    start_time,
    end_time,
    total_elapsed_time,
    warehouse_size,
    credits_used,
    rows_produced,
    bytes_scanned,
    CASE 
        WHEN total_elapsed_time <= 5 THEN 'GREEN'
        WHEN total_elapsed_time <= 30 THEN 'YELLOW'
        ELSE 'RED'
    END as performance_status,
    credits_used / NULLIF(total_elapsed_time, 0) as credits_per_second
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(hour, -24, CURRENT_TIMESTAMP())
  AND warehouse_size IS NOT NULL
ORDER BY start_time DESC;

-- Slow queries identification
CREATE OR REPLACE VIEW slow_queries AS
SELECT 
    query_id,
    query_text,
    start_time,
    total_elapsed_time,
    warehouse_size,
    credits_used,
    rows_produced,
    bytes_scanned,
    'SLOW_QUERY' as issue_type,
    'Query execution time exceeds 30 seconds' as issue_description
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(hour, -24, CURRENT_TIMESTAMP())
  AND total_elapsed_time > 30
  AND warehouse_size IS NOT NULL
ORDER BY total_elapsed_time DESC;

-- High credit usage queries
CREATE OR REPLACE VIEW high_credit_queries AS
SELECT 
    query_id,
    query_text,
    start_time,
    total_elapsed_time,
    warehouse_size,
    credits_used,
    rows_produced,
    bytes_scanned,
    'HIGH_CREDIT_USAGE' as issue_type,
    'Query uses more than 5 credits' as issue_description
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(hour, -24, CURRENT_TIMESTAMP())
  AND credits_used > 5
  AND warehouse_size IS NOT NULL
ORDER BY credits_used DESC;

-- =============================================
-- Warehouse Performance Monitoring
-- =============================================

-- Warehouse usage summary
CREATE OR REPLACE VIEW warehouse_usage_summary AS
SELECT 
    warehouse_name,
    DATE(start_time) as usage_date,
    HOUR(start_time) as usage_hour,
    COUNT(*) as query_count,
    SUM(credits_used) as total_credits,
    AVG(credits_used) as avg_credits_per_query,
    MAX(credits_used) as max_credits_per_query,
    AVG(total_elapsed_time) as avg_execution_time,
    MAX(total_elapsed_time) as max_execution_time
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, DATE(start_time), HOUR(start_time)
ORDER BY usage_date DESC, usage_hour DESC;

-- Warehouse performance metrics
CREATE OR REPLACE VIEW warehouse_performance_metrics AS
SELECT 
    warehouse_name,
    warehouse_size,
    DATE(start_time) as performance_date,
    COUNT(*) as total_queries,
    SUM(credits_used) as total_credits,
    AVG(total_elapsed_time) as avg_execution_time,
    AVG(rows_produced) as avg_rows_produced,
    AVG(bytes_scanned) as avg_bytes_scanned,
    (SUM(credits_used) / NULLIF(COUNT(*), 0)) as credits_per_query,
    (AVG(rows_produced) / NULLIF(AVG(total_elapsed_time), 0)) as rows_per_second,
    (AVG(bytes_scanned) / NULLIF(AVG(total_elapsed_time), 0)) as bytes_per_second
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, warehouse_size, DATE(start_time)
ORDER BY performance_date DESC;

-- =============================================
-- Table Performance Monitoring
-- =============================================

-- Table access patterns
CREATE OR REPLACE VIEW table_access_patterns AS
SELECT 
    table_name,
    table_schema,
    DATE(start_time) as access_date,
    COUNT(*) as access_count,
    SUM(credits_used) as total_credits,
    AVG(total_elapsed_time) as avg_access_time,
    MAX(total_elapsed_time) as max_access_time,
    SUM(rows_produced) as total_rows_accessed,
    SUM(bytes_scanned) as total_bytes_scanned
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND query_text ILIKE '%' || table_name || '%'
  AND table_name IS NOT NULL
GROUP BY table_name, table_schema, DATE(start_time)
ORDER BY access_date DESC, access_count DESC;

-- Table performance issues
CREATE OR REPLACE VIEW table_performance_issues AS
SELECT 
    table_name,
    table_schema,
    COUNT(*) as slow_query_count,
    AVG(total_elapsed_time) as avg_execution_time,
    MAX(total_elapsed_time) as max_execution_time,
    SUM(credits_used) as total_credits,
    'SLOW_TABLE_ACCESS' as issue_type,
    'Table accessed by slow queries' as issue_description
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND total_elapsed_time > 30
  AND query_text ILIKE '%' || table_name || '%'
  AND table_name IS NOT NULL
GROUP BY table_name, table_schema
HAVING COUNT(*) > 5
ORDER BY slow_query_count DESC;

-- =============================================
-- Clustering Performance Monitoring
-- =============================================

-- Clustering effectiveness
CREATE OR REPLACE VIEW clustering_effectiveness AS
SELECT 
    table_name,
    table_schema,
    clustering_key,
    total_partition_count,
    total_constant_partition_count,
    average_overlaps,
    CASE 
        WHEN average_overlaps <= 1 THEN 'EXCELLENT'
        WHEN average_overlaps <= 5 THEN 'GOOD'
        WHEN average_overlaps <= 10 THEN 'FAIR'
        ELSE 'POOR'
    END as clustering_quality,
    (total_constant_partition_count * 100.0 / NULLIF(total_partition_count, 0)) as clustering_effectiveness_percentage
FROM (
    SELECT 
        table_name,
        table_schema,
        clustering_key,
        total_partition_count,
        total_constant_partition_count,
        average_overlaps
    FROM TABLE(INFORMATION_SCHEMA.CLUSTERING_INFORMATION())
    WHERE table_schema = 'PROD'
);

-- Clustering performance impact
CREATE OR REPLACE VIEW clustering_performance_impact AS
SELECT 
    t.table_name,
    t.table_schema,
    t.clustering_key,
    t.clustering_quality,
    p.avg_execution_time,
    p.total_queries,
    p.total_credits,
    CASE 
        WHEN t.clustering_quality = 'EXCELLENT' AND p.avg_execution_time <= 5 THEN 'OPTIMAL'
        WHEN t.clustering_quality = 'GOOD' AND p.avg_execution_time <= 10 THEN 'GOOD'
        WHEN t.clustering_quality = 'FAIR' AND p.avg_execution_time <= 20 THEN 'FAIR'
        ELSE 'NEEDS_OPTIMIZATION'
    END as performance_status
FROM clustering_effectiveness t
LEFT JOIN (
    SELECT 
        table_name,
        table_schema,
        AVG(total_elapsed_time) as avg_execution_time,
        COUNT(*) as total_queries,
        SUM(credits_used) as total_credits
    FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
    WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
      AND query_text ILIKE '%' || table_name || '%'
    GROUP BY table_name, table_schema
) p ON t.table_name = p.table_name AND t.table_schema = p.table_schema;

-- =============================================
-- Resource Usage Monitoring
-- =============================================

-- Credit usage trends
CREATE OR REPLACE VIEW credit_usage_trends AS
SELECT 
    warehouse_name,
    DATE(start_time) as usage_date,
    HOUR(start_time) as usage_hour,
    SUM(credits_used) as total_credits,
    COUNT(*) as query_count,
    AVG(credits_used) as avg_credits_per_query,
    (SUM(credits_used) / NULLIF(COUNT(*), 0)) as credits_per_query
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -30, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, DATE(start_time), HOUR(start_time)
ORDER BY usage_date DESC, usage_hour DESC;

-- Storage usage monitoring
CREATE OR REPLACE VIEW storage_usage_monitoring AS
SELECT 
    table_name,
    table_schema,
    table_size_mb,
    row_count,
    (table_size_mb / NULLIF(row_count, 0)) as bytes_per_row,
    CASE 
        WHEN (table_size_mb / NULLIF(row_count, 0)) <= 100 THEN 'EFFICIENT'
        WHEN (table_size_mb / NULLIF(row_count, 0)) <= 500 THEN 'MODERATE'
        ELSE 'INEFFICIENT'
    END as storage_efficiency
FROM (
    SELECT 
        table_name,
        table_schema,
        (bytes / 1024 / 1024) as table_size_mb,
        row_count
    FROM TABLE(INFORMATION_SCHEMA.TABLES())
    WHERE table_schema = 'PROD'
);

-- =============================================
-- Performance Optimization Opportunities
-- =============================================

-- Optimization recommendations
CREATE OR REPLACE VIEW performance_optimization_opportunities AS
SELECT 
    'WAREHOUSE_RIGHT_SIZING' as optimization_type,
    warehouse_name,
    warehouse_size,
    AVG(credits_used) as avg_credits,
    COUNT(*) as query_count,
    'Consider right-sizing warehouse based on usage patterns' as recommendation,
    'MEDIUM' as priority
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, warehouse_size
HAVING AVG(credits_used) < 1 AND warehouse_size IN ('LARGE', 'XLARGE', 'X2LARGE', 'X3LARGE', 'X4LARGE')

UNION ALL

SELECT 
    'CLUSTERING_OPTIMIZATION' as optimization_type,
    table_name,
    clustering_key,
    average_overlaps,
    total_partition_count,
    'Consider optimizing clustering key to reduce overlaps' as recommendation,
    'HIGH' as priority
FROM clustering_effectiveness
WHERE clustering_quality = 'POOR'

UNION ALL

SELECT 
    'QUERY_OPTIMIZATION' as optimization_type,
    query_id,
    query_text,
    total_elapsed_time,
    credits_used,
    'Consider optimizing query for better performance' as recommendation,
    'HIGH' as priority
FROM slow_queries
WHERE total_elapsed_time > 60;

-- =============================================
-- Performance Health Dashboard
-- =============================================

-- Overall performance health
CREATE OR REPLACE VIEW performance_health_dashboard AS
SELECT 
    'Query Performance' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM slow_queries) > 10 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM slow_queries) > 5 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM slow_queries) as issue_count,
    (SELECT AVG(total_elapsed_time) FROM query_performance_summary) as avg_execution_time

UNION ALL

SELECT 
    'Credit Usage' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM high_credit_queries) > 5 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM high_credit_queries) > 2 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM high_credit_queries) as issue_count,
    (SELECT AVG(credits_used) FROM query_performance_summary) as avg_credits

UNION ALL

SELECT 
    'Warehouse Efficiency' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM performance_optimization_opportunities WHERE optimization_type = 'WAREHOUSE_RIGHT_SIZING') > 3 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM performance_optimization_opportunities WHERE optimization_type = 'WAREHOUSE_RIGHT_SIZING') > 1 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM performance_optimization_opportunities WHERE optimization_type = 'WAREHOUSE_RIGHT_SIZING') as issue_count,
    (SELECT AVG(avg_credits) FROM warehouse_performance_metrics) as avg_warehouse_credits

UNION ALL

SELECT 
    'Clustering Quality' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM clustering_effectiveness WHERE clustering_quality = 'POOR') > 5 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM clustering_effectiveness WHERE clustering_quality = 'FAIR') > 10 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM clustering_effectiveness WHERE clustering_quality IN ('POOR', 'FAIR')) as issue_count,
    (SELECT AVG(clustering_effectiveness_percentage) FROM clustering_effectiveness) as avg_clustering_effectiveness;

-- =============================================
-- Performance Alerts
-- =============================================

-- Critical performance alerts
CREATE OR REPLACE VIEW performance_critical_alerts AS
SELECT 
    'SLOW_QUERY_CRITICAL' as alert_type,
    query_id,
    total_elapsed_time,
    'Query execution time exceeds 60 seconds' as alert_message,
    current_timestamp() as alert_time
FROM slow_queries
WHERE total_elapsed_time > 60

UNION ALL

SELECT 
    'HIGH_CREDIT_USAGE_CRITICAL' as alert_type,
    query_id,
    credits_used,
    'Query uses more than 10 credits' as alert_message,
    current_timestamp() as alert_time
FROM high_credit_queries
WHERE credits_used > 10

UNION ALL

SELECT 
    'CLUSTERING_POOR_CRITICAL' as alert_type,
    table_name,
    average_overlaps,
    'Table clustering quality is poor' as alert_message,
    current_timestamp() as alert_time
FROM clustering_effectiveness
WHERE clustering_quality = 'POOR';

-- =============================================
-- Performance Trends
-- =============================================

-- Performance trends over time
CREATE OR REPLACE VIEW performance_trends AS
SELECT 
    DATE(start_time) as trend_date,
    COUNT(*) as total_queries,
    AVG(total_elapsed_time) as avg_execution_time,
    MAX(total_elapsed_time) as max_execution_time,
    SUM(credits_used) as total_credits,
    AVG(credits_used) as avg_credits_per_query,
    (SUM(credits_used) / NULLIF(COUNT(*), 0)) as credits_per_query
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -30, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY DATE(start_time)
ORDER BY trend_date DESC;

-- =============================================
-- Usage Instructions
-- =============================================

/*
USAGE INSTRUCTIONS:

1. Execute all views to create the performance monitoring dashboard
2. Use the following queries for monitoring:

   -- Check overall performance health
   SELECT * FROM performance_health_dashboard;

   -- Check slow queries
   SELECT * FROM slow_queries;

   -- Check high credit usage queries
   SELECT * FROM high_credit_queries;

   -- Check warehouse performance
   SELECT * FROM warehouse_performance_metrics;

   -- Check table performance issues
   SELECT * FROM table_performance_issues;

   -- Check clustering effectiveness
   SELECT * FROM clustering_effectiveness;

   -- Check optimization opportunities
   SELECT * FROM performance_optimization_opportunities;

   -- Check critical alerts
   SELECT * FROM performance_critical_alerts;

   -- Check performance trends
   SELECT * FROM performance_trends;

3. Set up alerts based on the critical alerts view
4. Schedule regular performance monitoring queries
5. Use the health dashboard for executive reporting

MONITORING SCHEDULE:
- Real-time: Every 15 minutes
- Hourly: Performance summaries
- Daily: Trend analysis and optimization opportunities
- Weekly: Comprehensive performance assessment

ALERT THRESHOLDS:
- Slow Queries: >60 seconds (Critical), >30 seconds (Warning)
- High Credit Usage: >10 credits (Critical), >5 credits (Warning)
- Clustering Quality: Poor (Critical), Fair (Warning)
- Warehouse Efficiency: >3 right-sizing opportunities (Critical), >1 (Warning)

OPTIMIZATION RECOMMENDATIONS:
- Right-size warehouses based on usage patterns
- Optimize clustering keys for frequently queried tables
- Optimize slow queries for better performance
- Monitor and optimize storage usage
*/
