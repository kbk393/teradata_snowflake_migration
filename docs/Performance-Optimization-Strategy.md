# Performance Optimization Strategy: Teradata to Snowflake Migration

This document outlines the comprehensive performance optimization approach for the Hybrid migration strategy.

---

## 1. Performance Baseline and Monitoring

### 1.1 Performance Metrics Framework

**Key Performance Indicators (KPIs):**
- **Query Response Time:** Average and 95th percentile
- **Throughput:** Rows/second, MB/second
- **Concurrency:** Active users, concurrent queries
- **Resource Utilization:** CPU, memory, storage
- **Cost Efficiency:** Credits per query, cost per GB processed

### 1.2 Baseline Establishment

**Script:** `scripts/performance/performance_baseline.py`

```python
import time
import snowflake.connector
import pandas as pd
from datetime import datetime

class PerformanceBaseline:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def establish_baseline(self, test_queries):
        """Establish performance baseline for key queries"""
        baseline = {
            'timestamp': datetime.now().isoformat(),
            'warehouse_size': self.get_warehouse_size(),
            'queries': {}
        }
        
        for query_name, query_sql in test_queries.items():
            print(f"Running baseline for {query_name}...")
            
            start_time = time.time()
            cursor = self.conn.cursor()
            cursor.execute(query_sql)
            results = cursor.fetchall()
            end_time = time.time()
            
            baseline['queries'][query_name] = {
                'execution_time': end_time - start_time,
                'row_count': len(results),
                'warehouse_credits': self.get_credits_used(),
                'query_id': cursor.sfqid
            }
        
        return baseline
    
    def get_warehouse_size(self):
        """Get current warehouse size"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT CURRENT_WAREHOUSE()")
        warehouse = cursor.fetchone()[0]
        
        cursor.execute(f"SHOW WAREHOUSES LIKE '{warehouse}'")
        result = cursor.fetchone()
        return result[2] if result else 'UNKNOWN'
    
    def get_credits_used(self):
        """Get credits used for last query"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT CREDITS_USED FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY()) WHERE QUERY_ID = LAST_QUERY_ID()")
        result = cursor.fetchone()
        return result[0] if result else 0
```

### 1.3 Performance Monitoring

**Script:** `scripts/monitoring/performance_monitor.py`

```python
class PerformanceMonitor:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def monitor_query_performance(self, time_window_hours=24):
        """Monitor query performance over time window"""
        query = f"""
        SELECT 
            QUERY_ID,
            QUERY_TEXT,
            START_TIME,
            END_TIME,
            TOTAL_ELAPSED_TIME,
            WAREHOUSE_SIZE,
            CREDITS_USED,
            ROWS_PRODUCED,
            BYTES_SCANNED
        FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
        WHERE START_TIME >= DATEADD(hour, -{time_window_hours}, CURRENT_TIMESTAMP())
        AND WAREHOUSE_SIZE IS NOT NULL
        ORDER BY START_TIME DESC
        """
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        
        performance_data = []
        for row in cursor.fetchall():
            performance_data.append({
                'query_id': row[0],
                'query_text': row[1][:100] + '...' if len(row[1]) > 100 else row[1],
                'start_time': row[2],
                'end_time': row[3],
                'elapsed_time': row[4],
                'warehouse_size': row[5],
                'credits_used': row[6],
                'rows_produced': row[7],
                'bytes_scanned': row[8]
            })
        
        return performance_data
    
    def identify_slow_queries(self, threshold_seconds=30):
        """Identify queries exceeding performance threshold"""
        performance_data = self.monitor_query_performance()
        
        slow_queries = [
            query for query in performance_data 
            if query['elapsed_time'] > threshold_seconds
        ]
        
        return slow_queries
```

---

## 2. Snowflake Optimization Techniques

### 2.1 Warehouse Sizing and Scaling

**Optimal Warehouse Sizing Strategy:**

