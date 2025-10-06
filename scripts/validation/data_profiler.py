#!/usr/bin/env python3
"""
Data Profiler Script for Teradata to Snowflake Migration

This script profiles data quality for tables in Teradata including:
- Completeness analysis (null percentages)
- Accuracy validation (data format validation)
- Consistency checks (cross-table validation)
- Uniqueness analysis (duplicate detection)
- Validity assessment (business rule validation)

Usage:
    python data_profiler.py --database DATABASE_NAME --tables table1,table2 --output data_quality_report.json
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

import teradatasql
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/data_profiler.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class DataProfiler:
    """Data quality profiler for Teradata tables"""
    
    def __init__(self, conn_params: Dict[str, str]):
        """Initialize data profiler with connection parameters"""
        self.conn_params = conn_params
        self.conn = None
        self.quality_report = {
            'profiling_date': datetime.now().isoformat(),
            'database': None,
            'tables': {},
            'summary': {
                'total_tables': 0,
                'tables_with_issues': 0,
                'critical_issues': 0,
                'major_issues': 0,
                'minor_issues': 0
            }
        }
    
    def connect(self) -> bool:
        """Establish connection to Teradata"""
        try:
            self.conn = teradatasql.connect(**self.conn_params)
            logger.info("Successfully connected to Teradata")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Teradata: {e}")
            return False
    
    def disconnect(self):
        """Close connection to Teradata"""
        if self.conn:
            self.conn.close()
            logger.info("Disconnected from Teradata")
    
    def get_table_row_count(self, database: str, table: str) -> int:
        """Get total row count for a table"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM {database}.{table}")
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to get row count for {database}.{table}: {e}")
            return 0
    
    def get_column_null_count(self, database: str, table: str, column: str) -> int:
        """Get null count for a column"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM {database}.{table} WHERE {column} IS NULL")
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to get null count for {database}.{table}.{column}: {e}")
            return 0
    
    def get_column_distinct_count(self, database: str, table: str, column: str) -> int:
        """Get distinct count for a column"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT COUNT(DISTINCT {column}) FROM {database}.{table}")
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to get distinct count for {database}.{table}.{column}: {e}")
            return 0
    
    def get_column_min_max_values(self, database: str, table: str, column: str) -> Tuple[Any, Any]:
        """Get min and max values for a column"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT MIN({column}), MAX({column}) FROM {database}.{table}")
            result = cursor.fetchone()
            return result[0], result[1]
        except Exception as e:
            logger.error(f"Failed to get min/max values for {database}.{table}.{column}: {e}")
            return None, None
    
    def get_column_sample_values(self, database: str, table: str, column: str, limit: int = 10) -> List[Any]:
        """Get sample values for a column"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT DISTINCT {column} FROM {database}.{table} WHERE {column} IS NOT NULL LIMIT {limit}")
            return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get sample values for {database}.{table}.{column}: {e}")
            return []
    
    def get_column_avg_length(self, database: str, table: str, column: str) -> Optional[float]:
        """Get average length for string columns"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT AVG(LENGTH({column})) FROM {database}.{table} WHERE {column} IS NOT NULL")
            result = cursor.fetchone()
            return result[0] if result[0] else None
        except Exception as e:
            logger.error(f"Failed to get average length for {database}.{table}.{column}: {e}")
            return None
    
    def validate_email_format(self, database: str, table: str, column: str) -> int:
        """Validate email format (basic validation)"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"""
                SELECT COUNT(*) 
                FROM {database}.{table} 
                WHERE {column} IS NOT NULL 
                AND {column} NOT LIKE '%@%.%'
            """)
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to validate email format for {database}.{table}.{column}: {e}")
            return 0
    
    def validate_phone_format(self, database: str, table: str, column: str) -> int:
        """Validate phone format (basic validation)"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"""
                SELECT COUNT(*) 
                FROM {database}.{table} 
                WHERE {column} IS NOT NULL 
                AND {column} NOT LIKE '%+%'
                AND {column} NOT LIKE '%-%'
                AND {column} NOT LIKE '%(%'
                AND {column} NOT LIKE '%)%'
                AND LENGTH(TRIM({column})) < 10
            """)
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to validate phone format for {database}.{table}.{column}: {e}")
            return 0
    
    def validate_date_format(self, database: str, table: str, column: str) -> int:
        """Validate date format"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"""
                SELECT COUNT(*) 
                FROM {database}.{table} 
                WHERE {column} IS NOT NULL 
                AND {column} < '1900-01-01'
            """)
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to validate date format for {database}.{table}.{column}: {e}")
            return 0
    
    def check_referential_integrity(self, database: str, table: str, column: str, 
                                  referenced_table: str, referenced_column: str) -> int:
        """Check referential integrity"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"""
                SELECT COUNT(*) 
                FROM {database}.{table} t1
                LEFT JOIN {database}.{referenced_table} t2 ON t1.{column} = t2.{referenced_column}
                WHERE t1.{column} IS NOT NULL 
                AND t2.{referenced_column} IS NULL
            """)
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Failed to check referential integrity for {database}.{table}.{column}: {e}")
            return 0
    
    def profile_table(self, database: str, table: str, columns: List[str]) -> Dict[str, Any]:
        """Profile data quality for a table"""
        try:
            logger.info(f"Profiling table: {database}.{table}")
            
            # Get table row count
            total_rows = self.get_table_row_count(database, table)
            
            table_profile = {
                'table_name': table,
                'database': database,
                'total_rows': total_rows,
                'profiling_date': datetime.now().isoformat(),
                'columns': {},
                'quality_issues': [],
                'quality_score': 100
            }
            
            # Profile each column
            for column in columns:
                logger.info(f"Profiling column: {column}")
                
                column_profile = {
                    'column_name': column,
                    'null_count': 0,
                    'null_percentage': 0,
                    'distinct_count': 0,
                    'duplicate_count': 0,
                    'min_value': None,
                    'max_value': None,
                    'avg_length': None,
                    'sample_values': [],
                    'quality_issues': []
                }
                
                # Get null count and percentage
                null_count = self.get_column_null_count(database, table, column)
                null_percentage = (null_count / total_rows * 100) if total_rows > 0 else 0
                column_profile['null_count'] = null_count
                column_profile['null_percentage'] = round(null_percentage, 2)
                
                # Get distinct count
                distinct_count = self.get_column_distinct_count(database, table, column)
                column_profile['distinct_count'] = distinct_count
                column_profile['duplicate_count'] = total_rows - distinct_count
                
                # Get min/max values
                min_val, max_val = self.get_column_min_max_values(database, table, column)
                column_profile['min_value'] = str(min_val) if min_val is not None else None
                column_profile['max_value'] = str(max_val) if max_val is not None else None
                
                # Get sample values
                sample_values = self.get_column_sample_values(database, table, column)
                column_profile['sample_values'] = [str(v) for v in sample_values]
                
                # Get average length for string columns
                avg_length = self.get_column_avg_length(database, table, column)
                column_profile['avg_length'] = round(avg_length, 2) if avg_length else None
                
                # Identify quality issues
                quality_issues = []
                
                # High null percentage
                if null_percentage > 50:
                    severity = 'HIGH' if null_percentage > 80 else 'MEDIUM'
                    quality_issues.append({
                        'type': 'high_nulls',
                        'severity': severity,
                        'value': null_percentage,
                        'threshold': 50,
                        'description': f'High null percentage: {null_percentage:.2f}%'
                    })
                
                # Low cardinality (potential duplicates)
                if distinct_count < total_rows * 0.1:
                    quality_issues.append({
                        'type': 'low_cardinality',
                        'severity': 'MEDIUM',
                        'value': distinct_count,
                        'percentage': (distinct_count / total_rows * 100),
                        'description': f'Low cardinality: {distinct_count} distinct values'
                    })
                
                # Data format validation
                column_upper = column.upper()
                if 'EMAIL' in column_upper:
                    invalid_emails = self.validate_email_format(database, table, column)
                    if invalid_emails > 0:
                        quality_issues.append({
                            'type': 'invalid_email_format',
                            'severity': 'MEDIUM',
                            'value': invalid_emails,
                            'description': f'Invalid email format: {invalid_emails} records'
                        })
                
                if 'PHONE' in column_upper:
                    invalid_phones = self.validate_phone_format(database, table, column)
                    if invalid_phones > 0:
                        quality_issues.append({
                            'type': 'invalid_phone_format',
                            'severity': 'LOW',
                            'value': invalid_phones,
                            'description': f'Invalid phone format: {invalid_phones} records'
                        })
                
                if 'DATE' in column_upper or 'TIME' in column_upper:
                    invalid_dates = self.validate_date_format(database, table, column)
                    if invalid_dates > 0:
                        quality_issues.append({
                            'type': 'invalid_date_format',
                            'severity': 'HIGH',
                            'value': invalid_dates,
                            'description': f'Invalid date format: {invalid_dates} records'
                        })
                
                column_profile['quality_issues'] = quality_issues
                table_profile['columns'][column] = column_profile
            
            # Calculate table quality score
            total_issues = sum(len(col['quality_issues']) for col in table_profile['columns'].values())
            critical_issues = sum(1 for col in table_profile['columns'].values() 
                                for issue in col['quality_issues'] if issue['severity'] == 'HIGH')
            
            table_profile['quality_score'] = max(0, 100 - (total_issues * 5) - (critical_issues * 10))
            table_profile['quality_issues'] = [
                issue for col in table_profile['columns'].values() 
                for issue in col['quality_issues']
            ]
            
            logger.info(f"Completed profiling table: {database}.{table} (Quality Score: {table_profile['quality_score']})")
            return table_profile
            
        except Exception as e:
            logger.error(f"Failed to profile table {database}.{table}: {e}")
            return {
                'table_name': table,
                'database': database,
                'error': str(e),
                'quality_score': 0
            }
    
    def profile_database(self, database: str, tables: List[str]) -> Dict[str, Any]:
        """Profile data quality for multiple tables"""
        try:
            logger.info(f"Starting data profiling for database: {database}")
            
            self.quality_report['database'] = database
            self.quality_report['summary']['total_tables'] = len(tables)
            
            # Get column information for each table
            cursor = self.conn.cursor()
            
            for table in tables:
                logger.info(f"Getting column information for table: {table}")
                
                # Get columns for the table
                cursor.execute(f"""
                    SELECT COLUMNNAME 
                    FROM DBC.COLUMNSV 
                    WHERE DATABASENAME = '{database}'
                    AND TABLENAME = '{table}'
                    ORDER BY COLUMNID
                """)
                
                columns = [row[0] for row in cursor.fetchall()]
                
                if not columns:
                    logger.warning(f"No columns found for table: {table}")
                    continue
                
                # Profile the table
                table_profile = self.profile_table(database, table, columns)
                self.quality_report['tables'][table] = table_profile
            
            # Calculate summary statistics
            self.calculate_summary_statistics()
            
            logger.info(f"Data profiling completed for {len(tables)} tables")
            return self.quality_report
            
        except Exception as e:
            logger.error(f"Data profiling failed: {e}")
            raise
    
    def calculate_summary_statistics(self):
        """Calculate summary statistics for the quality report"""
        try:
            tables = self.quality_report['tables']
            
            critical_issues = 0
            major_issues = 0
            minor_issues = 0
            tables_with_issues = 0
            
            for table_name, table_info in tables.items():
                if 'error' in table_info:
                    continue
                
                has_issues = False
                for column_name, column_info in table_info.get('columns', {}).items():
                    for issue in column_info.get('quality_issues', []):
                        has_issues = True
                        if issue['severity'] == 'HIGH':
                            critical_issues += 1
                        elif issue['severity'] == 'MEDIUM':
                            major_issues += 1
                        else:
                            minor_issues += 1
                
                if has_issues:
                    tables_with_issues += 1
            
            self.quality_report['summary'] = {
                'total_tables': len(tables),
                'tables_with_issues': tables_with_issues,
                'critical_issues': critical_issues,
                'major_issues': major_issues,
                'minor_issues': minor_issues,
                'overall_quality_score': round(
                    sum(t.get('quality_score', 0) for t in tables.values()) / len(tables) if tables else 0, 2
                )
            }
            
        except Exception as e:
            logger.error(f"Failed to calculate summary statistics: {e}")
    
    def save_quality_report(self, output_file: str):
        """Save quality report to JSON file"""
        try:
            with open(output_file, 'w') as f:
                json.dump(self.quality_report, f, indent=2, default=str)
            logger.info(f"Quality report saved to: {output_file}")
        except Exception as e:
            logger.error(f"Failed to save quality report: {e}")
            raise


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Teradata Data Quality Profiler')
    parser.add_argument('--database', required=True, help='Database name to profile')
    parser.add_argument('--tables', required=True, help='Comma-separated list of tables to profile')
    parser.add_argument('--output', required=True, help='Output JSON file path')
    parser.add_argument('--host', required=True, help='Teradata host')
    parser.add_argument('--user', required=True, help='Teradata username')
    parser.add_argument('--password', required=True, help='Teradata password')
    parser.add_argument('--port', type=int, default=1025, help='Teradata port')
    
    args = parser.parse_args()
    
    # Connection parameters
    conn_params = {
        'host': args.host,
        'user': args.user,
        'password': args.password,
        'port': args.port
    }
    
    # Parse tables
    tables = [t.strip() for t in args.tables.split(',')]
    
    # Initialize data profiler
    profiler = DataProfiler(conn_params)
    
    try:
        # Connect to Teradata
        if not profiler.connect():
            sys.exit(1)
        
        # Profile database
        quality_report = profiler.profile_database(args.database, tables)
        
        # Save results
        profiler.save_quality_report(args.output)
        
        logger.info("Data profiling completed successfully")
        
    except Exception as e:
        logger.error(f"Data profiling failed: {e}")
        sys.exit(1)
    
    finally:
        profiler.disconnect()


if __name__ == '__main__':
    main()
