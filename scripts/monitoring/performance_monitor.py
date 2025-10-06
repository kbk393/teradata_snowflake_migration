#!/usr/bin/env python3
"""
Performance Monitor Script for Snowflake Migration

This script monitors Snowflake performance metrics including:
- Query performance and execution times
- Warehouse usage and credit consumption
- System performance and resource utilization
- Performance trends and optimization opportunities

Usage:
    python performance_monitor.py --config config.json --output performance_report.json
"""

import argparse
import json
import logging
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

import snowflake.connector
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/performance_monitor.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Performance monitor for Snowflake"""
    
    def __init__(self, conn_params: Dict[str, str]):
        """Initialize performance monitor with connection parameters"""
        self.conn_params = conn_params
        self.conn = None
        self.performance_report = {
            'monitoring_date': datetime.now().isoformat(),
            'warehouse_performance': {},
            'query_performance': {},
            'resource_usage': {},
            'optimization_opportunities': [],
            'alerts': []
        }
    
    def connect(self) -> bool:
        """Establish connection to Snowflake"""
        try:
            self.conn = snowflake.connector.connect(**self.conn_params)
            logger.info("Successfully connected to Snowflake")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Snowflake: {e}")
            return False
    
    def disconnect(self):
        """Close connection to Snowflake"""
        if self.conn:
            self.conn.close()
            logger.info("Disconnected from Snowflake")
    
    def get_warehouse_performance(self, hours_back: int = 24) -> Dict[str, Any]:
        """Get warehouse performance metrics"""
        try:
            cursor = self.conn.cursor()
            
            query = f"""
                SELECT 
                    WAREHOUSE_NAME,
                    WAREHOUSE_SIZE,
                    DATE(START_TIME) as usage_date,
                    HOUR(START_TIME) as usage_hour,
                    COUNT(*) as query_count,
                    SUM(CREDITS_USED) as total_credits,
                    AVG(CREDITS_USED) as avg_credits_per_query,
                    MAX(CREDITS_USED) as max_credits_per_query,
                    AVG(TOTAL_ELAPSED_TIME) as avg_execution_time,
                    MAX(TOTAL_ELAPSED_TIME) as max_execution_time,
                    AVG(ROWS_PRODUCED) as avg_rows_produced,
                    AVG(BYTES_SCANNED) as avg_bytes_scanned
                FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
                WHERE START_TIME >= DATEADD(hour, -{hours_back}, CURRENT_TIMESTAMP())
                  AND WAREHOUSE_NAME IS NOT NULL
                GROUP BY WAREHOUSE_NAME, WAREHOUSE_SIZE, DATE(START_TIME), HOUR(START_TIME)
                ORDER BY usage_date DESC, usage_hour DESC
            """
            
            cursor.execute(query)
            results = cursor.fetchall()
            
            warehouse_performance = {}
            for row in results:
                warehouse_name = row[0]
                if warehouse_name not in warehouse_performance:
                    warehouse_performance[warehouse_name] = {
                        'warehouse_name': warehouse_name,
                        'warehouse_size': row[1],
                        'usage_patterns': [],
                        'summary': {
                            'total_queries': 0,
                            'total_credits': 0,
                            'avg_credits_per_query': 0,
                            'avg_execution_time': 0,
                            'efficiency_rating': 'UNKNOWN'
                        }
                    }
                
                usage_pattern = {
                    'date': row[2].isoformat() if row[2] else None,
                    'hour': row[3],
                    'query_count': row[4],
                    'total_credits': row[5],
                    'avg_credits_per_query': row[6],
                    'max_credits_per_query': row[7],
                    'avg_execution_time': row[8],
                    'max_execution_time': row[9],
                    'avg_rows_produced': row[10],
                    'avg_bytes_scanned': row[11]
                }
                
                warehouse_performance[warehouse_name]['usage_patterns'].append(usage_pattern)
                
                # Update summary
                summary = warehouse_performance[warehouse_name]['summary']
                summary['total_queries'] += row[4]
                summary['total_credits'] += row[5]
            
            # Calculate efficiency ratings
            for warehouse_name, perf_data in warehouse_performance.items():
                summary = perf_data['summary']
                if summary['total_queries'] > 0:
                    summary['avg_credits_per_query'] = summary['total_credits'] / summary['total_queries']
                    summary['avg_execution_time'] = sum(p['avg_execution_time'] for p in perf_data['usage_patterns']) / len(perf_data['usage_patterns'])
                    
                    # Determine efficiency rating
                    if summary['avg_credits_per_query'] <= 0.5:
                        summary['efficiency_rating'] = 'EFFICIENT'
                    elif summary['avg_credits_per_query'] <= 1.0:
                        summary['efficiency_rating'] = 'MODERATE'
                    else:
                        summary['efficiency_rating'] = 'INEFFICIENT'
            
            logger.info(f"Retrieved warehouse performance for {len(warehouse_performance)} warehouses")
            return warehouse_performance
            
        except Exception as e:
            logger.error(f"Failed to get warehouse performance: {e}")
            return {}
    
    def get_query_performance(self, hours_back: int = 24) -> Dict[str, Any]:
        """Get query performance metrics"""
        try:
            cursor = self.conn.cursor()
            
            query = f"""
                SELECT 
                    QUERY_ID,
                    QUERY_TEXT,
                    START_TIME,
                    END_TIME,
                    TOTAL_ELAPSED_TIME,
                    WAREHOUSE_NAME,
                    WAREHOUSE_SIZE,
                    CREDITS_USED,
                    ROWS_PRODUCED,
                    BYTES_SCANNED,
                    CASE 
                        WHEN TOTAL_ELAPSED_TIME <= 5 THEN 'FAST'
                        WHEN TOTAL_ELAPSED_TIME <= 30 THEN 'MODERATE'
                        ELSE 'SLOW'
                    END as performance_category
                FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
                WHERE START_TIME >= DATEADD(hour, -{hours_back}, CURRENT_TIMESTAMP())
                  AND WAREHOUSE_NAME IS NOT NULL
                ORDER BY START_TIME DESC
            """
            
            cursor.execute(query)
            results = cursor.fetchall()
            
            query_performance = {
                'total_queries': len(results),
                'performance_summary': {
                    'fast_queries': 0,
                    'moderate_queries': 0,
                    'slow_queries': 0,
                    'avg_execution_time': 0,
                    'max_execution_time': 0,
                    'total_credits_used': 0
                },
                'slow_queries': [],
                'high_credit_queries': [],
                'performance_trends': []
            }
            
            total_execution_time = 0
            max_execution_time = 0
            total_credits = 0
            
            for row in results:
                query_id = row[0]
                query_text = row[1][:100] + '...' if len(row[1]) > 100 else row[1]
                start_time = row[2]
                end_time = row[3]
                elapsed_time = row[4]
                warehouse_name = row[5]
                warehouse_size = row[6]
                credits_used = row[7]
                rows_produced = row[8]
                bytes_scanned = row[9]
                performance_category = row[10]
                
                # Update performance summary
                if performance_category == 'FAST':
                    query_performance['performance_summary']['fast_queries'] += 1
                elif performance_category == 'MODERATE':
                    query_performance['performance_summary']['moderate_queries'] += 1
                else:
                    query_performance['performance_summary']['slow_queries'] += 1
                
                total_execution_time += elapsed_time
                max_execution_time = max(max_execution_time, elapsed_time)
                total_credits += credits_used
                
                # Identify slow queries
                if elapsed_time > 30:
                    query_performance['slow_queries'].append({
                        'query_id': query_id,
                        'query_text': query_text,
                        'execution_time': elapsed_time,
                        'warehouse_name': warehouse_name,
                        'warehouse_size': warehouse_size,
                        'credits_used': credits_used,
                        'rows_produced': rows_produced,
                        'bytes_scanned': bytes_scanned
                    })
                
                # Identify high credit queries
                if credits_used > 5:
                    query_performance['high_credit_queries'].append({
                        'query_id': query_id,
                        'query_text': query_text,
                        'execution_time': elapsed_time,
                        'warehouse_name': warehouse_name,
                        'warehouse_size': warehouse_size,
                        'credits_used': credits_used,
                        'rows_produced': rows_produced,
                        'bytes_scanned': bytes_scanned
                    })
            
            # Calculate averages
            if query_performance['total_queries'] > 0:
                query_performance['performance_summary']['avg_execution_time'] = total_execution_time / query_performance['total_queries']
                query_performance['performance_summary']['max_execution_time'] = max_execution_time
                query_performance['performance_summary']['total_credits_used'] = total_credits
            
            logger.info(f"Retrieved query performance for {query_performance['total_queries']} queries")
            return query_performance
            
        except Exception as e:
            logger.error(f"Failed to get query performance: {e}")
            return {}
    
    def get_resource_usage(self, hours_back: int = 24) -> Dict[str, Any]:
        """Get resource usage metrics"""
        try:
            cursor = self.conn.cursor()
            
            query = f"""
                SELECT 
                    WAREHOUSE_NAME,
                    WAREHOUSE_SIZE,
                    DATE(START_TIME) as usage_date,
                    SUM(CREDITS_USED) as daily_credits,
                    COUNT(*) as daily_queries,
                    AVG(TOTAL_ELAPSED_TIME) as avg_execution_time,
                    MAX(TOTAL_ELAPSED_TIME) as max_execution_time
                FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY())
                WHERE START_TIME >= DATEADD(hour, -{hours_back}, CURRENT_TIMESTAMP())
                  AND WAREHOUSE_NAME IS NOT NULL
                GROUP BY WAREHOUSE_NAME, WAREHOUSE_SIZE, DATE(START_TIME)
                ORDER BY usage_date DESC
            """
            
            cursor.execute(query)
            results = cursor.fetchall()
            
            resource_usage = {
                'daily_usage': [],
                'warehouse_summary': {},
                'cost_analysis': {
                    'total_credits': 0,
                    'estimated_cost_usd': 0,
                    'cost_per_warehouse': {}
                }
            }
            
            total_credits = 0
            
            for row in results:
                warehouse_name = row[0]
                warehouse_size = row[1]
                usage_date = row[2]
                daily_credits = row[3]
                daily_queries = row[4]
                avg_execution_time = row[5]
                max_execution_time = row[6]
                
                daily_usage = {
                    'warehouse_name': warehouse_name,
                    'warehouse_size': warehouse_size,
                    'date': usage_date.isoformat() if usage_date else None,
                    'credits_used': daily_credits,
                    'queries_executed': daily_queries,
                    'avg_execution_time': avg_execution_time,
                    'max_execution_time': max_execution_time,
                    'estimated_cost_usd': daily_credits * 3.0
                }
                
                resource_usage['daily_usage'].append(daily_usage)
                total_credits += daily_credits
                
                # Update warehouse summary
                if warehouse_name not in resource_usage['warehouse_summary']:
                    resource_usage['warehouse_summary'][warehouse_name] = {
                        'warehouse_name': warehouse_name,
                        'warehouse_size': warehouse_size,
                        'total_credits': 0,
                        'total_queries': 0,
                        'avg_execution_time': 0,
                        'estimated_cost_usd': 0
                    }
                
                summary = resource_usage['warehouse_summary'][warehouse_name]
                summary['total_credits'] += daily_credits
                summary['total_queries'] += daily_queries
                summary['estimated_cost_usd'] = summary['total_credits'] * 3.0
                resource_usage['cost_analysis']['cost_per_warehouse'][warehouse_name] = summary['estimated_cost_usd']
            
            # Update cost analysis
            resource_usage['cost_analysis']['total_credits'] = total_credits
            resource_usage['cost_analysis']['estimated_cost_usd'] = total_credits * 3.0
            
            logger.info(f"Retrieved resource usage for {len(resource_usage['daily_usage'])} daily records")
            return resource_usage
            
        except Exception as e:
            logger.error(f"Failed to get resource usage: {e}")
            return {}
    
    def identify_optimization_opportunities(self, warehouse_performance: Dict[str, Any], 
                                         query_performance: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify performance optimization opportunities"""
        try:
            opportunities = []
            
            # Warehouse right-sizing opportunities
            for warehouse_name, perf_data in warehouse_performance.items():
                summary = perf_data['summary']
                warehouse_size = perf_data['warehouse_size']
                
                # Check for underutilized warehouses
                if summary['avg_credits_per_query'] < 0.5 and warehouse_size in ['LARGE', 'XLARGE', 'X2LARGE', 'X3LARGE', 'X4LARGE']:
                    opportunities.append({
                        'type': 'WAREHOUSE_RIGHT_SIZING',
                        'warehouse_name': warehouse_name,
                        'current_size': warehouse_size,
                        'recommendation': f'Consider downsizing from {warehouse_size}',
                        'potential_savings': f'Reduce credit usage by ~50%',
                        'priority': 'HIGH',
                        'impact': 'COST_SAVINGS'
                    })
                
                # Check for inefficient warehouses
                if summary['efficiency_rating'] == 'INEFFICIENT':
                    opportunities.append({
                        'type': 'WAREHOUSE_OPTIMIZATION',
                        'warehouse_name': warehouse_name,
                        'current_size': warehouse_size,
                        'recommendation': 'Optimize warehouse configuration',
                        'potential_savings': f'Improve efficiency rating',
                        'priority': 'MEDIUM',
                        'impact': 'PERFORMANCE_IMPROVEMENT'
                    })
            
            # Query optimization opportunities
            slow_queries = query_performance.get('slow_queries', [])
            if len(slow_queries) > 10:
                opportunities.append({
                    'type': 'QUERY_OPTIMIZATION',
                    'warehouse_name': 'MULTIPLE',
                    'current_size': 'N/A',
                    'recommendation': f'Optimize {len(slow_queries)} slow queries',
                    'potential_savings': 'Reduce execution time by 50%',
                    'priority': 'HIGH',
                    'impact': 'PERFORMANCE_IMPROVEMENT'
                })
            
            high_credit_queries = query_performance.get('high_credit_queries', [])
            if len(high_credit_queries) > 5:
                opportunities.append({
                    'type': 'HIGH_CREDIT_QUERY_OPTIMIZATION',
                    'warehouse_name': 'MULTIPLE',
                    'current_size': 'N/A',
                    'recommendation': f'Optimize {len(high_credit_queries)} high credit queries',
                    'potential_savings': 'Reduce credit usage by 30%',
                    'priority': 'HIGH',
                    'impact': 'COST_SAVINGS'
                })
            
            logger.info(f"Identified {len(opportunities)} optimization opportunities")
            return opportunities
            
        except Exception as e:
            logger.error(f"Failed to identify optimization opportunities: {e}")
            return []
    
    def generate_alerts(self, warehouse_performance: Dict[str, Any], 
                       query_performance: Dict[str, Any], 
                       resource_usage: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate performance alerts"""
        try:
            alerts = []
            
            # High credit usage alert
            cost_analysis = resource_usage.get('cost_analysis', {})
            estimated_cost = cost_analysis.get('estimated_cost_usd', 0)
            if estimated_cost > 100:
                alerts.append({
                    'type': 'HIGH_COST_USAGE',
                    'severity': 'HIGH',
                    'message': f'Daily cost exceeds $100: ${estimated_cost:.2f}',
                    'recommendation': 'Review warehouse usage and optimize queries'
                })
            
            # Slow query alert
            slow_queries = query_performance.get('slow_queries', [])
            if len(slow_queries) > 20:
                alerts.append({
                    'type': 'HIGH_SLOW_QUERY_COUNT',
                    'severity': 'MEDIUM',
                    'message': f'High number of slow queries: {len(slow_queries)}',
                    'recommendation': 'Optimize slow queries for better performance'
                })
            
            # Inefficient warehouse alert
            for warehouse_name, perf_data in warehouse_performance.items():
                summary = perf_data['summary']
                if summary['efficiency_rating'] == 'INEFFICIENT':
                    alerts.append({
                        'type': 'INEFFICIENT_WAREHOUSE',
                        'severity': 'MEDIUM',
                        'message': f'Warehouse {warehouse_name} is inefficient',
                        'recommendation': 'Consider right-sizing or optimization'
                    })
            
            logger.info(f"Generated {len(alerts)} performance alerts")
            return alerts
            
        except Exception as e:
            logger.error(f"Failed to generate alerts: {e}")
            return []
    
    def monitor_performance(self, hours_back: int = 24) -> Dict[str, Any]:
        """Main method to monitor performance"""
        try:
            logger.info(f"Starting performance monitoring for last {hours_back} hours")
            
            # Get warehouse performance
            warehouse_performance = self.get_warehouse_performance(hours_back)
            self.performance_report['warehouse_performance'] = warehouse_performance
            
            # Get query performance
            query_performance = self.get_query_performance(hours_back)
            self.performance_report['query_performance'] = query_performance
            
            # Get resource usage
            resource_usage = self.get_resource_usage(hours_back)
            self.performance_report['resource_usage'] = resource_usage
            
            # Identify optimization opportunities
            optimization_opportunities = self.identify_optimization_opportunities(
                warehouse_performance, query_performance
            )
            self.performance_report['optimization_opportunities'] = optimization_opportunities
            
            # Generate alerts
            alerts = self.generate_alerts(warehouse_performance, query_performance, resource_usage)
            self.performance_report['alerts'] = alerts
            
            logger.info("Performance monitoring completed successfully")
            return self.performance_report
            
        except Exception as e:
            logger.error(f"Performance monitoring failed: {e}")
            raise
    
    def save_performance_report(self, output_file: str):
        """Save performance report to JSON file"""
        try:
            with open(output_file, 'w') as f:
                json.dump(self.performance_report, f, indent=2, default=str)
            logger.info(f"Performance report saved to: {output_file}")
        except Exception as e:
            logger.error(f"Failed to save performance report: {e}")
            raise


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Snowflake Performance Monitor')
    parser.add_argument('--config', required=True, help='Configuration JSON file')
    parser.add_argument('--output', required=True, help='Output JSON file path')
    parser.add_argument('--hours', type=int, default=24, help='Hours to look back for monitoring')
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        with open(args.config, 'r') as f:
            config = json.load(f)
        
        # Connection parameters
        conn_params = {
            'account': config['snowflake']['account'],
            'user': config['snowflake']['user'],
            'password': config['snowflake']['password'],
            'warehouse': config['snowflake']['warehouse'],
            'database': config['snowflake']['database'],
            'schema': config['snowflake']['schema']
        }
        
        # Initialize performance monitor
        monitor = PerformanceMonitor(conn_params)
        
        # Connect to Snowflake
        if not monitor.connect():
            sys.exit(1)
        
        # Monitor performance
        performance_report = monitor.monitor_performance(args.hours)
        
        # Save results
        monitor.save_performance_report(args.output)
        
        logger.info("Performance monitoring completed successfully")
        
    except Exception as e:
        logger.error(f"Performance monitoring failed: {e}")
        sys.exit(1)
    
    finally:
        if 'monitor' in locals():
            monitor.disconnect()


if __name__ == '__main__':
    main()
