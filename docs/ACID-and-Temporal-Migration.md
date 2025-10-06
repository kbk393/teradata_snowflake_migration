# ACID and Temporal Migration: Teradata → Snowflake

## Scope
Guidance for migrating transactional/temporal patterns from Teradata to Snowflake with streams/tasks and time travel.

## Key Concepts
- Snowflake is ACID at statement level; use MERGE/transactions for consistency.
- Use streams to capture table changes; tasks to schedule/chain merges.
- Time Travel provides point-in-time recovery and debugging.

## Common Patterns
1. CDC Apply (Upsert/Delete)
   - Source: timestamp or change table
   - Pattern: stage deltas → `MERGE` into target using business keys
   - Idempotency: deterministic `MERGE` predicates, stable ordering
2. Batched Transactions
   - Wrap related DML in a single transaction; commit/rollback on validation
3. Compensating Actions
   - For multi-table invariants, use staging tables and swap/rename on success
4. Temporal Queries
   - Replace Teradata temporal with explicit valid_from/valid_to or use History tables
   - Use Time Travel for short-term point-in-time access; archive for long-term

## Implementation Tips
- Consistent keys: define natural/business keys for MERGE predicates
- Ordering: apply parent tables before children to satisfy FKs
- Idempotency: ensure repeated runs yield same end state
- Retry policy: catch transient errors; backoff and resume from checkpoints
- Auditing: record batch IDs, row counts, checksums before/after

## Streams/Tasks Example (Sketch)
- Create stream on staging table; schedule task to merge every N minutes
- Pause tasks during cutover window; run final sync; validate; resume post-cutover

## Limitations & Caveats
- No server-side triggers; replace with streams/tasks or application logic
- Long transactions can be expensive; prefer small batches
- Time Travel retention impacts cost; set appropriate retention periods
