# Schema Migration Strategy: Teradata to Snowflake

This document outlines the comprehensive schema migration approach for the Hybrid migration strategy.

---

## 1. Schema Discovery and Inventory

### 1.1 Automated Schema Extraction

**Script:** `scripts/schema/schema_discovery.py`

```python
import teradatasql
import json
from datetime import datetime

class SchemaDiscovery:
    def __init__(self, conn_params):
        self.conn = teradatasql.connect(**conn_params)
    
    def extract_table_metadata(self, database):
        """Extract complete table metadata from Teradata"""
        query = f"""
        SELECT 
            DatabaseName,
            TableName,
            ColumnName,
            ColumnType,
            ColumnLength,
            DecimalTotalDigits,
            DecimalFractionalDigits,
            Nullable,
            DefaultValue,
            CommentString,
            ColumnId
        FROM dbc.ColumnsV 
        WHERE DatabaseName = '{database}'
        ORDER BY TableName, ColumnId
        """
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        
        tables = {}
        for row in cursor.fetchall():
            table_name = row[1]
            if table_name not in tables:
                tables[table_name] = {
                    'database': row[0],
                    'table': table_name,
                    'columns': [],
                    'metadata': {}
                }
            
            tables[table_name]['columns'].append({
                'name': row[2],
                'type': row[3],
                'length': row[4],
                'precision': row[5],
                'scale': row[6],
                'nullable': row[7] == 'Y',
                'default': row[8],
                'comment': row[9],
                'position': row[10]
            })
        
        return tables
    
    def extract_constraints(self, database):
        """Extract primary keys, foreign keys, and constraints"""
        # Primary Keys
        pk_query = f"""
        SELECT DatabaseName, TableName, ColumnName, ConstraintName
        FROM dbc.IndicesV 
        WHERE DatabaseName = '{database}' AND IndexType = 'K'
        """
        
        # Foreign Keys
        fk_query = f"""
        SELECT 
            DatabaseName, 
            TableName, 
            ColumnName,
            ReferencedDatabaseName,
            ReferencedTableName,
            ReferencedColumnName,
            ConstraintName
        FROM dbc.ForeignKeysV 
        WHERE DatabaseName = '{database}'
        """
        
        # Execute and return structured data
        pass
    
    def extract_indexes(self, database):
        """Extract index information for clustering key recommendations"""
        query = f"""
        SELECT 
            DatabaseName,
            TableName,
            IndexName,
            IndexType,
            ColumnName,
            UniqueFlag
        FROM dbc.IndicesV 
        WHERE DatabaseName = '{database}'
        """
        pass
```

### 1.2 Schema Documentation

**Output:** `manifests/schema_inventory.json`

```json
{
  "extraction_date": "2024-01-15T10:00:00Z",
  "database": "TD_TO_SNF_MIG",
  "tables": {
    "CUSTOMER": {
      "database": "TD_TO_SNF_MIG",
      "table": "CUSTOMER",
      "row_count": 1000000,
      "size_mb": 250,
      "columns": [
        {
          "name": "CUSTOMER_ID",
          "type": "DECIMAL",
          "precision": 18,
          "scale": 0,
          "nullable": false,
          "primary_key": true,
          "comment": "Unique customer identifier"
        }
      ],
      "constraints": {
        "primary_key": ["CUSTOMER_ID"],
        "foreign_keys": [],
        "indexes": ["PK_CUSTOMER"]
      },
      "has_timestamp": true,
      "timestamp_column": "LAST_UPDATE_TS"
    }
  },
  "dependencies": {
    "CUSTOMER": [],
    "ORDERS": ["CUSTOMER"],
    "ORDER_ITEMS": ["ORDERS", "PRODUCTS"]
  }
}
```

---

## 2. Data Type Mapping

### 2.1 Teradata to Snowflake Type Mapping