```python
class WarehouseOptimizer:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def recommend_warehouse_size(self, workload_type, data_volume_gb):
        """Recommend optimal warehouse size based on workload"""
        recommendations = {
            'bulk_load': {
                'small': {'max_gb': 10, 'cost_factor': 1},
                'medium': {'max_gb': 100, 'cost_factor': 2},
                'large': {'max_gb': 500, 'cost_factor': 4},
                'xlarge': {'max_gb': 2000, 'cost_factor': 8}
            },
            'analytics': {
                'small': {'max_gb': 5, 'cost_factor': 1},
                'medium': {'max_gb': 50, 'cost_factor': 2},
                'large': {'max_gb': 200, 'cost_factor': 4},
                'xlarge': {'max_gb': 1000, 'cost_factor': 8}
            },
            'cdc': {
                'small': {'max_gb': 1, 'cost_factor': 1},
                'medium': {'max_gb': 10, 'cost_factor': 2}
            }
        }
        
        workload_recs = recommendations.get(workload_type, recommendations['analytics'])
        
        for size, specs in workload_recs.items():
            if data_volume_gb <= specs['max_gb']:
                return {
                    'size': size.upper(),
                    'cost_factor': specs['cost_factor'],
                    'estimated_cost_per_hour': specs['cost_factor'] * 2  # $2 base cost
                }
        
        return {
            'size': 'X4LARGE',
            'cost_factor': 16,
            'estimated_cost_per_hour': 32
        }
    
    def auto_scale_warehouse(self, warehouse_name, min_clusters=1, max_clusters=4):
        """Configure auto-scaling for warehouse"""
        sql = f"""
        ALTER WAREHOUSE {warehouse_name}
        SET 
            MIN_CLUSTER_COUNT = {min_clusters},
            MAX_CLUSTER_COUNT = {max_clusters},
            SCALING_POLICY = ECONOMY,
            AUTO_SUSPEND = 60,
            AUTO_RESUME = TRUE
        """
        
        cursor = self.conn.cursor()
        cursor.execute(sql)
        print(f"Auto-scaling configured for {warehouse_name}")
```

### 2.2 Clustering Key Optimization

**Clustering Key Strategy:**

```python
class ClusteringOptimizer:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def analyze_clustering_effectiveness(self, table_name):
        """Analyze current clustering effectiveness"""
        query = f"""
        SELECT 
            SYSTEM$CLUSTERING_INFORMATION('{table_name}')
        """
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        result = cursor.fetchone()[0]
        
        clustering_info = json.loads(result)
        
        return {
            'table': table_name,
            'clustering_depth': clustering_info.get('cluster_by_keys', []),
            'total_partition_count': clustering_info.get('total_partition_count', 0),
            'total_constant_partition_count': clustering_info.get('total_constant_partition_count', 0),
            'average_overlaps': clustering_info.get('average_overlaps', 0),
            'partition_depth_histogram': clustering_info.get('partition_depth_histogram', {})
        }
    
    def recommend_clustering_keys(self, table_name, query_patterns):
        """Recommend optimal clustering keys based on query patterns"""
        recommendations = []
        
        # Analyze query patterns to identify common filters
        common_filters = self.analyze_query_filters(query_patterns)
        
        # Recommend clustering keys based on filter frequency
        for column, frequency in common_filters.items():
            if frequency > 0.3:  # Used in >30% of queries
                recommendations.append({
                    'column': column,
                    'frequency': frequency,
                    'priority': 'high' if frequency > 0.7 else 'medium'
                })
        
        # Sort by priority and frequency
        recommendations.sort(key=lambda x: (x['priority'] == 'high', x['frequency']), reverse=True)
        
        return recommendations[:3]  # Top 3 recommendations
    
    def apply_clustering_key(self, table_name, clustering_columns):
        """Apply clustering key to table"""
        columns_str = ', '.join(clustering_columns)
        sql = f"ALTER TABLE {table_name} CLUSTER BY ({columns_str})"
        
        cursor = self.conn.cursor()
        cursor.execute(sql)
        print(f"Clustering key applied to {table_name}: {columns_str}")
```

### 2.3 Query Optimization

**Query Performance Optimization:**

