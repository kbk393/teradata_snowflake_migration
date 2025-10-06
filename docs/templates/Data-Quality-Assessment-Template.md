# Data Quality Assessment Template

**Database:** [DATABASE_NAME]  
**Date:** [DATE]  
**Assessor:** [NAME]  
**Reviewer:** [NAME]  

---

## Assessment Overview

| Field | Value |
|-------|-------|
| **Database Name** | [DATABASE_NAME] |
| **Assessment Date** | [DATE] |
| **Total Tables Assessed** | [COUNT] |
| **Total Records Assessed** | [COUNT] |
| **Assessment Duration** | [DURATION] |
| **Quality Score** | [SCORE]/100 |

---

## Quality Dimensions

### Completeness
- **Definition:** Percentage of non-null values
- **Threshold:** >80% for critical fields, >50% for optional fields
- **Weight:** 25%

### Accuracy
- **Definition:** Data correctness and validity
- **Threshold:** >95% for critical data, >90% for standard data
- **Weight:** 25%

### Consistency
- **Definition:** Uniformity across systems
- **Threshold:** >95% consistency
- **Weight:** 20%

### Validity
- **Definition:** Conformance to business rules
- **Threshold:** >95% compliance
- **Weight:** 15%

### Uniqueness
- **Definition:** Absence of duplicates
- **Threshold:** <5% duplicates
- **Weight:** 10%

### Timeliness
- **Definition:** Data freshness and currency
- **Threshold:** <24 hours for real-time data
- **Weight:** 5%

---

## Table Assessment

### Table: [TABLE_NAME]

| Field | Value |
|-------|-------|
| **Table Name** | [TABLE_NAME] |
| **Total Records** | [COUNT] |
| **Assessment Date** | [DATE] |
| **Quality Score** | [SCORE]/100 |
| **Overall Status** | [PASS/FAIL/CONDITIONAL] |

#### Completeness Assessment

| Column | Total Records | Null Count | Null % | Threshold | Status |
|--------|---------------|------------|--------|-----------|--------|
| [COLUMN1] | [COUNT] | [COUNT] | [%] | [%] | [PASS/FAIL] |
| [COLUMN2] | [COUNT] | [COUNT] | [%] | [%] | [PASS/FAIL] |

#### Accuracy Assessment

| Column | Invalid Count | Invalid % | Threshold | Status | Issues |
|--------|---------------|-----------|-----------|--------|--------|
| [COLUMN1] | [COUNT] | [%] | [%] | [PASS/FAIL] | [ISSUES] |
| [COLUMN2] | [COUNT] | [%] | [%] | [PASS/FAIL] | [ISSUES] |

#### Consistency Assessment

| Column | Inconsistent Count | Inconsistent % | Threshold | Status | Issues |
|--------|-------------------|----------------|-----------|--------|--------|
| [COLUMN1] | [COUNT] | [%] | [%] | [PASS/FAIL] | [ISSUES] |
| [COLUMN2] | [COUNT] | [%] | [%] | [PASS/FAIL] | [ISSUES] |

#### Validity Assessment

| Business Rule | Violation Count | Violation % | Threshold | Status | Issues |
|---------------|-----------------|-------------|-----------|--------|--------|
| [RULE1] | [COUNT] | [%] | [%] | [PASS/FAIL] | [ISSUES] |
| [RULE2] | [COUNT] | [%] | [%] | [PASS/FAIL] | [ISSUES] |

#### Uniqueness Assessment

| Column/Combination | Duplicate Count | Duplicate % | Threshold | Status |
|-------------------|-----------------|-------------|-----------|--------|
| [COLUMN1] | [COUNT] | [%] | [%] | [PASS/FAIL] |
| [COLUMN1, COLUMN2] | [COUNT] | [%] | [%] | [PASS/FAIL] |

#### Timeliness Assessment

| Column | Stale Records | Stale % | Threshold | Status |
|--------|---------------|---------|-----------|--------|
| [COLUMN1] | [COUNT] | [%] | [%] | [PASS/FAIL] |

---

## Data Quality Issues

### Critical Issues

| Issue ID | Table | Column | Issue Type | Severity | Count | Impact | Resolution |
|----------|-------|--------|------------|----------|-------|--------|------------|
| [ISSUE1] | [TABLE] | [COLUMN] | [TYPE] | [HIGH] | [COUNT] | [IMPACT] | [RESOLUTION] |

### Major Issues

| Issue ID | Table | Column | Issue Type | Severity | Count | Impact | Resolution |
|----------|-------|--------|------------|----------|-------|--------|------------|
| [ISSUE1] | [TABLE] | [COLUMN] | [TYPE] | [MEDIUM] | [COUNT] | [IMPACT] | [RESOLUTION] |

### Minor Issues

| Issue ID | Table | Column | Issue Type | Severity | Count | Impact | Resolution |
|----------|-------|--------|------------|----------|-------|--------|------------|
| [ISSUE1] | [TABLE] | [COLUMN] | [TYPE] | [LOW] | [COUNT] | [IMPACT] | [RESOLUTION] |

---

## Data Profiling Results

### Table: [TABLE_NAME]

#### Column Statistics

| Column | Min Value | Max Value | Avg Value | Median | Mode | Std Dev | Distinct Count |
|--------|-----------|-----------|-----------|--------|------|---------|----------------|
| [COLUMN1] | [VALUE] | [VALUE] | [VALUE] | [VALUE] | [VALUE] | [VALUE] | [COUNT] |
| [COLUMN2] | [VALUE] | [VALUE] | [VALUE] | [VALUE] | [VALUE] | [VALUE] | [COUNT] |

