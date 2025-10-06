-- Cost Monitoring Dashboard
-- Purpose: Monitor Snowflake costs, credit usage, and optimization opportunities
-- Usage: Execute in Snowflake for real-time cost monitoring

-- =============================================
-- Credit Usage Monitoring
-- =============================================

-- Daily credit usage summary
CREATE OR REPLACE VIEW daily_credit_usage AS
SELECT 
    warehouse_name,
    DATE(start_time) as usage_date,
    SUM(credits_used) as total_credits,
    COUNT(*) as query_count,
    AVG(credits_used) as avg_credits_per_query,
    MAX(credits_used) as max_credits_per_query,
    MIN(credits_used) as min_credits_per_query,
    (SUM(credits_used) * 3.0) as estimated_cost_usd
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -30, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, DATE(start_time)
ORDER BY usage_date DESC, total_credits DESC;

-- Hourly credit usage trends
CREATE OR REPLACE VIEW hourly_credit_usage AS
SELECT 
    warehouse_name,
    DATE(start_time) as usage_date,
    HOUR(start_time) as usage_hour,
    SUM(credits_used) as total_credits,
    COUNT(*) as query_count,
    AVG(credits_used) as avg_credits_per_query,
    (SUM(credits_used) * 3.0) as estimated_cost_usd
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, DATE(start_time), HOUR(start_time)
ORDER BY usage_date DESC, usage_hour DESC;

-- Warehouse credit usage comparison
CREATE OR REPLACE VIEW warehouse_credit_comparison AS
SELECT 
    warehouse_name,
    warehouse_size,
    COUNT(*) as total_queries,
    SUM(credits_used) as total_credits,
    AVG(credits_used) as avg_credits_per_query,
    (SUM(credits_used) * 3.0) as estimated_cost_usd,
    (SUM(credits_used) / NULLIF(COUNT(*), 0)) as credits_per_query,
    CASE 
        WHEN (SUM(credits_used) / NULLIF(COUNT(*), 0)) <= 0.5 THEN 'EFFICIENT'
        WHEN (SUM(credits_used) / NULLIF(COUNT(*), 0)) <= 1.0 THEN 'MODERATE'
        ELSE 'INEFFICIENT'
    END as efficiency_rating
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, warehouse_size
ORDER BY total_credits DESC;

-- =============================================
-- Storage Cost Monitoring
-- =============================================

-- Storage usage by table
CREATE OR REPLACE VIEW storage_usage_by_table AS
SELECT 
    table_name,
    table_schema,
    (bytes / 1024 / 1024) as size_mb,
    (bytes / 1024 / 1024 / 1024) as size_gb,
    row_count,
    (bytes / 1024 / 1024 / 1024 * 0.023) as estimated_monthly_cost_usd,
    CASE 
        WHEN (bytes / 1024 / 1024 / 1024) > 100 THEN 'LARGE'
        WHEN (bytes / 1024 / 1024 / 1024) > 10 THEN 'MEDIUM'
        ELSE 'SMALL'
    END as size_category
FROM TABLE(INFORMATION_SCHEMA.TABLES())
WHERE table_schema = 'PROD'
ORDER BY size_gb DESC;

-- Storage cost trends
CREATE OR REPLACE VIEW storage_cost_trends AS
SELECT 
    table_name,
    table_schema,
    DATE(created) as creation_date,
    (bytes / 1024 / 1024 / 1024) as size_gb,
    (bytes / 1024 / 1024 / 1024 * 0.023) as estimated_monthly_cost_usd,
    row_count,
    (bytes / NULLIF(row_count, 0)) as bytes_per_row
FROM TABLE(INFORMATION_SCHEMA.TABLES())
WHERE table_schema = 'PROD'
  AND created >= DATEADD(day, -30, CURRENT_DATE())
ORDER BY creation_date DESC;

-- =============================================
-- Cost Optimization Opportunities
-- =============================================

