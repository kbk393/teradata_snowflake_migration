# CDC SLOs & Alerts

Define service objectives, measures, and alerting for CDC reliability.

## Service Level Objectives
- **Lag**: p95 < 5 minutes during business hours
- **Backlog**: catch-up < 30 minutes after 1 hour pause
- **Freshness**: p99 record age < 10 minutes for critical tables
- **Error Rate**: < 0.1% failed rows per batch (auto-retry)

## Measurement
- Lag: Snowflake `query_history` + watermark table timestamps
- Backlog: delta volume vs processed rows per interval
- Errors: dead-letter counts, retry success rate
- Freshness: `last_update_ts` vs current time distribution

## Alerting Thresholds
- Warning: lag > 5 min for 2 consecutive intervals
- Critical: lag > 10 min OR backlog ETA > 30 min OR error rate > 0.5%
- Auto actions: scale warehouse up one size on sustained critical for 15 min

## Runbooks
- Lag Spike: validate network/export throughput; temporarily scale warehouse; reduce batch size; prioritize hot tables
- Backlog: enable parallel apply by key ranges; increase task frequency; scale compute
- Error Bursts: inspect dead-letter rows; hotfix mapping; reprocess failed batch ids

## Observability
- Dashboards: lag over time, processed rows/min, error rate, credits/hour
- Tags: `query_tag='cdc_apply'` for easy filtering
- Logs: persistent storage of CDC apply outcomes for 30+ days
