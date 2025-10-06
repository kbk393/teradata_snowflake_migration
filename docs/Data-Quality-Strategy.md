# Data Quality Strategy: Teradata to Snowflake Migration

This document outlines the comprehensive data quality assessment, cleansing, and validation approach for the Hybrid migration strategy.

---

## 1. Data Quality Assessment Framework

### 1.1 Quality Dimensions

**Completeness:** Percentage of non-null values
**Accuracy:** Data correctness and validity
**Consistency:** Uniformity across systems
**Timeliness:** Data freshness and currency
**Validity:** Conformance to business rules
**Uniqueness:** Absence of duplicates
**Integrity:** Referential integrity and constraints

### 1.2 Quality Metrics

| Dimension | Metric | Threshold | Action |
|-----------|--------|-----------|---------|
| **Completeness** | Null percentage | <20% | Accept |
| | | 20-50% | Review |
| | | >50% | Cleanse |
| **Accuracy** | Invalid format % | <5% | Accept |
| | | 5-15% | Review |
| | | >15% | Cleanse |
| **Consistency** | Cross-table mismatch % | <1% | Accept |
| | | 1-5% | Review |
| | | >5% | Cleanse |
| **Uniqueness** | Duplicate % | <1% | Accept |
| | | 1-5% | Review |
| | | >5% | Cleanse |

---

## 2. Data Profiling and Discovery

### 2.1 Automated Data Profiling

**Script:** `scripts/validation/data_profiler.py`

```python
import teradatasql
import pandas as pd
import json
from datetime import datetime

class DataQualityProfiler:
    def __init__(self, conn_params):
        self.conn = teradatasql.connect(**conn_params)
    
    def profile_table(self, database, table):
        """Comprehensive data profiling for a table"""
        profile = {
            'table': f"{database}.{table}",
            'profile_date': datetime.now().isoformat(),
            'row_count': self.get_row_count(database, table),
            'columns': {}
        }
        
        columns = self.get_columns(database, table)
        
        for col in columns:
            col_name = col['name']
            col_type = col['type']
            
            profile['columns'][col_name] = {
                'type': col_type,
                'null_count': self.get_null_count(database, table, col_name),
                'null_percentage': 0,  # Calculated below
                'distinct_count': self.get_distinct_count(database, table, col_name),
                'duplicate_count': 0,  # Calculated below
                'min_value': self.get_min_value(database, table, col_name),
                'max_value': self.get_max_value(database, table, col_name),
                'avg_length': self.get_avg_length(database, table, col_name),
                'sample_values': self.get_sample_values(database, table, col_name, 10),
                'quality_issues': []
            }
            
            # Calculate percentages
            row_count = profile['row_count']
            null_count = profile['columns'][col_name]['null_count']
            distinct_count = profile['columns'][col_name]['distinct_count']
            
            profile['columns'][col_name]['null_percentage'] = (null_count / row_count) * 100
            profile['columns'][col_name]['duplicate_count'] = row_count - distinct_count
            
            # Identify quality issues
            profile['columns'][col_name]['quality_issues'] = self.identify_column_issues(
                profile['columns'][col_name], row_count
            )
        
        return profile
    
    def get_row_count(self, database, table):
        """Get total row count"""
        query = f"SELECT COUNT(*) FROM {database}.{table}"
        cursor = self.conn.cursor()
        cursor.execute(query)
        return cursor.fetchone()[0]
    
    def get_null_count(self, database, table, column):
        """Get null count for a column"""
        query = f"SELECT COUNT(*) FROM {database}.{table} WHERE {column} IS NULL"
        cursor = self.conn.cursor()
        cursor.execute(query)
        return cursor.fetchone()[0]
    
    def get_distinct_count(self, database, table, column):
        """Get distinct count for a column"""
        query = f"SELECT COUNT(DISTINCT {column}) FROM {database}.{table}"
        cursor = self.conn.cursor()
        cursor.execute(query)
        return cursor.fetchone()[0]
    
    def get_min_value(self, database, table, column):
        """Get minimum value for a column"""
        try:
            query = f"SELECT MIN({column}) FROM {database}.{table}"
            cursor = self.conn.cursor()
            cursor.execute(query)
            return cursor.fetchone()[0]
        except:
            return None
    
    def get_max_value(self, database, table, column):
        """Get maximum value for a column"""
        try:
            query = f"SELECT MAX({column}) FROM {database}.{table}"
            cursor = self.conn.cursor()
            cursor.execute(query)
            return cursor.fetchone()[0]
        except:
            return None
    
    def get_avg_length(self, database, table, column):
        """Get average length for string columns"""
        try:
            query = f"SELECT AVG(LENGTH({column})) FROM {database}.{table}"
            cursor = self.conn.cursor()
            cursor.execute(query)
            return cursor.fetchone()[0]
        except:
            return None
    
    def get_sample_values(self, database, table, column, limit=10):
        """Get sample values for a column"""
        query = f"SELECT DISTINCT {column} FROM {database}.{table} WHERE {column} IS NOT NULL LIMIT {limit}"
        cursor = self.conn.cursor()
        cursor.execute(query)
        return [row[0] for row in cursor.fetchall()]
    
    def identify_column_issues(self, col_data, row_count):
        """Identify data quality issues for a column"""
        issues = []
        
        # High null percentage
        if col_data['null_percentage'] > 50:
            issues.append({
                'type': 'high_nulls',
                'severity': 'high' if col_data['null_percentage'] > 80 else 'medium',
                'value': col_data['null_percentage'],
                'threshold': 50
            })
        
        # Low cardinality (potential duplicates)
        if col_data['distinct_count'] < row_count * 0.1:
            issues.append({
                'type': 'low_cardinality',
                'severity': 'medium',
                'value': col_data['distinct_count'],
                'percentage': (col_data['distinct_count'] / row_count) * 100
            })
        
        # String length issues
        if col_data['type'].startswith('VARCHAR') and col_data['avg_length']:
            max_length = int(col_data['type'].split('(')[1].split(')')[0])
            if col_data['avg_length'] > max_length * 0.9:
                issues.append({
                    'type': 'length_violation',
                    'severity': 'high',
                    'avg_length': col_data['avg_length'],
                    'max_length': max_length
                })
        
        return issues
```