-- Warehouse right-sizing opportunities
CREATE OR REPLACE VIEW warehouse_right_sizing_opportunities AS
SELECT 
    warehouse_name,
    warehouse_size,
    COUNT(*) as query_count,
    SUM(credits_used) as total_credits,
    AVG(credits_used) as avg_credits_per_query,
    (SUM(credits_used) * 3.0) as estimated_cost_usd,
    CASE 
        WHEN warehouse_size = 'X4LARGE' AND AVG(credits_used) < 2 THEN 'DOWNGRADE_TO_X3LARGE'
        WHEN warehouse_size = 'X3LARGE' AND AVG(credits_used) < 1.5 THEN 'DOWNGRADE_TO_X2LARGE'
        WHEN warehouse_size = 'X2LARGE' AND AVG(credits_used) < 1 THEN 'DOWNGRADE_TO_XLARGE'
        WHEN warehouse_size = 'XLARGE' AND AVG(credits_used) < 0.5 THEN 'DOWNGRADE_TO_LARGE'
        WHEN warehouse_size = 'LARGE' AND AVG(credits_used) < 0.25 THEN 'DOWNGRADE_TO_MEDIUM'
        WHEN warehouse_size = 'MEDIUM' AND AVG(credits_used) < 0.1 THEN 'DOWNGRADE_TO_SMALL'
        ELSE 'NO_CHANGE_NEEDED'
    END as recommendation,
    CASE 
        WHEN warehouse_size IN ('X4LARGE', 'X3LARGE', 'X2LARGE') AND AVG(credits_used) < 1 THEN 'HIGH'
        WHEN warehouse_size IN ('XLARGE', 'LARGE') AND AVG(credits_used) < 0.5 THEN 'MEDIUM'
        ELSE 'LOW'
    END as priority
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, warehouse_size
HAVING COUNT(*) > 10
ORDER BY estimated_cost_usd DESC;

-- Idle warehouse detection
CREATE OR REPLACE VIEW idle_warehouse_detection AS
SELECT 
    warehouse_name,
    warehouse_size,
    MAX(end_time) as last_used,
    DATEDIFF('hour', MAX(end_time), CURRENT_TIMESTAMP()) as hours_idle,
    CASE 
        WHEN DATEDIFF('hour', MAX(end_time), CURRENT_TIMESTAMP()) > 24 THEN 'IDLE_24H'
        WHEN DATEDIFF('hour', MAX(end_time), CURRENT_TIMESTAMP()) > 12 THEN 'IDLE_12H'
        WHEN DATEDIFF('hour', MAX(end_time), CURRENT_TIMESTAMP()) > 6 THEN 'IDLE_6H'
        ELSE 'ACTIVE'
    END as idle_status,
    CASE 
        WHEN warehouse_size = 'X4LARGE' THEN 32.0
        WHEN warehouse_size = 'X3LARGE' THEN 16.0
        WHEN warehouse_size = 'X2LARGE' THEN 8.0
        WHEN warehouse_size = 'XLARGE' THEN 4.0
        WHEN warehouse_size = 'LARGE' THEN 2.0
        WHEN warehouse_size = 'MEDIUM' THEN 1.0
        WHEN warehouse_size = 'SMALL' THEN 0.5
        ELSE 0.0
    END as hourly_cost_usd
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, warehouse_size
ORDER BY hours_idle DESC;

-- =============================================
-- Cost Alerts and Thresholds
-- =============================================

-- High cost queries
CREATE OR REPLACE VIEW high_cost_queries AS
SELECT 
    query_id,
    query_text,
    start_time,
    warehouse_name,
    warehouse_size,
    credits_used,
    (credits_used * 3.0) as estimated_cost_usd,
    total_elapsed_time,
    rows_produced,
    bytes_scanned,
    'HIGH_COST_QUERY' as alert_type,
    'Query cost exceeds $15' as alert_message
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -7, CURRENT_DATE())
  AND credits_used > 5
  AND warehouse_name IS NOT NULL
ORDER BY credits_used DESC;

-- Daily cost threshold alerts
CREATE OR REPLACE VIEW daily_cost_alerts AS
SELECT 
    warehouse_name,
    usage_date,
    total_credits,
    estimated_cost_usd,
    CASE 
        WHEN estimated_cost_usd > 100 THEN 'CRITICAL'
        WHEN estimated_cost_usd > 50 THEN 'HIGH'
        WHEN estimated_cost_usd > 25 THEN 'MEDIUM'
        ELSE 'LOW'
    END as cost_level,
    'DAILY_COST_THRESHOLD' as alert_type,
    'Daily cost exceeds threshold' as alert_message
FROM daily_credit_usage
WHERE estimated_cost_usd > 25
ORDER BY estimated_cost_usd DESC;

-- =============================================
-- Cost Trends and Forecasting
-- =============================================

