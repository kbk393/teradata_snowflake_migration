#!/usr/bin/env python3
"""
DDL Generator Script for Teradata to Snowflake Migration

This script generates Snowflake DDL statements from Teradata schema inventory including:
- CREATE TABLE statements
- Clustering key recommendations
- Comment and documentation
- Data type mappings

Usage:
    python ddl_generator.py --input schema_inventory.json --output ddl_scripts.sql
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ddl_generator.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class SnowflakeDDLGenerator:
    """Generate Snowflake DDL from Teradata schema inventory"""
    
    def __init__(self):
        """Initialize DDL generator"""
        self.type_mapping = {
            # Numeric types
            'DECIMAL': 'NUMBER',
            'NUMERIC': 'NUMBER',
            'INTEGER': 'NUMBER(10,0)',
            'INT': 'NUMBER(10,0)',
            'SMALLINT': 'NUMBER(5,0)',
            'BIGINT': 'NUMBER(19,0)',
            'FLOAT': 'FLOAT',
            'REAL': 'FLOAT',
            'DOUBLE': 'FLOAT',
            
            # Character types
            'CHAR': 'CHAR',
            'VARCHAR': 'VARCHAR',
            'CHARACTER': 'CHAR',
            'CHARACTER VARYING': 'VARCHAR',
            'CLOB': 'STRING',
            'TEXT': 'STRING',
            
            # Date/Time types
            'DATE': 'DATE',
            'TIME': 'TIME',
            'TIMESTAMP': 'TIMESTAMP_NTZ',
            'TIMESTAMP WITH TIME ZONE': 'TIMESTAMP_TZ',
            'TIMESTAMP WITHOUT TIME ZONE': 'TIMESTAMP_NTZ',
            
            # Binary types
            'BYTE': 'BINARY',
            'VARBYTE': 'BINARY',
            'BLOB': 'BINARY',
            
            # Special types
            'PERIOD': 'VARCHAR(50)',
            'JSON': 'VARIANT',
            'XML': 'VARIANT',
            'BOOLEAN': 'BOOLEAN',
            'BIT': 'BOOLEAN'
        }
        
        self.ddl_scripts = []
        self.clustering_recommendations = []
        self.conversion_issues = []
    
    def map_teradata_type(self, td_type: str, length: Optional[int] = None, 
                         precision: Optional[int] = None, scale: Optional[int] = None) -> str:
        """Map Teradata data type to Snowflake data type"""
        td_type_upper = td_type.upper()
        
        # Handle special cases
        if td_type_upper == 'DECIMAL' and precision and scale:
            return f'NUMBER({precision},{scale})'
        elif td_type_upper == 'DECIMAL' and precision:
            return f'NUMBER({precision},0)'
        elif td_type_upper == 'DECIMAL':
            return 'NUMBER(38,0)'
        elif td_type_upper == 'CHAR' and length:
            return f'CHAR({length})'
        elif td_type_upper == 'VARCHAR' and length:
            return f'VARCHAR({length})'
        elif td_type_upper in ['PERIOD', 'JSON', 'XML']:
            return self.type_mapping.get(td_type_upper, 'VARCHAR(255)')
        else:
            return self.type_mapping.get(td_type_upper, 'VARCHAR(255)')
    
    def generate_column_ddl(self, column: Dict[str, Any]) -> str:
        """Generate DDL for a single column"""
        col_name = column['name']
        col_type = column['type']
        col_length = column.get('length')
        col_precision = column.get('precision')
        col_scale = column.get('scale')
        col_nullable = column.get('nullable', True)
        col_default = column.get('default')
        col_comment = column.get('comment')
        
        # Map Teradata type to Snowflake type
        sf_type = self.map_teradata_type(col_type, col_length, col_precision, col_scale)
        
        # Build column definition
        column_ddl = f"  {col_name} {sf_type}"
        
        # Add nullability
        if not col_nullable:
            column_ddl += " NOT NULL"
        
        # Add default value
        if col_default:
            column_ddl += f" DEFAULT {col_default}"
        
        # Add comment
        if col_comment:
            column_ddl += f" COMMENT '{col_comment}'"
        
        return column_ddl
    
    def generate_table_ddl(self, table_name: str, table_info: Dict[str, Any]) -> str:
        """Generate DDL for a table"""
        try:
            database = table_info.get('database', 'PROD')
            columns = table_info.get('columns', {})
            comment = table_info.get('comment', '')
            
            # Start CREATE TABLE statement
            ddl = f"-- Table: {table_name}\n"
            ddl += f"-- Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            ddl += f"CREATE TABLE {database}.{table_name} (\n"
            
            # Add columns
            column_ddls = []
            for col_name, col_info in columns.items():
                column_ddl = self.generate_column_ddl(col_info)
                column_ddls.append(column_ddl)
            
            ddl += ",\n".join(column_ddls)
            ddl += "\n);\n"
            
            # Add table comment
            if comment:
                ddl += f"COMMENT ON TABLE {database}.{table_name} IS '{comment}';\n"
            
            ddl += "\n"
            
            return ddl
            
        except Exception as e:
            logger.error(f"Failed to generate DDL for table {table_name}: {e}")
            return f"-- Error generating DDL for table {table_name}: {e}\n\n"
    
    def generate_clustering_key(self, table_name: str, table_info: Dict[str, Any]) -> str:
        """Generate clustering key recommendation"""
        try:
            database = table_info.get('database', 'PROD')
            constraints = table_info.get('constraints', {})
            indexes = table_info.get('indexes', {})
            has_timestamp = table_info.get('has_timestamp', False)
            timestamp_column = table_info.get('timestamp_column')
            
            clustering_ddl = ""
            
            # Use primary key as clustering key if available
            primary_key = constraints.get('primary_key', [])
            if primary_key:
                pk_columns = ", ".join(primary_key)
                clustering_ddl += f"-- Clustering key based on primary key\n"
                clustering_ddl += f"ALTER TABLE {database}.{table_name} CLUSTER BY ({pk_columns});\n"
                return clustering_ddl
            
            # Use timestamp column if available
            if has_timestamp and timestamp_column:
                clustering_ddl += f"-- Clustering key based on timestamp column\n"
                clustering_ddl += f"ALTER TABLE {database}.{table_name} CLUSTER BY ({timestamp_column});\n"
                return clustering_ddl
            
            # Use first unique index if available
            unique_constraints = constraints.get('unique_constraints', [])
            if unique_constraints:
                clustering_ddl += f"-- Clustering key based on unique constraint\n"
                clustering_ddl += f"ALTER TABLE {database}.{table_name} CLUSTER BY ({unique_constraints[0]});\n"
                return clustering_ddl
            
            # No clustering key recommendation
            clustering_ddl += f"-- No clustering key recommendation for {table_name}\n"
            clustering_ddl += f"-- Consider clustering on frequently queried columns\n"
            
            return clustering_ddl
            
        except Exception as e:
            logger.error(f"Failed to generate clustering key for table {table_name}: {e}")
            return f"-- Error generating clustering key for table {table_name}: {e}\n"
    
    def generate_foreign_key_constraints(self, table_name: str, table_info: Dict[str, Any]) -> str:
        """Generate foreign key constraints (if supported)"""
        try:
            database = table_info.get('database', 'PROD')
            constraints = table_info.get('constraints', {})
            foreign_keys = constraints.get('foreign_keys', [])
            
            if not foreign_keys:
                return ""
            
            fk_ddl = f"-- Foreign key constraints for {table_name}\n"
            fk_ddl += f"-- Note: Snowflake does not support foreign key constraints\n"
            fk_ddl += f"-- These are documented for reference only\n"
            
            for fk in foreign_keys:
                fk_ddl += f"-- FK: {fk['column']} -> {fk['referenced_database']}.{fk['referenced_table']}.{fk['referenced_column']}\n"
            
            fk_ddl += "\n"
            return fk_ddl
            
        except Exception as e:
            logger.error(f"Failed to generate foreign key constraints for table {table_name}: {e}")
            return ""
    
    def validate_ddl(self, ddl: str) -> List[str]:
        """Validate DDL syntax (basic validation)"""
        issues = []
        
        # Check for basic syntax issues
        if not ddl.strip():
            issues.append("Empty DDL")
        
        if 'CREATE TABLE' not in ddl:
            issues.append("Missing CREATE TABLE statement")
        
        if ');' not in ddl:
            issues.append("Missing closing parenthesis")
        
        # Check for reserved words
        reserved_words = ['ORDER', 'GROUP', 'SELECT', 'FROM', 'WHERE', 'HAVING']
        for word in reserved_words:
            if f' {word} ' in ddl.upper():
                issues.append(f"Potential reserved word usage: {word}")
        
        return issues
    
    def generate_all_ddl(self, schema_inventory: Dict[str, Any]) -> str:
        """Generate DDL for all tables in schema inventory"""
        try:
            logger.info("Starting DDL generation")
            
            # Header
            ddl_content = f"""-- Snowflake DDL Generated from Teradata Schema