| Teradata Type | Snowflake Type | Notes | Risk Level |
|---------------|----------------|-------|------------|
| **Numeric Types** |
| DECIMAL(p,s) | NUMBER(p,s) | Direct mapping | Low |
| INTEGER | NUMBER(10,0) | Direct mapping | Low |
| SMALLINT | NUMBER(5,0) | Direct mapping | Low |
| BIGINT | NUMBER(19,0) | Direct mapping | Low |
| FLOAT | FLOAT | Direct mapping | Low |
| **Character Types** |
| CHAR(n) | CHAR(n) | Direct mapping | Low |
| VARCHAR(n) | VARCHAR(n) | Direct mapping | Low |
| CLOB | STRING | Size increase | Low |
| **Date/Time Types** |
| DATE | DATE | Direct mapping | Low |
| TIME | TIME | Direct mapping | Low |
| TIMESTAMP | TIMESTAMP_NTZ | Direct mapping | Low |
| TIMESTAMP WITH TIME ZONE | TIMESTAMP_TZ | Direct mapping | Low |
| **Special Types** |
| PERIOD | VARCHAR(50) | Convert to string | Medium |
| JSON | VARIANT | Native support | Low |
| XML | VARIANT | Convert to JSON | Medium |
| BYTE | BINARY | Direct mapping | Low |
| VARBYTE | BINARY | Direct mapping | Low |

### 2.2 Conversion Rules and Risks

**High Risk Conversions:**
- PERIOD → VARCHAR (lose period semantics)
- XML → VARIANT (may need custom parsing)
- Large DECIMAL → NUMBER (precision limits)

**Medium Risk Conversions:**
- CHAR with trailing spaces → VARCHAR (behavior change)
- TIMESTAMP precision differences

**Low Risk Conversions:**
- Standard numeric and character types
- DATE/TIME types
- JSON to VARIANT

### 2.3 Data Loss Prevention

```python
def validate_data_types(source_schema, target_schema):
    """Validate no data loss in type conversions"""
    risks = []
    
    for table in source_schema:
        for column in table['columns']:
            td_type = column['type']
            sf_type = map_teradata_to_snowflake(td_type)
            
            # Check for precision loss
            if td_type.startswith('DECIMAL'):
                td_precision = column['precision']
                sf_precision = get_snowflake_precision(sf_type)
                if td_precision > sf_precision:
                    risks.append({
                        'table': table['name'],
                        'column': column['name'],
                        'risk': 'precision_loss',
                        'td_precision': td_precision,
                        'sf_precision': sf_precision
                    })
    
    return risks
```

---

## 3. DDL Generation

### 3.1 Automated DDL Generation

**Script:** `scripts/schema/ddl_generator.py`

```python
class SnowflakeDDLGenerator:
    def __init__(self, schema_inventory):
        self.schema = schema_inventory
    
    def generate_table_ddl(self, table_name):
        """Generate CREATE TABLE DDL for Snowflake"""
        table = self.schema['tables'][table_name]
        
        ddl = f"CREATE TABLE {table['database']}.{table['table']} (\n"
        
        columns = []
        for col in table['columns']:
            sf_type = self.map_teradata_type(col)
            nullable = "" if col['nullable'] else " NOT NULL"
            default = f" DEFAULT {col['default']}" if col['default'] else ""
            comment = f" COMMENT '{col['comment']}'" if col['comment'] else ""
            
            columns.append(f"  {col['name']} {sf_type}{nullable}{default}{comment}")
        
        ddl += ",\n".join(columns)
        ddl += "\n);"
        
        return ddl
    
    def generate_clustering_keys(self, table_name):
        """Generate clustering key recommendations"""
        table = self.schema['tables'][table_name]
        
        # Use primary key as clustering key
        if table['constraints']['primary_key']:
            pk_columns = ", ".join(table['constraints']['primary_key'])
            return f"ALTER TABLE {table['database']}.{table['table']} CLUSTER BY ({pk_columns});"
        
        # Use timestamp column if available
        if table.get('has_timestamp'):
            return f"ALTER TABLE {table['database']}.{table['table']} CLUSTER BY ({table['timestamp_column']});"
        
        return None
```