```python
class QueryOptimizer:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def analyze_query_plan(self, query_sql):
        """Analyze query execution plan"""
        explain_query = f"EXPLAIN {query_sql}"
        
        cursor = self.conn.cursor()
        cursor.execute(explain_query)
        
        plan = cursor.fetchall()
        
        # Analyze plan for optimization opportunities
        optimization_suggestions = []
        
        for step in plan:
            step_info = step[0] if step else ""
            
            if 'TableScan' in step_info and 'Filter' in step_info:
                optimization_suggestions.append({
                    'type': 'clustering',
                    'suggestion': 'Consider clustering on filter columns',
                    'impact': 'high'
                })
            
            if 'Sort' in step_info:
                optimization_suggestions.append({
                    'type': 'sorting',
                    'suggestion': 'Consider pre-sorting data or using ORDER BY in clustering',
                    'impact': 'medium'
                })
            
            if 'HashJoin' in step_info:
                optimization_suggestions.append({
                    'type': 'join',
                    'suggestion': 'Consider clustering both tables on join columns',
                    'impact': 'high'
                })
        
        return {
            'query': query_sql,
            'plan': plan,
            'suggestions': optimization_suggestions
        }
    
    def optimize_common_queries(self, table_name):
        """Optimize common query patterns"""
        optimizations = []
        
        # Date range queries
        date_optimization = f"""
        -- Original: SELECT * FROM {table_name} WHERE date_col BETWEEN '2024-01-01' AND '2024-12-31'
        -- Optimized: Use clustering on date column
        ALTER TABLE {table_name} CLUSTER BY (date_col);
        """
        optimizations.append({
            'pattern': 'date_range_queries',
            'optimization': date_optimization,
            'impact': 'high'
        })
        
        # Aggregation queries
        agg_optimization = f"""
        -- Original: SELECT category, SUM(amount) FROM {table_name} GROUP BY category
        -- Optimized: Use clustering on category column
        ALTER TABLE {table_name} CLUSTER BY (category);
        """
        optimizations.append({
            'pattern': 'aggregation_queries',
            'optimization': agg_optimization,
            'impact': 'medium'
        })
        
        return optimizations
```

---

## 3. Data Loading Optimization

### 3.1 COPY Command Optimization

**Optimized COPY Strategies:**

```python
class CopyOptimizer:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def generate_optimized_copy_sql(self, table_name, stage_name, file_pattern):
        """Generate optimized COPY command"""
        copy_sql = f"""
        COPY INTO {table_name}
        FROM @{stage_name}
        PATTERN = '{file_pattern}'
        FILE_FORMAT = (TYPE = PARQUET COMPRESSION = SNAPPY)
        ON_ERROR = ABORT_STATEMENT
        PURGE = FALSE
        """
        
        return copy_sql
    
    def optimize_copy_parallelism(self, table_name, file_count, warehouse_size):
        """Optimize COPY parallelism based on file count and warehouse size"""
        # Snowflake automatically parallelizes COPY based on file count
        # Larger warehouses can handle more parallel streams
        
        parallelism_factors = {
            'XSMALL': 1,
            'SMALL': 2,
            'MEDIUM': 4,
            'LARGE': 8,
            'XLARGE': 16,
            'X2LARGE': 32,
            'X3LARGE': 64,
            'X4LARGE': 128
        }
        
        max_parallelism = parallelism_factors.get(warehouse_size, 8)
        optimal_file_size = max(100, 1000 // max_parallelism)  # MB
        
        return {
            'max_parallelism': max_parallelism,
            'optimal_file_size_mb': optimal_file_size,
            'recommended_file_count': min(file_count, max_parallelism * 2)
        }
    
    def monitor_copy_performance(self, table_name):
        """Monitor COPY performance metrics"""
        query = f"""
        SELECT 
            FILE_NAME,
            FILE_SIZE,
            ROWS_LOADED,
            ROWS_PARSE_ERROR,
            ROWS_CONVERT_ERROR,
            BYTES_LOADED,
            BYTES_SCANNED
        FROM TABLE(INFORMATION_SCHEMA.LOAD_HISTORY())
        WHERE TABLE_NAME = '{table_name}'
        AND START_TIME >= DATEADD(hour, -24, CURRENT_TIMESTAMP())
        ORDER BY START_TIME DESC
        """
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        
        copy_metrics = []
        for row in cursor.fetchall():
            copy_metrics.append({
                'file_name': row[0],
                'file_size': row[1],
                'rows_loaded': row[2],
                'rows_parse_error': row[3],
                'rows_convert_error': row[4],
                'bytes_loaded': row[5],
                'bytes_scanned': row[6]
            })
        
        return copy_metrics
```