-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
-- Database: {schema_inventory.get('database', 'UNKNOWN')}
-- Total Tables: {len(schema_inventory.get('tables', {}))}

"""
            
            # Generate DDL for each table
            tables = schema_inventory.get('tables', {})
            for table_name, table_info in tables.items():
                logger.info(f"Generating DDL for table: {table_name}")
                
                # Generate table DDL
                table_ddl = self.generate_table_ddl(table_name, table_info)
                ddl_content += table_ddl
                
                # Generate clustering key
                clustering_ddl = self.generate_clustering_key(table_name, table_info)
                ddl_content += clustering_ddl
                
                # Generate foreign key constraints (documentation only)
                fk_ddl = self.generate_foreign_key_constraints(table_name, table_info)
                ddl_content += fk_ddl
                
                # Validate DDL
                issues = self.validate_ddl(table_ddl)
                if issues:
                    self.conversion_issues.append({
                        'table': table_name,
                        'issues': issues
                    })
                    logger.warning(f"DDL validation issues for table {table_name}: {issues}")
            
            # Add summary
            ddl_content += f"""
-- DDL Generation Summary
-- Total Tables: {len(tables)}
-- Tables with Clustering Keys: {len([t for t in tables.values() if t.get('constraints', {}).get('primary_key') or t.get('has_timestamp')])}
-- Conversion Issues: {len(self.conversion_issues)}