### 3.2 Generated DDL Example

```sql
-- Generated DDL for CUSTOMER table
CREATE TABLE TD_TO_SNF.CUSTOMER (
  CUSTOMER_ID NUMBER(18,0) NOT NULL COMMENT 'Unique customer identifier',
  CUSTOMER_NAME VARCHAR(100) NOT NULL COMMENT 'Customer full name',
  EMAIL VARCHAR(255) COMMENT 'Customer email address',
  PHONE VARCHAR(20) COMMENT 'Customer phone number',
  ADDRESS VARCHAR(500) COMMENT 'Customer address',
  CREATED_DATE DATE NOT NULL COMMENT 'Customer creation date',
  LAST_UPDATE_TS TIMESTAMP_NTZ COMMENT 'Last update timestamp',
  STATUS VARCHAR(20) DEFAULT 'ACTIVE' COMMENT 'Customer status'
);

-- Clustering key
ALTER TABLE TD_TO_SNF.CUSTOMER CLUSTER BY (CUSTOMER_ID);

-- Comments
COMMENT ON TABLE TD_TO_SNF.CUSTOMER IS 'Customer master data table';
```

---

## 4. Data Quality Assessment

### 4.1 Data Profiling

**Script:** `scripts/schema/data_profiler.py`

```python
class DataProfiler:
    def __init__(self, conn_params):
        self.conn = teradatasql.connect(**conn_params)
    
    def profile_table(self, database, table):
        """Profile data quality for a table"""
        profile = {
            'table': f"{database}.{table}",
            'row_count': self.get_row_count(database, table),
            'columns': {}
        }
        
        # Get column information
        columns = self.get_columns(database, table)
        
        for col in columns:
            col_name = col['name']
            col_type = col['type']
            
            profile['columns'][col_name] = {
                'type': col_type,
                'null_count': self.get_null_count(database, table, col_name),
                'distinct_count': self.get_distinct_count(database, table, col_name),
                'min_value': self.get_min_value(database, table, col_name),
                'max_value': self.get_max_value(database, table, col_name),
                'sample_values': self.get_sample_values(database, table, col_name)
            }
        
        return profile
    
    def identify_quality_issues(self, profile):
        """Identify potential data quality issues"""
        issues = []
        
        for col_name, col_data in profile['columns'].items():
            # Check for high null percentage
            null_pct = col_data['null_count'] / profile['row_count']
            if null_pct > 0.5:
                issues.append({
                    'type': 'high_nulls',
                    'column': col_name,
                    'percentage': null_pct,
                    'severity': 'high' if null_pct > 0.8 else 'medium'
                })
            
            # Check for potential duplicates
            if col_data['distinct_count'] < profile['row_count'] * 0.1:
                issues.append({
                    'type': 'low_cardinality',
                    'column': col_name,
                    'distinct_count': col_data['distinct_count'],
                    'severity': 'low'
                })
        
        return issues
```

### 4.2 Data Quality Rules

**Common Quality Issues and Remediation:**

1. **High Null Percentages**
   - **Issue:** >50% nulls in non-nullable columns
   - **Remediation:** Update nulls to default values or mark as nullable

2. **Invalid Date Formats**
   - **Issue:** Invalid dates in DATE columns
   - **Remediation:** Clean invalid dates or convert to NULL

3. **String Length Violations**
   - **Issue:** Data longer than column definition
   - **Remediation:** Truncate or expand column size

4. **Duplicate Records**
   - **Issue:** Duplicate primary keys
   - **Remediation:** Deduplicate using business rules

### 4.3 Quality Validation Script