### 3.2 Bulk Loading Optimization

**Bulk Loading Strategy:**

```python
class BulkLoadOptimizer:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def optimize_bulk_load_schedule(self, tables, data_volumes):
        """Optimize bulk load schedule to minimize warehouse costs"""
        # Sort tables by size (largest first)
        sorted_tables = sorted(tables.items(), key=lambda x: data_volumes[x[0]], reverse=True)
        
        schedule = {
            'phases': [],
            'total_estimated_hours': 0,
            'total_estimated_cost': 0
        }
        
        current_phase = {
            'tables': [],
            'estimated_hours': 0,
            'warehouse_size': 'SMALL'
        }
        
        for table_name, volume_gb in sorted_tables:
            estimated_hours = self.estimate_load_time(table_name, volume_gb)
            
            # If adding this table would exceed 4 hours, start new phase
            if current_phase['estimated_hours'] + estimated_hours > 4:
                if current_phase['tables']:
                    schedule['phases'].append(current_phase)
                    schedule['total_estimated_hours'] += current_phase['estimated_hours']
                    schedule['total_estimated_cost'] += self.calculate_phase_cost(current_phase)
                
                current_phase = {
                    'tables': [table_name],
                    'estimated_hours': estimated_hours,
                    'warehouse_size': self.recommend_warehouse_size(volume_gb)
                }
            else:
                current_phase['tables'].append(table_name)
                current_phase['estimated_hours'] += estimated_hours
                current_phase['warehouse_size'] = self.recommend_warehouse_size(
                    sum(data_volumes[t] for t in current_phase['tables'])
                )
        
        # Add final phase
        if current_phase['tables']:
            schedule['phases'].append(current_phase)
            schedule['total_estimated_hours'] += current_phase['estimated_hours']
            schedule['total_estimated_cost'] += self.calculate_phase_cost(current_phase)
        
        return schedule
    
    def estimate_load_time(self, table_name, volume_gb):
        """Estimate load time based on table size and complexity"""
        # Base estimate: 1 hour per 100GB for SMALL warehouse
        base_hours = volume_gb / 100
        
        # Adjust for table complexity
        complexity_factors = {
            'simple': 1.0,
            'medium': 1.2,
            'complex': 1.5
        }
        
        complexity = self.assess_table_complexity(table_name)
        factor = complexity_factors.get(complexity, 1.2)
        
        return base_hours * factor
    
    def assess_table_complexity(self, table_name):
        """Assess table complexity for load time estimation"""
        # This would analyze table structure, indexes, constraints, etc.
        # For now, return a default complexity
        return 'medium'
```

---

## 4. CDC Performance Optimization

### 4.1 CDC Merge Optimization

**Optimized MERGE Strategies:**