"""
            
            # Add conversion issues if any
            if self.conversion_issues:
                ddl_content += "-- Conversion Issues:\n"
                for issue in self.conversion_issues:
                    ddl_content += f"-- Table {issue['table']}: {', '.join(issue['issues'])}\n"
                ddl_content += "\n"
            
            logger.info(f"DDL generation completed. Generated DDL for {len(tables)} tables")
            return ddl_content
            
        except Exception as e:
            logger.error(f"DDL generation failed: {e}")
            raise
    
    def save_ddl(self, ddl_content: str, output_file: str):
        """Save DDL to file"""
        try:
            with open(output_file, 'w') as f:
                f.write(ddl_content)
            logger.info(f"DDL saved to: {output_file}")
        except Exception as e:
            logger.error(f"Failed to save DDL: {e}")
            raise
    
    def generate_conversion_report(self, schema_inventory: Dict[str, Any]) -> Dict[str, Any]:
        """Generate conversion report"""
        try:
            tables = schema_inventory.get('tables', {})
            
            report = {
                'generation_date': datetime.now().isoformat(),
                'source_database': schema_inventory.get('database'),
                'total_tables': len(tables),
                'conversion_summary': {
                    'successful_conversions': 0,
                    'tables_with_issues': 0,
                    'total_columns': 0,
                    'total_constraints': 0,
                    'total_indexes': 0
                },
                'type_mapping_summary': {},
                'clustering_recommendations': 0,
                'conversion_issues': self.conversion_issues
            }
            
            # Analyze each table
            for table_name, table_info in tables.items():
                columns = table_info.get('columns', {})
                constraints = table_info.get('constraints', {})
                indexes = table_info.get('indexes', {})
                
                report['conversion_summary']['total_columns'] += len(columns)
                report['conversion_summary']['total_constraints'] += len(constraints.get('primary_key', [])) + len(constraints.get('foreign_keys', []))
                report['conversion_summary']['total_indexes'] += len(indexes)
                
                # Check for clustering recommendations
                if constraints.get('primary_key') or table_info.get('has_timestamp'):
                    report['clustering_recommendations'] += 1
                
                # Count type mappings
                for col_name, col_info in columns.items():
                    td_type = col_info.get('type', '')
                    sf_type = self.map_teradata_type(td_type)
                    
                    if td_type not in report['type_mapping_summary']:
                        report['type_mapping_summary'][td_type] = 0
                    report['type_mapping_summary'][td_type] += 1
            
            # Count successful conversions
            report['conversion_summary']['successful_conversions'] = len(tables) - len(self.conversion_issues)
            report['conversion_summary']['tables_with_issues'] = len(self.conversion_issues)
            
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate conversion report: {e}")
            return {}


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Teradata to Snowflake DDL Generator')
    parser.add_argument('--input', required=True, help='Input schema inventory JSON file')
    parser.add_argument('--output', required=True, help='Output DDL SQL file')
    parser.add_argument('--report', help='Output conversion report JSON file')
    
    args = parser.parse_args()
    
    try:
        # Load schema inventory
        logger.info(f"Loading schema inventory from: {args.input}")
        with open(args.input, 'r') as f:
            schema_inventory = json.load(f)
        
        # Initialize DDL generator
        ddl_generator = SnowflakeDDLGenerator()
        
        # Generate DDL
        ddl_content = ddl_generator.generate_all_ddl(schema_inventory)
        
        # Save DDL
        ddl_generator.save_ddl(ddl_content, args.output)
        
        # Generate and save conversion report if requested
        if args.report:
            conversion_report = ddl_generator.generate_conversion_report(schema_inventory)
            with open(args.report, 'w') as f:
                json.dump(conversion_report, f, indent=2, default=str)
            logger.info(f"Conversion report saved to: {args.report}")
        
        logger.info("DDL generation completed successfully")
        
    except Exception as e:
        logger.error(f"DDL generation failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