### 2.2 Cross-Table Integrity Checks

```python
class ReferentialIntegrityChecker:
    def __init__(self, conn_params):
        self.conn = teradatasql.connect(**conn_params)
    
    def check_foreign_key_integrity(self, database):
        """Check referential integrity across tables"""
        integrity_issues = []
        
        # Get foreign key relationships
        fk_query = f"""
        SELECT 
            DatabaseName, 
            TableName, 
            ColumnName,
            ReferencedDatabaseName,
            ReferencedTableName,
            ReferencedColumnName
        FROM dbc.ForeignKeysV 
        WHERE DatabaseName = '{database}'
        """
        
        cursor = self.conn.cursor()
        cursor.execute(fk_query)
        foreign_keys = cursor.fetchall()
        
        for fk in foreign_keys:
            source_table = f"{fk[0]}.{fk[1]}"
            source_column = fk[2]
            target_table = f"{fk[3]}.{fk[4]}"
            target_column = fk[5]
            
            # Check for orphaned records
            orphan_query = f"""
            SELECT COUNT(*) 
            FROM {source_table} s
            LEFT JOIN {target_table} t ON s.{source_column} = t.{target_column}
            WHERE t.{target_column} IS NULL AND s.{source_column} IS NOT NULL
            """
            
            cursor.execute(orphan_query)
            orphan_count = cursor.fetchone()[0]
            
            if orphan_count > 0:
                integrity_issues.append({
                    'type': 'orphaned_records',
                    'source_table': source_table,
                    'source_column': source_column,
                    'target_table': target_table,
                    'target_column': target_column,
                    'orphan_count': orphan_count,
                    'severity': 'high' if orphan_count > 1000 else 'medium'
                })
        
        return integrity_issues
```

---

## 3. Data Cleansing Strategy

### 3.1 Cleansing Rules by Data Type

**Date/Time Cleansing:**
```python
def cleanse_dates(data, column, format_patterns):
    """Clean invalid dates"""
    cleaned_data = data.copy()
    
    for pattern in format_patterns:
        try:
            # Try to parse dates with different patterns
            cleaned_data[column] = pd.to_datetime(
                cleaned_data[column], 
                format=pattern, 
                errors='coerce'
            )
        except:
            continue
    
    # Replace invalid dates with NULL
    cleaned_data[column] = cleaned_data[column].where(
        pd.notnull(cleaned_data[column]), 
        None
    )
    
    return cleaned_data
```

**String Cleansing:**
```python
def cleanse_strings(data, column, max_length):
    """Clean string data"""
    cleaned_data = data.copy()
    
    # Trim whitespace
    cleaned_data[column] = cleaned_data[column].str.strip()
    
    # Replace empty strings with NULL
    cleaned_data[column] = cleaned_data[column].replace('', None)
    
    # Truncate if too long
    if max_length:
        cleaned_data[column] = cleaned_data[column].str[:max_length]
    
    return cleaned_data
```

**Numeric Cleansing:**
```python
def cleanse_numerics(data, column, min_val, max_val):
    """Clean numeric data"""
    cleaned_data = data.copy()
    
    # Convert to numeric, invalid becomes NaN
    cleaned_data[column] = pd.to_numeric(cleaned_data[column], errors='coerce')
    
    # Apply bounds
    if min_val is not None:
        cleaned_data[column] = cleaned_data[column].clip(lower=min_val)
    if max_val is not None:
        cleaned_data[column] = cleaned_data[column].clip(upper=max_val)
    
    return cleaned_data
```

