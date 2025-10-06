#!/usr/bin/env python3
"""
Schema Discovery Script for Teradata to Snowflake Migration

This script extracts complete schema metadata from Teradata including:
- Table definitions and columns
- Primary keys, foreign keys, and constraints
- Indexes and clustering information
- Data types and nullability
- Comments and documentation

Usage:
    python schema_discovery.py --database DATABASE_NAME --output schema_inventory.json
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from typing import Dict, List, Any, Optional

import teradatasql
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/schema_discovery.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class SchemaDiscovery:
    """Schema discovery and extraction from Teradata"""
    
    def __init__(self, conn_params: Dict[str, str]):
        """Initialize schema discovery with connection parameters"""
        self.conn_params = conn_params
        self.conn = None
        self.schema_inventory = {
            'extraction_date': datetime.now().isoformat(),
            'database': None,
            'tables': {},
            'views': {},
            'procedures': {},
            'functions': {},
            'indexes': {},
            'constraints': {},
            'dependencies': {}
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
    
    def extract_database_info(self, database_name: str) -> Dict[str, Any]:
        """Extract basic database information"""
        try:
            cursor = self.conn.cursor()
            
            # Get database information
            cursor.execute(f"SELECT DATABASENAME FROM DBC.DATABASESV WHERE DATABASENAME = '{database_name}'")
            db_info = cursor.fetchone()
            
            if not db_info:
                raise ValueError(f"Database {database_name} not found")
            
            self.schema_inventory['database'] = database_name
            
            # Get table count
            cursor.execute(f"SELECT COUNT(*) FROM DBC.TABLESV WHERE DATABASENAME = '{database_name}'")
            table_count = cursor.fetchone()[0]
            
            # Get view count
            cursor.execute(f"SELECT COUNT(*) FROM DBC.VIEWSV WHERE DATABASENAME = '{database_name}'")
            view_count = cursor.fetchone()[0]
            
            # Get procedure count
            cursor.execute(f"SELECT COUNT(*) FROM DBC.PROCEDURESV WHERE DATABASENAME = '{database_name}'")
            procedure_count = cursor.fetchone()[0]
            
            return {
                'database_name': database_name,
                'table_count': table_count,
                'view_count': view_count,
                'procedure_count': procedure_count,
                'extraction_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to extract database info: {e}")
            raise
    
    def extract_tables(self, database_name: str) -> Dict[str, Any]:
        """Extract table information"""
        try:
            cursor = self.conn.cursor()
            
            # Get all tables
            cursor.execute(f"""
                SELECT 
                    TABLENAME,
                    TABLETYPE,
                    CREATETIMESTAMP,
                    LASTALTERTIMESTAMP,
                    COMMENTSTRING
                FROM DBC.TABLESV 
                WHERE DATABASENAME = '{database_name}'
                AND TABLETYPE = 'T'
                ORDER BY TABLENAME
            """)
            
            tables = {}
            for row in cursor.fetchall():
                table_name = row[0]
                tables[table_name] = {
                    'table_name': table_name,
                    'table_type': row[1],
                    'created_timestamp': row[2].isoformat() if row[2] else None,
                    'last_modified': row[3].isoformat() if row[3] else None,
                    'comment': row[4],
                    'columns': {},
                    'constraints': {},
                    'indexes': {},
                    'row_count': 0,
                    'size_mb': 0,
                    'has_timestamp': False,
                    'timestamp_column': None
                }
            
            logger.info(f"Found {len(tables)} tables in database {database_name}")
            return tables
            
        except Exception as e:
            logger.error(f"Failed to extract tables: {e}")
            raise
    
    def extract_columns(self, database_name: str, table_name: str) -> Dict[str, Any]:
        """Extract column information for a table"""
        try:
            cursor = self.conn.cursor()
            
            # Get column information
            cursor.execute(f"""
                SELECT 
                    COLUMNNAME,
                    COLUMNTYPE,
                    COLUMNLENGTH,
                    DECIMALTOTALDIGITS,
                    DECIMALFRACTIONALDIGITS,
                    NULLABLE,
                    DEFAULTVALUE,
                    COMMENTSTRING,
                    COLUMNID
                FROM DBC.COLUMNSV 
                WHERE DATABASENAME = '{database_name}'
                AND TABLENAME = '{table_name}'
                ORDER BY COLUMNID
            """)
            
            columns = {}
            for row in cursor.fetchall():
                col_name = row[0]
                columns[col_name] = {
                    'name': col_name,
                    'type': row[1],
                    'length': row[2],
                    'precision': row[3],
                    'scale': row[4],
                    'nullable': row[5] == 'Y',
                    'default': row[6],
                    'comment': row[7],
                    'position': row[8]
                }
            
            return columns
            
        except Exception as e:
            logger.error(f"Failed to extract columns for table {table_name}: {e}")
            return {}
    
    def extract_constraints(self, database_name: str, table_name: str) -> Dict[str, Any]:
        """Extract constraint information for a table"""
        try:
            cursor = self.conn.cursor()
            
            constraints = {
                'primary_key': [],
                'foreign_keys': [],
                'unique_constraints': [],
                'check_constraints': []
            }
            
            # Get primary key
            cursor.execute(f"""
                SELECT COLUMNNAME
                FROM DBC.INDICESV 
                WHERE DATABASENAME = '{database_name}'
                AND TABLENAME = '{table_name}'
                AND INDEXTYPE = 'K'
                ORDER BY COLUMNNAME
            """)
            
            for row in cursor.fetchall():
                constraints['primary_key'].append(row[0])
            
            # Get foreign keys
            cursor.execute(f"""
                SELECT 
                    COLUMNNAME,
                    REFERENCEDDATABASENAME,
                    REFERENCEDTABLENAME,
                    REFERENCEDCOLUMNNAME,
                    CONSTRAINTNAME
                FROM DBC.FOREIGNKEYSV 
                WHERE DATABASENAME = '{database_name}'
                AND TABLENAME = '{table_name}'
                ORDER BY COLUMNNAME
            """)
            
            for row in cursor.fetchall():
                constraints['foreign_keys'].append({
                    'column': row[0],
                    'referenced_database': row[1],
                    'referenced_table': row[2],
                    'referenced_column': row[3],
                    'constraint_name': row[4]
                })
            
            # Get unique constraints
            cursor.execute(f"""
                SELECT COLUMNNAME
                FROM DBC.INDICESV 
                WHERE DATABASENAME = '{database_name}'
                AND TABLENAME = '{table_name}'
                AND INDEXTYPE = 'U'
                ORDER BY COLUMNNAME
            """)
            
            for row in cursor.fetchall():
                constraints['unique_constraints'].append(row[0])
            
            return constraints
            
        except Exception as e:
            logger.error(f"Failed to extract constraints for table {table_name}: {e}")
            return {}
    
    def extract_indexes(self, database_name: str, table_name: str) -> Dict[str, Any]:
        """Extract index information for a table"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute(f"""
                SELECT 
                    INDEXNAME,
                    INDEXTYPE,
                    COLUMNNAME,
                    UNIQUEFLAG
                FROM DBC.INDICESV 
                WHERE DATABASENAME = '{database_name}'
                AND TABLENAME = '{table_name}'
                ORDER BY INDEXNAME, COLUMNNAME
            """)
            
            indexes = {}
            for row in cursor.fetchall():
                index_name = row[0]
                if index_name not in indexes:
                    indexes[index_name] = {
                        'name': index_name,
                        'type': row[1],
                        'columns': [],
                        'unique': row[3] == 'Y'
                    }
                indexes[index_name]['columns'].append(row[2])
            
            return indexes
            
        except Exception as e:
            logger.error(f"Failed to extract indexes for table {table_name}: {e}")
            return {}
    
    def get_table_statistics(self, database_name: str, table_name: str) -> Dict[str, Any]:
        """Get table statistics (row count, size)"""
        try:
            cursor = self.conn.cursor()
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {database_name}.{table_name}")
            row_count = cursor.fetchone()[0]
            
            # Get table size (approximate)
            cursor.execute(f"""
                SELECT 
                    SUM(CURRENTPERM) as size_bytes
                FROM DBC.TABLESIZE 
                WHERE DATABASENAME = '{database_name}'
                AND TABLENAME = '{table_name}'
            """)
            
            size_result = cursor.fetchone()
            size_bytes = size_result[0] if size_result[0] else 0
            size_mb = size_bytes / (1024 * 1024)
            
            return {
                'row_count': row_count,
                'size_bytes': size_bytes,
                'size_mb': round(size_mb, 2)
            }
            
        except Exception as e:
            logger.error(f"Failed to get statistics for table {table_name}: {e}")
            return {
                'row_count': 0,
                'size_bytes': 0,
                'size_mb': 0
            }
    
    def identify_timestamp_columns(self, columns: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Identify timestamp columns for CDC"""
        timestamp_columns = []
        
        for col_name, col_info in columns.items():
            col_type = col_info['type'].upper()
            col_name_upper = col_name.upper()
            
            # Check for timestamp types
            if col_type in ['TIMESTAMP', 'TIMESTAMP WITH TIME ZONE']:
                timestamp_columns.append(col_name)
            
            # Check for common timestamp column names
            if any(pattern in col_name_upper for pattern in [
                'LAST_UPDATE', 'UPDATED_AT', 'MODIFIED_AT', 'CHANGED_AT',
                'LAST_MODIFIED', 'UPDATE_TIME', 'MODIFY_TIME'
            ]):
                timestamp_columns.append(col_name)
        
        if timestamp_columns:
            return True, timestamp_columns[0]  # Return first timestamp column
        else:
            return False, None
    
    def extract_table_dependencies(self, database_name: str) -> Dict[str, List[str]]:
        """Extract table dependencies"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute(f"""
                SELECT 
                    TABLENAME,
                    REFERENCEDTABLENAME
                FROM DBC.FOREIGNKEYSV 
                WHERE DATABASENAME = '{database_name}'
                ORDER BY TABLENAME
            """)
            
            dependencies = {}
            for row in cursor.fetchall():
                table_name = row[0]
                referenced_table = row[1]
                
                if table_name not in dependencies:
                    dependencies[table_name] = []
                dependencies[table_name].append(referenced_table)
            
            return dependencies
            
        except Exception as e:
            logger.error(f"Failed to extract dependencies: {e}")
            return {}
    
    def discover_schema(self, database_name: str) -> Dict[str, Any]:
        """Main method to discover complete schema"""
        try:
            logger.info(f"Starting schema discovery for database: {database_name}")
            
            # Extract database info
            db_info = self.extract_database_info(database_name)
            logger.info(f"Database info: {db_info}")
            
            # Extract tables
            tables = self.extract_tables(database_name)
            
            # Extract detailed information for each table
            for table_name in tables:
                logger.info(f"Processing table: {table_name}")
                
                # Extract columns
                columns = self.extract_columns(database_name, table_name)
                tables[table_name]['columns'] = columns
                
                # Extract constraints
                constraints = self.extract_constraints(database_name, table_name)
                tables[table_name]['constraints'] = constraints
                
                # Extract indexes
                indexes = self.extract_indexes(database_name, table_name)
                tables[table_name]['indexes'] = indexes
                
                # Get table statistics
                stats = self.get_table_statistics(database_name, table_name)
                tables[table_name]['row_count'] = stats['row_count']
                tables[table_name]['size_mb'] = stats['size_mb']
                
                # Identify timestamp columns
                has_timestamp, timestamp_column = self.identify_timestamp_columns(columns)
                tables[table_name]['has_timestamp'] = has_timestamp
                tables[table_name]['timestamp_column'] = timestamp_column
                
                logger.info(f"Completed table: {table_name} ({stats['row_count']} rows, {stats['size_mb']} MB)")
            
            # Extract dependencies
            dependencies = self.extract_table_dependencies(database_name)
            
            # Update schema inventory
            self.schema_inventory['tables'] = tables
            self.schema_inventory['dependencies'] = dependencies
            
            logger.info(f"Schema discovery completed. Found {len(tables)} tables")
            return self.schema_inventory
            
        except Exception as e:
            logger.error(f"Schema discovery failed: {e}")
            raise
    
    def save_schema_inventory(self, output_file: str):
        """Save schema inventory to JSON file"""
        try:
            with open(output_file, 'w') as f:
                json.dump(self.schema_inventory, f, indent=2, default=str)
            logger.info(f"Schema inventory saved to: {output_file}")
        except Exception as e:
            logger.error(f"Failed to save schema inventory: {e}")
            raise


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Teradata Schema Discovery')
    parser.add_argument('--database', required=True, help='Database name to discover')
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
    
    # Initialize schema discovery
    schema_discovery = SchemaDiscovery(conn_params)
    
    try:
        # Connect to Teradata
        if not schema_discovery.connect():
            sys.exit(1)
        
        # Discover schema
        schema_inventory = schema_discovery.discover_schema(args.database)
        
        # Save results
        schema_discovery.save_schema_inventory(args.output)
        
        logger.info("Schema discovery completed successfully")
        
    except Exception as e:
        logger.error(f"Schema discovery failed: {e}")
        sys.exit(1)
    
    finally:
        schema_discovery.disconnect()


if __name__ == '__main__':
    main()
