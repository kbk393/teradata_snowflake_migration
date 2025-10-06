# Cutover & Guardrails Checklist

This checklist ensures safe, predictable cutover with cost and reliability guardrails.

## Decision Gates
- Switch to SnowConvert if: >5,000 SQL objects or >2 weeks manual conversion effort.
- Escalate to TPT/vendor if: sustained required throughput > 15 GB/min and budget approved.

## Cost Guardrails
- Resource Monitors: set per-warehouse monthly credit caps and auto-suspend on threshold.
- Auto-suspend/resume: suspend after 2–5 min idle; tag warehouses for cost attribution.
- Alerts: credits/day anomaly detection; notify Slack/Email on 2× baseline.

## CDC SLOs (references: CDC SLOs & Alerts)
- p95 lag < 5 minutes; error rate < 0.1% per batch; backlog catch-up < 30 minutes.

## Pre-Cutover Dry Run
- Final delta sync rehearsal; validation (counts/checksums/KPIs) pass.
- Rollback drill executed in last 7 days; RTO/RPO recorded.
- Approvals captured: data owner, app owner, platform owner.

## Cutover Window
- Freeze writes on Teradata or scope to read-only window.
- Run final CDC apply; validate critical KPIs.
- Switch application endpoints/connection strings.
- Enable heightened monitoring for first 24 hours.

## Rollback Plan
- Preconditions: validation failure or SLO breach.
- Steps: revert application endpoints; restore Snowflake from clone/time travel; resume CDC.
- Communication: notify stakeholders; incident ticket.