-- Weekly cost trends
CREATE OR REPLACE VIEW weekly_cost_trends AS
SELECT 
    warehouse_name,
    DATE_TRUNC('week', usage_date) as week_start,
    SUM(total_credits) as weekly_credits,
    SUM(estimated_cost_usd) as weekly_cost_usd,
    COUNT(*) as active_days,
    AVG(total_credits) as avg_daily_credits,
    AVG(estimated_cost_usd) as avg_daily_cost_usd
FROM daily_credit_usage
WHERE usage_date >= DATEADD(week, -12, CURRENT_DATE())
GROUP BY warehouse_name, DATE_TRUNC('week', usage_date)
ORDER BY week_start DESC;

-- Monthly cost projection
CREATE OR REPLACE VIEW monthly_cost_projection AS
SELECT 
    warehouse_name,
    SUM(total_credits) as monthly_credits,
    SUM(estimated_cost_usd) as monthly_cost_usd,
    COUNT(*) as active_days,
    (SUM(estimated_cost_usd) / NULLIF(COUNT(*), 0)) as avg_daily_cost,
    (SUM(estimated_cost_usd) / NULLIF(COUNT(*), 0) * 30) as projected_monthly_cost
FROM daily_credit_usage
WHERE usage_date >= DATEADD(month, -1, CURRENT_DATE())
GROUP BY warehouse_name
ORDER BY monthly_cost_usd DESC;

-- =============================================
-- Cost Health Dashboard
-- =============================================

-- Overall cost health
CREATE OR REPLACE VIEW cost_health_dashboard AS
SELECT 
    'Daily Cost' as metric_name,
    CASE 
        WHEN (SELECT MAX(estimated_cost_usd) FROM daily_credit_usage WHERE usage_date = CURRENT_DATE()) > 100 THEN 'RED'
        WHEN (SELECT MAX(estimated_cost_usd) FROM daily_credit_usage WHERE usage_date = CURRENT_DATE()) > 50 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT MAX(estimated_cost_usd) FROM daily_credit_usage WHERE usage_date = CURRENT_DATE()) as current_value,
    (SELECT AVG(estimated_cost_usd) FROM daily_credit_usage WHERE usage_date >= DATEADD(day, -7, CURRENT_DATE())) as avg_7_days

UNION ALL

SELECT 
    'Warehouse Efficiency' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM warehouse_right_sizing_opportunities WHERE priority = 'HIGH') > 3 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM warehouse_right_sizing_opportunities WHERE priority = 'HIGH') > 1 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM warehouse_right_sizing_opportunities WHERE priority = 'HIGH') as current_value,
    (SELECT COUNT(*) FROM warehouse_right_sizing_opportunities) as total_opportunities

UNION ALL

SELECT 
    'Idle Warehouses' as metric_name,
    CASE 
        WHEN (SELECT COUNT(*) FROM idle_warehouse_detection WHERE idle_status = 'IDLE_24H') > 2 THEN 'RED'
        WHEN (SELECT COUNT(*) FROM idle_warehouse_detection WHERE idle_status = 'IDLE_12H') > 1 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT COUNT(*) FROM idle_warehouse_detection WHERE idle_status IN ('IDLE_24H', 'IDLE_12H')) as current_value,
    (SELECT COUNT(*) FROM idle_warehouse_detection) as total_warehouses

UNION ALL

SELECT 
    'Storage Cost' as metric_name,
    CASE 
        WHEN (SELECT SUM(estimated_monthly_cost_usd) FROM storage_usage_by_table) > 500 THEN 'RED'
        WHEN (SELECT SUM(estimated_monthly_cost_usd) FROM storage_usage_by_table) > 250 THEN 'YELLOW'
        ELSE 'GREEN'
    END as status,
    (SELECT SUM(estimated_monthly_cost_usd) FROM storage_usage_by_table) as current_value,
    (SELECT COUNT(*) FROM storage_usage_by_table WHERE size_category = 'LARGE') as large_tables;

-- =============================================
-- Cost Optimization Recommendations
-- =============================================

-- Cost optimization recommendations
CREATE OR REPLACE VIEW cost_optimization_recommendations AS
SELECT 
    'WAREHOUSE_RIGHT_SIZING' as optimization_type,
    warehouse_name,
    warehouse_size,
    recommendation,
    priority,
    estimated_cost_usd,
    'Consider right-sizing warehouse to reduce costs' as description,
    'HIGH' as impact
FROM warehouse_right_sizing_opportunities
WHERE recommendation != 'NO_CHANGE_NEEDED'

UNION ALL

