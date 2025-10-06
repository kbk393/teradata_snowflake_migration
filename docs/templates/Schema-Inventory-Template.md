# Schema Inventory Template

**Database:** [DATABASE_NAME]  
**Date:** [DATE]  
**Extracted By:** [NAME]  
**Reviewer:** [NAME]  

---

## Database Overview

| Field | Value |
|-------|-------|
| **Database Name** | [DATABASE_NAME] |
| **Total Tables** | [COUNT] |
| **Total Views** | [COUNT] |
| **Total Procedures** | [COUNT] |
| **Total Functions** | [COUNT] |
| **Total Indexes** | [COUNT] |
| **Total Constraints** | [COUNT] |
| **Extraction Date** | [DATE] |
| **Teradata Version** | [VERSION] |

---

## Table Inventory

### Table: [TABLE_NAME]

| Field | Value |
|-------|-------|
| **Table Name** | [TABLE_NAME] |
| **Schema** | [SCHEMA_NAME] |
| **Table Type** | [PERMANENT/TEMPORARY/VOLATILE] |
| **Row Count** | [COUNT] |
| **Size (MB)** | [SIZE] |
| **Primary Index** | [COLUMN_NAME] |
| **Partitioning** | [YES/NO] |
| **Compression** | [YES/NO] |
| **Last Modified** | [DATE] |
| **Has Timestamp** | [YES/NO] |
| **Timestamp Column** | [COLUMN_NAME] |

#### Columns

| Column Name | Data Type | Length | Precision | Scale | Nullable | Default | Comment |
|-------------|-----------|--------|-----------|-------|----------|---------|---------|
| [COLUMN1] | [TYPE] | [LENGTH] | [PRECISION] | [SCALE] | [Y/N] | [DEFAULT] | [COMMENT] |
| [COLUMN2] | [TYPE] | [LENGTH] | [PRECISION] | [SCALE] | [Y/N] | [DEFAULT] | [COMMENT] |

#### Constraints

| Constraint Name | Type | Columns | Referenced Table | Referenced Columns |
|-----------------|------|---------|------------------|-------------------|
| [CONSTRAINT1] | [PRIMARY/FOREIGN/UNIQUE] | [COLUMNS] | [TABLE] | [COLUMNS] |

#### Indexes

| Index Name | Type | Columns | Unique | Comment |
|------------|------|---------|--------|---------|
| [INDEX1] | [PRIMARY/SECONDARY] | [COLUMNS] | [Y/N] | [COMMENT] |

#### Dependencies

| Dependency Type | Referenced Object | Relationship |
|-----------------|-------------------|--------------|
| [FOREIGN_KEY/VIEW/PROCEDURE] | [OBJECT_NAME] | [RELATIONSHIP] |

---

## Data Type Mapping

### Teradata to Snowflake Type Mapping

| Teradata Type | Snowflake Type | Conversion Notes | Risk Level |
|---------------|----------------|------------------|------------|
| DECIMAL(p,s) | NUMBER(p,s) | Direct mapping | Low |
| INTEGER | NUMBER(10,0) | Direct mapping | Low |
| SMALLINT | NUMBER(5,0) | Direct mapping | Low |
| BIGINT | NUMBER(19,0) | Direct mapping | Low |
| FLOAT | FLOAT | Direct mapping | Low |
| CHAR(n) | CHAR(n) | Direct mapping | Low |
| VARCHAR(n) | VARCHAR(n) | Direct mapping | Low |
| CLOB | STRING | Size increase | Low |
| DATE | DATE | Direct mapping | Low |
| TIME | TIME | Direct mapping | Low |
| TIMESTAMP | TIMESTAMP_NTZ | Direct mapping | Low |
| TIMESTAMP WITH TIME ZONE | TIMESTAMP_TZ | Direct mapping | Low |
| PERIOD | VARCHAR(50) | Convert to string | Medium |
| JSON | VARIANT | Native support | Low |
| XML | VARIANT | Convert to JSON | Medium |
| BYTE | BINARY | Direct mapping | Low |
| VARBYTE | BINARY | Direct mapping | Low |