### 3.2 Business Rule Validation

```python
class BusinessRuleValidator:
    def __init__(self, rules_config):
        self.rules = rules_config
    
    def validate_customer_data(self, data):
        """Validate customer business rules"""
        issues = []
        
        # Email format validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        invalid_emails = data[~data['EMAIL'].str.match(email_pattern, na=False)]
        if len(invalid_emails) > 0:
            issues.append({
                'type': 'invalid_email',
                'count': len(invalid_emails),
                'severity': 'medium'
            })
        
        # Phone format validation
        phone_pattern = r'^\+?[\d\s\-\(\)]{10,}$'
        invalid_phones = data[~data['PHONE'].str.match(phone_pattern, na=False)]
        if len(invalid_phones) > 0:
            issues.append({
                'type': 'invalid_phone',
                'count': len(invalid_phones),
                'severity': 'low'
            })
        
        # Status validation
        valid_statuses = ['ACTIVE', 'INACTIVE', 'SUSPENDED']
        invalid_statuses = data[~data['STATUS'].isin(valid_statuses)]
        if len(invalid_statuses) > 0:
            issues.append({
                'type': 'invalid_status',
                'count': len(invalid_statuses),
                'severity': 'high'
            })
        
        return issues
```

---

## 4. Data Quality Monitoring

### 4.1 Real-Time Quality Metrics

**Script:** `scripts/monitoring/quality_monitor.py`

```python
class DataQualityMonitor:
    def __init__(self, snowflake_conn, s3_client):
        self.sf_conn = snowflake_conn
        self.s3_client = s3_client
    
    def monitor_cdc_quality(self, table_name):
        """Monitor data quality during CDC"""
        quality_metrics = {
            'table': table_name,
            'timestamp': datetime.now().isoformat(),
            'metrics': {}
        }
        
        # Check for null percentage increase
        null_query = f"""
        SELECT 
            COUNT(*) as total_rows,
            SUM(CASE WHEN {self.get_timestamp_column(table_name)} IS NULL THEN 1 ELSE 0 END) as null_count
        FROM {table_name}
        WHERE {self.get_timestamp_column(table_name)} >= CURRENT_DATE - 1
        """
        
        cursor = self.sf_conn.cursor()
        cursor.execute(null_query)
        result = cursor.fetchone()
        
        null_percentage = (result[1] / result[0]) * 100 if result[0] > 0 else 0
        
        quality_metrics['metrics']['null_percentage'] = null_percentage
        
        # Alert if quality degrades
        if null_percentage > 20:  # Threshold
            self.send_quality_alert(table_name, 'high_nulls', null_percentage)
        
        return quality_metrics
    
    def send_quality_alert(self, table, issue_type, value):
        """Send quality alert"""
        alert = {
            'timestamp': datetime.now().isoformat(),
            'table': table,
            'issue_type': issue_type,
            'value': value,
            'severity': 'high' if value > 50 else 'medium'
        }
        
        # Send to monitoring system
        self.s3_client.put_object(
            Bucket='quality-alerts',
            Key=f"alerts/{datetime.now().strftime('%Y/%m/%d')}/{table}_{issue_type}.json",
            Body=json.dumps(alert)
        )
```

### 4.2 Quality Dashboard

**Snowflake Dashboard Query:**
```sql
-- Data Quality Dashboard
CREATE OR REPLACE VIEW data_quality_dashboard AS
SELECT 
    table_name,
    column_name,
    data_type,
    total_rows,
    null_count,
    null_percentage,
    distinct_count,
    duplicate_percentage,
    CASE 
        WHEN null_percentage > 50 THEN 'CRITICAL'
        WHEN null_percentage > 20 THEN 'WARNING'
        ELSE 'GOOD'
    END as quality_status,
    last_updated
FROM data_quality_metrics
WHERE last_updated >= CURRENT_DATE - 7
ORDER BY quality_status DESC, null_percentage DESC;
```

---

## 5. Validation During Migration

### 5.1 Pre-Migration Validation

```python
def validate_source_data_quality(database, tables):
    """Validate source data quality before migration"""
    profiler = DataQualityProfiler(conn_params)
    validator = BusinessRuleValidator(rules_config)
    
    validation_results = {
        'overall_status': 'PASS',
        'tables': {}
    }
    
    for table in tables:
        print(f"Profiling {table}...")
        profile = profiler.profile_table(database, table)
        
        # Check for critical issues
        critical_issues = []
        for col_name, col_data in profile['columns'].items():
            for issue in col_data['quality_issues']:
                if issue['severity'] == 'high':
                    critical_issues.append(issue)
        
        validation_results['tables'][table] = {
            'profile': profile,
            'critical_issues': critical_issues,
            'status': 'PASS' if len(critical_issues) == 0 else 'FAIL'
        }
        
        if len(critical_issues) > 0:
            validation_results['overall_status'] = 'FAIL'
    
    return validation_results
```