SELECT 
    'IDLE_WAREHOUSE_CLEANUP' as optimization_type,
    warehouse_name,
    warehouse_size,
    idle_status,
    CASE 
        WHEN idle_status = 'IDLE_24H' THEN 'HIGH'
        WHEN idle_status = 'IDLE_12H' THEN 'MEDIUM'
        ELSE 'LOW'
    END as priority,
    (hourly_cost_usd * hours_idle) as estimated_cost_usd,
    'Consider suspending or deleting idle warehouse' as description,
    'MEDIUM' as impact
FROM idle_warehouse_detection
WHERE idle_status IN ('IDLE_24H', 'IDLE_12H')

UNION ALL

SELECT 
    'STORAGE_OPTIMIZATION' as optimization_type,
    table_name,
    size_category,
    'LARGE_TABLE' as recommendation,
    CASE 
        WHEN size_category = 'LARGE' THEN 'HIGH'
        WHEN size_category = 'MEDIUM' THEN 'MEDIUM'
        ELSE 'LOW'
    END as priority,
    estimated_monthly_cost_usd,
    'Consider archiving or compressing large tables' as description,
    'MEDIUM' as impact
FROM storage_usage_by_table
WHERE size_category = 'LARGE'
ORDER BY priority DESC, estimated_cost_usd DESC;

-- =============================================
-- Cost Budget Monitoring
-- =============================================

-- Budget vs actual cost
CREATE OR REPLACE VIEW budget_vs_actual_cost AS
SELECT 
    warehouse_name,
    DATE(start_time) as cost_date,
    SUM(credits_used) as actual_credits,
    (SUM(credits_used) * 3.0) as actual_cost_usd,
    50.0 as daily_budget_usd,
    ((SUM(credits_used) * 3.0) / 50.0 * 100) as budget_utilization_percentage,
    CASE 
        WHEN ((SUM(credits_used) * 3.0) / 50.0 * 100) > 100 THEN 'OVER_BUDGET'
        WHEN ((SUM(credits_used) * 3.0) / 50.0 * 100) > 80 THEN 'APPROACHING_LIMIT'
        ELSE 'WITHIN_BUDGET'
    END as budget_status
FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
WHERE start_time >= DATEADD(day, -30, CURRENT_DATE())
  AND warehouse_name IS NOT NULL
GROUP BY warehouse_name, DATE(start_time)
ORDER BY cost_date DESC, actual_cost_usd DESC;

-- =============================================
-- Usage Instructions
-- =============================================

/*
USAGE INSTRUCTIONS:

1. Execute all views to create the cost monitoring dashboard
2. Use the following queries for monitoring:

   -- Check overall cost health
   SELECT * FROM cost_health_dashboard;

   -- Check daily credit usage
   SELECT * FROM daily_credit_usage;

   -- Check warehouse credit comparison
   SELECT * FROM warehouse_credit_comparison;

   -- Check storage usage
   SELECT * FROM storage_usage_by_table;

   -- Check optimization opportunities
   SELECT * FROM warehouse_right_sizing_opportunities;
   SELECT * FROM idle_warehouse_detection;

   -- Check cost alerts
   SELECT * FROM high_cost_queries;
   SELECT * FROM daily_cost_alerts;

   -- Check cost trends
   SELECT * FROM weekly_cost_trends;
   SELECT * FROM monthly_cost_projection;

   -- Check optimization recommendations
   SELECT * FROM cost_optimization_recommendations;

   -- Check budget monitoring
   SELECT * FROM budget_vs_actual_cost;

3. Set up alerts based on the cost alerts views
4. Schedule regular cost monitoring queries
5. Use the health dashboard for executive reporting

MONITORING SCHEDULE:
- Real-time: Every hour
- Daily: Cost summaries and budget monitoring
- Weekly: Cost trends and optimization opportunities
- Monthly: Cost projections and budget planning

ALERT THRESHOLDS:
- Daily Cost: >$100 (Critical), >$50 (Warning)
- High Cost Queries: >$15 (Critical), >$10 (Warning)
- Idle Warehouses: >24 hours (Critical), >12 hours (Warning)
- Budget Utilization: >100% (Critical), >80% (Warning)

COST OPTIMIZATION STRATEGIES:
- Right-size warehouses based on usage patterns
- Suspend or delete idle warehouses
- Optimize queries to reduce credit usage
- Archive or compress large tables
- Implement auto-suspend for warehouses
- Use smaller warehouses for development/testing
*/