```python
class CDCOptimizer:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def generate_optimized_merge_sql(self, table_name, stage_name):
        """Generate optimized MERGE statement for CDC"""
        # Get table structure
        columns = self.get_table_columns(table_name)
        pk_columns = self.get_primary_key_columns(table_name)
        
        # Build MERGE statement
        merge_sql = f"""
        MERGE INTO {table_name} t
        USING (
            SELECT * FROM @{stage_name}
            WHERE metadata$filename LIKE '%{table_name}%'
        ) s
        ON {self.build_join_condition(pk_columns)}
        WHEN MATCHED AND s.OP_TYPE = 'D' THEN DELETE
        WHEN MATCHED AND s.OP_TYPE IN ('U', 'I') THEN UPDATE SET
            {self.build_update_set(columns, pk_columns)}
        WHEN NOT MATCHED AND s.OP_TYPE IN ('I', 'U') THEN INSERT (
            {', '.join(columns)}
        ) VALUES (
            {', '.join([f's.{col}' for col in columns])}
        );
        """
        
        return merge_sql
    
    def optimize_cdc_frequency(self, table_name, change_volume):
        """Optimize CDC frequency based on change volume"""
        if change_volume < 1000:  # Low change volume
            return {
                'frequency_minutes': 15,
                'warehouse_size': 'XSMALL',
                'batch_size': 10000
            }
        elif change_volume < 10000:  # Medium change volume
            return {
                'frequency_minutes': 5,
                'warehouse_size': 'SMALL',
                'batch_size': 50000
            }
        else:  # High change volume
            return {
                'frequency_minutes': 1,
                'warehouse_size': 'MEDIUM',
                'batch_size': 100000
            }
    
    def monitor_cdc_performance(self, table_name):
        """Monitor CDC performance metrics"""
        query = f"""
        SELECT 
            START_TIME,
            END_TIME,
            TOTAL_ELAPSED_TIME,
            ROWS_PRODUCED,
            CREDITS_USED
        FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
        WHERE QUERY_TEXT LIKE '%MERGE INTO {table_name}%'
        AND START_TIME >= DATEADD(hour, -24, CURRENT_TIMESTAMP())
        ORDER BY START_TIME DESC
        """
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        
        cdc_metrics = []
        for row in cursor.fetchall():
            cdc_metrics.append({
                'start_time': row[0],
                'end_time': row[1],
                'elapsed_time': row[2],
                'rows_processed': row[3],
                'credits_used': row[4]
            })
        
        return cdc_metrics
```

---

## 5. Cost Optimization

### 5.1 Cost Monitoring and Optimization

**Cost Optimization Strategy:**

```python
class CostOptimizer:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def monitor_warehouse_costs(self, time_window_days=7):
        """Monitor warehouse costs over time window"""
        query = f"""
        SELECT 
            WAREHOUSE_NAME,
            DATE(START_TIME) as usage_date,
            SUM(CREDITS_USED) as total_credits,
            SUM(CREDITS_USED) * 3.0 as estimated_cost_usd
        FROM TABLE(INFORMATION_SCHEMA.WAREHOUSE_METERING_HISTORY())
        WHERE START_TIME >= DATEADD(day, -{time_window_days}, CURRENT_DATE())
        GROUP BY WAREHOUSE_NAME, DATE(START_TIME)
        ORDER BY usage_date DESC, total_credits DESC
        """
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        
        cost_data = []
        for row in cursor.fetchall():
            cost_data.append({
                'warehouse': row[0],
                'date': row[1],
                'credits': row[2],
                'cost_usd': row[3]
            })
        
        return cost_data
    
    def optimize_warehouse_schedule(self, usage_patterns):
        """Optimize warehouse schedule based on usage patterns"""
        optimizations = []
        
        for warehouse, pattern in usage_patterns.items():
            # Identify idle periods
            idle_periods = self.identify_idle_periods(pattern)
            
            if idle_periods:
                optimizations.append({
                    'warehouse': warehouse,
                    'action': 'auto_suspend',
                    'suspend_after_minutes': 5,
                    'estimated_savings': self.calculate_suspend_savings(idle_periods)
                })
            
            # Identify peak usage periods
            peak_periods = self.identify_peak_periods(pattern)
            
            if peak_periods:
                optimizations.append({
                    'warehouse': warehouse,
                    'action': 'auto_scale',
                    'min_clusters': 1,
                    'max_clusters': 4,
                    'estimated_savings': self.calculate_scale_savings(peak_periods)
                })
        
        return optimizations
    
    def recommend_right_sizing(self, warehouse_name, usage_history):
        """Recommend warehouse right-sizing based on usage"""
        # Analyze credit usage patterns
        avg_credits = sum(usage_history) / len(usage_history)
        max_credits = max(usage_history)
        
        # Current warehouse size
        current_size = self.get_warehouse_size(warehouse_name)
        
        # Recommend optimal size
        if avg_credits < 1 and max_credits < 2:
            recommended_size = 'XSMALL'
        elif avg_credits < 5 and max_credits < 10:
            recommended_size = 'SMALL'
        elif avg_credits < 20 and max_credits < 40:
            recommended_size = 'MEDIUM'
        else:
            recommended_size = 'LARGE'
        
        return {
            'current_size': current_size,
            'recommended_size': recommended_size,
            'estimated_savings': self.calculate_sizing_savings(current_size, recommended_size),
            'reasoning': f'Average usage: {avg_credits:.2f} credits, Peak: {max_credits:.2f} credits'
        }
```