---

## Schema Dependencies

### Table Dependencies

| Table | Dependencies | Dependents |
|-------|--------------|------------|
| [TABLE1] | [DEPENDENCIES] | [DEPENDENTS] |
| [TABLE2] | [DEPENDENCIES] | [DEPENDENTS] |

### Migration Order

| Order | Table | Reason |
|-------|-------|--------|
| 1 | [TABLE1] | No dependencies |
| 2 | [TABLE2] | Depends on TABLE1 |
| 3 | [TABLE3] | Depends on TABLE1, TABLE2 |

---

## Data Quality Assessment

### Table: [TABLE_NAME]

| Quality Metric | Value | Threshold | Status |
|----------------|-------|-----------|---------|
| **Null Percentage** | [%] | <20% | [PASS/FAIL] |
| **Duplicate Percentage** | [%] | <5% | [PASS/FAIL] |
| **Invalid Format Percentage** | [%] | <5% | [PASS/FAIL] |
| **Referential Integrity** | [%] | 100% | [PASS/FAIL] |

#### Quality Issues

| Issue Type | Description | Severity | Remediation |
|------------|-------------|----------|-------------|
| [ISSUE1] | [DESCRIPTION] | [HIGH/MEDIUM/LOW] | [REMEDIATION] |

---

## Migration Readiness

### Table: [TABLE_NAME]

| Readiness Criteria | Status | Notes |
|-------------------|--------|-------|
| **Schema Mapped** | [COMPLETE/PARTIAL/NOT_STARTED] | [NOTES] |
| **DDL Generated** | [COMPLETE/PARTIAL/NOT_STARTED] | [NOTES] |
| **Data Quality Assessed** | [COMPLETE/PARTIAL/NOT_STARTED] | [NOTES] |
| **Dependencies Resolved** | [COMPLETE/PARTIAL/NOT_STARTED] | [NOTES] |
| **Migration Ready** | [YES/NO] | [NOTES] |

---

## Clustering Recommendations

### Table: [TABLE_NAME]

| Clustering Strategy | Columns | Rationale |
|-------------------|---------|-----------|
| **Primary Key Clustering** | [COLUMNS] | [RATIONALE] |
| **Date Clustering** | [COLUMNS] | [RATIONALE] |
| **Hash Clustering** | [COLUMNS] | [RATIONALE] |

---

## Performance Considerations

### Table: [TABLE_NAME]

| Consideration | Impact | Mitigation |
|---------------|--------|------------|
| **Large Table Size** | [HIGH/MEDIUM/LOW] | [MITIGATION] |
| **High Query Frequency** | [HIGH/MEDIUM/LOW] | [MITIGATION] |
| **Complex Joins** | [HIGH/MEDIUM/LOW] | [MITIGATION] |
| **Data Skew** | [HIGH/MEDIUM/LOW] | [MITIGATION] |

---

## Security and Compliance

### Table: [TABLE_NAME]

| Security Aspect | Status | Notes |
|-----------------|--------|-------|
| **Sensitive Data** | [YES/NO] | [NOTES] |
| **Encryption Required** | [YES/NO] | [NOTES] |
| **Access Controls** | [DEFINED/UNDEFINED] | [NOTES] |
| **Compliance Requirements** | [LIST] | [NOTES] |

---

## Migration Notes

### Table: [TABLE_NAME]

| Note Type | Description |
|-----------|-------------|
| **Special Considerations** | [NOTES] |
| **Manual Adjustments** | [NOTES] |
| **Testing Requirements** | [NOTES] |
| **Post-Migration Tasks** | [NOTES] |

---

## Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| **Data Architect** | [NAME] | [DATE] | [SIGNATURE] |
| **Database Administrator** | [NAME] | [DATE] | [SIGNATURE] |
| **Business Analyst** | [NAME] | [DATE] | [SIGNATURE] |
| **Project Manager** | [NAME] | [DATE] | [SIGNATURE] |

---

**Document Version:** 1.0  
**Last Updated:** [DATE]  
**Next Review:** [DATE]
