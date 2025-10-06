# SnowConvert Decision Guide: When to Use vs. Python

## TL;DR
- Prefer Python for cost control, customization, validation, and automation.
- Use SnowConvert selectively to accelerate bulk SQL translation, then review outputs.

## Use SnowConvert When
- Thousands of Teradata DDL/view/macro/procedure scripts need initial translation.
- You can allocate time for human review and test execution.
- Licensing is available and justified by volume/time savings.

## Prefer Python When
- Budget-constrained; avoid licensing costs.
- Heavy customization, observability, and automation are required.
- You need integrated validation (counts/checksums/KPIs) and retries/rollback.

## Review & QA Checklist for Converted SQL
- Syntax: Runs without errors in Snowflake.
- Semantics: Data types, nullability, precision/scale, defaults mapped correctly.
- Security: Roles/grants align with RBAC design.
- Performance: Remove unsupported indexes; consider clustering/materialized views.
- Temporal/triggers: Re-architect using streams/tasks where applicable.
- Functions: Verify UDF/procedure logic, replace unsupported functions.

## Process
1. Inventory inputs (Teradata SQL corpus) and categorize by object type.
2. Run SnowConvert in batches; keep source/translated outputs versioned.
3. Apply Python post-processing for type normalization and naming conventions.
4. Execute in Snowflake dev schema; run validation queries.
5. Address exceptions manually; document changes.
6. Promote via CI/CD with review gates.