```python
def validate_data_quality(source_data, target_data):
    """Validate data quality after migration"""
    issues = []
    
    # Row count validation
    if source_data['row_count'] != target_data['row_count']:
        issues.append({
            'type': 'row_count_mismatch',
            'source_count': source_data['row_count'],
            'target_count': target_data['row_count']
        })
    
    # Column-level validation
    for col_name in source_data['columns']:
        source_col = source_data['columns'][col_name]
        target_col = target_data['columns'][col_name]
        
        # Null count validation
        if source_col['null_count'] != target_col['null_count']:
            issues.append({
                'type': 'null_count_mismatch',
                'column': col_name,
                'source_nulls': source_col['null_count'],
                'target_nulls': target_col['null_count']
            })
    
    return issues
```

---

## 5. Schema Validation and Testing

### 5.1 Pre-Migration Validation

```sql
-- Validate DDL syntax in Snowflake
CREATE TABLE TD_TO_SNF_TEST.CUSTOMER (
  -- Generated DDL here
);

-- Test data insertion
INSERT INTO TD_TO_SNF_TEST.CUSTOMER 
SELECT * FROM TD_TO_SNF.CUSTOMER LIMIT 1000;

-- Validate constraints
SELECT COUNT(*) FROM TD_TO_SNF_TEST.CUSTOMER WHERE CUSTOMER_ID IS NULL;
```

### 5.2 Post-Migration Validation

```python
def validate_schema_migration(source_schema, target_schema):
    """Comprehensive schema validation"""
    validation_results = {
        'passed': True,
        'issues': []
    }
    
    # Table count validation
    if len(source_schema['tables']) != len(target_schema['tables']):
        validation_results['passed'] = False
        validation_results['issues'].append('Table count mismatch')
    
    # Column validation for each table
    for table_name in source_schema['tables']:
        source_table = source_schema['tables'][table_name]
        target_table = target_schema['tables'][table_name]
        
        # Column count validation
        if len(source_table['columns']) != len(target_table['columns']):
            validation_results['passed'] = False
            validation_results['issues'].append(f'Column count mismatch in {table_name}')
        
        # Data type validation
        for col in source_table['columns']:
            source_type = col['type']
            target_type = map_teradata_to_snowflake(source_type)
            
            if not validate_type_compatibility(source_type, target_type):
                validation_results['passed'] = False
                validation_results['issues'].append(f'Type incompatibility in {table_name}.{col["name"]}')
    
    return validation_results
```

---

## 6. Implementation Checklist

### Phase 1: Schema Discovery
- [ ] Extract complete schema metadata from Teradata
- [ ] Document table dependencies and relationships
- [ ] Identify timestamp columns for CDC
- [ ] Generate schema inventory JSON

### Phase 2: Type Mapping
- [ ] Map all Teradata types to Snowflake equivalents
- [ ] Identify high-risk conversions
- [ ] Document data loss risks
- [ ] Create conversion validation rules

### Phase 3: DDL Generation
- [ ] Generate Snowflake DDL for all tables
- [ ] Add clustering key recommendations
- [ ] Include comments and documentation
- [ ] Validate DDL syntax in Snowflake

### Phase 4: Data Quality
- [ ] Profile data quality for all tables
- [ ] Identify quality issues and remediation
- [ ] Create data cleansing rules
- [ ] Plan quality validation during migration

### Phase 5: Testing
- [ ] Test DDL execution in dev environment
- [ ] Validate data type conversions
- [ ] Test data quality rules
- [ ] Document any manual adjustments needed

---

## 7. Risk Mitigation

### High-Risk Areas
1. **Complex data types** (PERIOD, XML) → Test conversion thoroughly
2. **Large precision numbers** → Validate no truncation
3. **Custom business rules** → Document and validate manually
4. **Performance impact** → Test with production-like data volumes

### Contingency Plans
1. **Schema issues** → Rollback to Teradata, fix DDL, retry
2. **Data quality issues** → Pause migration, cleanse data, resume
3. **Performance issues** → Adjust clustering keys, optimize queries
4. **Type conversion failures** → Manual data type adjustments

---

This schema migration strategy ensures a bulletproof foundation for the data migration, addressing all potential schema-related risks and providing clear validation checkpoints.