---

## 6. Performance Testing and Validation

### 6.1 Performance Testing Framework

**Performance Test Suite:**

```python
class PerformanceTestSuite:
    def __init__(self, conn_params):
        self.conn = snowflake.connector.connect(**conn_params)
    
    def run_performance_tests(self, test_queries):
        """Run comprehensive performance tests"""
        test_results = {
            'timestamp': datetime.now().isoformat(),
            'tests': {}
        }
        
        for test_name, query in test_queries.items():
            print(f"Running performance test: {test_name}")
            
            # Warm up
            self.warm_up_query(query)
            
            # Run test multiple times
            execution_times = []
            for i in range(5):
                start_time = time.time()
                cursor = self.conn.cursor()
                cursor.execute(query)
                results = cursor.fetchall()
                end_time = time.time()
                
                execution_times.append(end_time - start_time)
            
            # Calculate statistics
            avg_time = sum(execution_times) / len(execution_times)
            min_time = min(execution_times)
            max_time = max(execution_times)
            
            test_results['tests'][test_name] = {
                'avg_execution_time': avg_time,
                'min_execution_time': min_time,
                'max_execution_time': max_time,
                'row_count': len(results),
                'credits_used': self.get_credits_used()
            }
        
        return test_results
    
    def compare_performance(self, baseline_results, current_results):
        """Compare current performance against baseline"""
        comparison = {
            'timestamp': datetime.now().isoformat(),
            'comparisons': {}
        }
        
        for test_name in baseline_results['tests']:
            if test_name in current_results['tests']:
                baseline = baseline_results['tests'][test_name]
                current = current_results['tests'][test_name]
                
                time_change = ((current['avg_execution_time'] - baseline['avg_execution_time']) / 
                             baseline['avg_execution_time']) * 100
                
                comparison['comparisons'][test_name] = {
                    'baseline_time': baseline['avg_execution_time'],
                    'current_time': current['avg_execution_time'],
                    'time_change_percent': time_change,
                    'performance_trend': 'improved' if time_change < 0 else 'degraded',
                    'credits_change': current['credits_used'] - baseline['credits_used']
                }
        
        return comparison
```

---

## 7. Implementation Checklist

### Phase 1: Baseline and Monitoring
- [ ] Establish performance baseline for key queries
- [ ] Set up performance monitoring dashboards
- [ ] Configure warehouse auto-scaling
- [ ] Implement cost monitoring

### Phase 2: Optimization
- [ ] Analyze and optimize clustering keys
- [ ] Implement query optimization recommendations
- [ ] Optimize COPY commands and file sizes
- [ ] Configure optimal warehouse sizing

### Phase 3: Testing and Validation
- [ ] Run performance test suite
- [ ] Validate optimization improvements
- [ ] Compare against baseline metrics
- [ ] Document performance improvements

### Phase 4: Ongoing Monitoring
- [ ] Set up automated performance alerts
- [ ] Implement cost optimization recommendations
- [ ] Monitor CDC performance
- [ ] Regular performance reviews

---

## 8. Performance Metrics and Reporting

### 8.1 Performance Dashboard

**Key Metrics to Track:**
- Query response time trends
- Warehouse utilization
- Cost per query
- CDC lag and performance
- Data loading throughput

### 8.2 Performance Alerts

**Alert Thresholds:**
- Query response time > 30 seconds
- Warehouse utilization > 80%
- Cost increase > 20% week-over-week
- CDC lag > 5 minutes
- Failed queries > 5% of total

---

This comprehensive performance optimization strategy ensures that the Snowflake environment is tuned for optimal performance and cost efficiency throughout the migration and beyond.