#### Sample Values

| Column | Sample Values |
|--------|---------------|
| [COLUMN1] | [VALUE1], [VALUE2], [VALUE3] |
| [COLUMN2] | [VALUE1], [VALUE2], [VALUE3] |

#### Data Distribution

| Column | Value Range | Count | Percentage |
|--------|-------------|-------|------------|
| [COLUMN1] | [RANGE1] | [COUNT] | [%] |
| [COLUMN1] | [RANGE2] | [COUNT] | [%] |

---

## Business Rule Validation

### Table: [TABLE_NAME]

| Rule ID | Rule Description | Validation Query | Pass Count | Fail Count | Pass Rate | Status |
|---------|------------------|------------------|------------|------------|-----------|--------|
| [RULE1] | [DESCRIPTION] | [QUERY] | [COUNT] | [COUNT] | [%] | [PASS/FAIL] |
| [RULE2] | [DESCRIPTION] | [QUERY] | [COUNT] | [COUNT] | [%] | [PASS/FAIL] |

#### Rule Violations

| Rule ID | Violation Description | Count | Impact | Resolution |
|---------|----------------------|-------|--------|------------|
| [RULE1] | [DESCRIPTION] | [COUNT] | [IMPACT] | [RESOLUTION] |

---

## Referential Integrity

### Table: [TABLE_NAME]

| Foreign Key | Referenced Table | Referenced Column | Orphan Count | Orphan % | Status |
|-------------|------------------|-------------------|--------------|----------|--------|
| [FK1] | [TABLE] | [COLUMN] | [COUNT] | [%] | [PASS/FAIL] |

#### Integrity Issues

| Foreign Key | Issue Description | Count | Impact | Resolution |
|-------------|-------------------|-------|--------|------------|
| [FK1] | [DESCRIPTION] | [COUNT] | [IMPACT] | [RESOLUTION] |

---

## Data Cleansing Recommendations

### Table: [TABLE_NAME]

| Issue Type | Recommended Action | Priority | Effort | Impact |
|------------|-------------------|----------|--------|--------|
| [ISSUE1] | [ACTION] | [HIGH/MEDIUM/LOW] | [EFFORT] | [IMPACT] |
| [ISSUE2] | [ACTION] | [HIGH/MEDIUM/LOW] | [EFFORT] | [IMPACT] |

#### Cleansing Scripts

| Issue | Cleansing Script | Parameters | Expected Result |
|-------|------------------|------------|-----------------|
| [ISSUE1] | [SCRIPT] | [PARAMS] | [RESULT] |

---

## Migration Readiness

### Table: [TABLE_NAME]

| Readiness Criteria | Status | Notes |
|-------------------|--------|-------|
| **Quality Score >80%** | [PASS/FAIL] | [NOTES] |
| **Critical Issues Resolved** | [PASS/FAIL] | [NOTES] |
| **Business Rules Validated** | [PASS/FAIL] | [NOTES] |
| **Referential Integrity** | [PASS/FAIL] | [NOTES] |
| **Cleansing Plan Defined** | [PASS/FAIL] | [NOTES] |
| **Migration Ready** | [YES/NO] | [NOTES] |

---

## Quality Trends

### Historical Quality Scores

| Date | Quality Score | Issues Found | Issues Resolved |
|------|---------------|--------------|-----------------|
| [DATE1] | [SCORE] | [COUNT] | [COUNT] |
| [DATE2] | [SCORE] | [COUNT] | [COUNT] |
| [DATE3] | [SCORE] | [COUNT] | [COUNT] |

### Quality Improvement Plan

| Phase | Actions | Timeline | Expected Improvement |
|-------|---------|----------|---------------------|
| **Phase 1** | [ACTIONS] | [TIMELINE] | [IMPROVEMENT] |
| **Phase 2** | [ACTIONS] | [TIMELINE] | [IMPROVEMENT] |
| **Phase 3** | [ACTIONS] | [TIMELINE] | [IMPROVEMENT] |

---

## Monitoring and Alerting

### Quality Metrics

| Metric | Current Value | Threshold | Alert Level |
|--------|---------------|-----------|-------------|
| **Overall Quality Score** | [SCORE] | [THRESHOLD] | [LEVEL] |
| **Critical Issues** | [COUNT] | [THRESHOLD] | [LEVEL] |
| **Data Freshness** | [HOURS] | [THRESHOLD] | [LEVEL] |

### Alerting Rules

| Condition | Action | Recipients |
|-----------|--------|------------|
| **Quality Score <80%** | [ACTION] | [RECIPIENTS] |
| **Critical Issues >10** | [ACTION] | [RECIPIENTS] |
| **Data Stale >24h** | [ACTION] | [RECIPIENTS] |

---

## Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| **Data Quality Analyst** | [NAME] | [DATE] | [SIGNATURE] |
| **Business Analyst** | [NAME] | [DATE] | [SIGNATURE] |
| **Data Architect** | [NAME] | [DATE] | [SIGNATURE] |
| **Project Manager** | [NAME] | [DATE] | [SIGNATURE] |

---

**Document Version:** 1.0  
**Last Updated:** [DATE]  
**Next Review:** [DATE]