### 5.2 Post-Migration Validation

```python
def validate_migrated_data_quality(source_profile, target_conn, table_name):
    """Validate data quality after migration"""
    validation_results = {
        'table': table_name,
        'status': 'PASS',
        'issues': []
    }
    
    # Row count validation
    source_count = source_profile['row_count']
    target_count = get_target_row_count(target_conn, table_name)
    
    if source_count != target_count:
        validation_results['status'] = 'FAIL'
        validation_results['issues'].append({
            'type': 'row_count_mismatch',
            'source': source_count,
            'target': target_count
        })
    
    # Column-level validation
    for col_name, col_data in source_profile['columns'].items():
        source_nulls = col_data['null_count']
        target_nulls = get_target_null_count(target_conn, table_name, col_name)
        
        if source_nulls != target_nulls:
            validation_results['status'] = 'FAIL'
            validation_results['issues'].append({
                'type': 'null_count_mismatch',
                'column': col_name,
                'source_nulls': source_nulls,
                'target_nulls': target_nulls
            })
    
    return validation_results
```

---

## 6. Quality Remediation

### 6.1 Automated Remediation

```python
class DataQualityRemediator:
    def __init__(self, conn_params):
        self.conn = teradatasql.connect(**conn_params)
    
    def remediate_high_nulls(self, database, table, column, strategy='default'):
        """Remediate high null percentage"""
        if strategy == 'default':
            # Replace nulls with default value
            default_value = self.get_default_value(database, table, column)
            query = f"""
            UPDATE {database}.{table} 
            SET {column} = '{default_value}' 
            WHERE {column} IS NULL
            """
        elif strategy == 'remove':
            # Remove rows with nulls
            query = f"DELETE FROM {database}.{table} WHERE {column} IS NULL"
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        self.conn.commit()
        
        return cursor.rowcount
    
    def remediate_duplicates(self, database, table, key_columns):
        """Remove duplicate records"""
        # Keep the latest record based on timestamp
        query = f"""
        DELETE FROM {database}.{table} t1
        WHERE EXISTS (
            SELECT 1 FROM {database}.{table} t2
            WHERE t1.{key_columns[0]} = t2.{key_columns[0]}
            AND t1.LAST_UPDATE_TS < t2.LAST_UPDATE_TS
        )
        """
        
        cursor = self.conn.cursor()
        cursor.execute(query)
        self.conn.commit()
        
        return cursor.rowcount
```

### 6.2 Manual Remediation Process

**For Critical Issues:**
1. **Pause migration** if quality issues are critical
2. **Analyze root cause** of quality problems
3. **Apply cleansing rules** based on business requirements
4. **Re-validate** data quality
5. **Resume migration** only after quality is acceptable

---

## 7. Implementation Checklist

### Phase 1: Assessment
- [ ] Profile all source tables for data quality
- [ ] Identify quality issues and severity levels
- [ ] Document business rules and validation criteria
- [ ] Create quality baseline report

### Phase 2: Cleansing
- [ ] Implement automated cleansing rules
- [ ] Apply business rule validations
- [ ] Remediate critical quality issues
- [ ] Validate cleansing results

### Phase 3: Monitoring
- [ ] Set up real-time quality monitoring
- [ ] Create quality dashboards and alerts
- [ ] Implement CDC quality checks
- [ ] Test alerting mechanisms

### Phase 4: Validation
- [ ] Validate source data quality before migration
- [ ] Validate target data quality after migration
- [ ] Compare source vs target quality metrics
- [ ] Document any quality discrepancies

---

## 8. Quality Metrics and Reporting

### 8.1 Quality Score Calculation

```python
def calculate_quality_score(profile):
    """Calculate overall data quality score"""
    total_columns = len(profile['columns'])
    quality_score = 100
    
    for col_name, col_data in profile['columns'].items():
        for issue in col_data['quality_issues']:
            if issue['severity'] == 'high':
                quality_score -= 10
            elif issue['severity'] == 'medium':
                quality_score -= 5
            else:
                quality_score -= 2
    
    return max(0, quality_score)
```

### 8.2 Quality Reporting

**Daily Quality Report:**
- Overall quality score by table
- Top quality issues by severity
- Quality trends over time
- Remediation actions taken

**Weekly Quality Summary:**
- Quality improvement recommendations
- Business impact assessment
- Resource requirements for remediation
- Quality governance updates

---

This comprehensive data quality strategy ensures that data integrity is maintained throughout the migration process, with automated monitoring and remediation capabilities to address any quality issues that arise.
