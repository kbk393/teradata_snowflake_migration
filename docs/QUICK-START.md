# Quick Start Guide: Teradata to Snowflake Migration

## 🎯 TL;DR - Choose Your Path

| If you want... | Choose | Cost | Downtime | Read |
|----------------|--------|------|----------|------|
| **Minimal downtime + cost** ⭐ | **Hybrid CDC (Option 5)** | **<$100** | **5-10 min** | [Guide](05-Cost-Optimized-Hybrid.md) |
| Simplest approach | Baseline Python (Option 1) | <$50 | 2-4 hours | [Guide](01-Baseline-Python.md) |
| Balanced speed/cost | Enhanced Python (Option 2) | $150-300 | 30-60 min | [Guide](02-Enhanced-Python-FASTEXPORT.md) |
| Maximum speed | TPT Enterprise (Option 3) | $3,800+ | 10-20 min | [Guide](03-Teradata-TPT-to-S3-to-Snowflake.md) |
| Ongoing sync | Direct Stream (Option 4) | $100-200 | 15-30 min | [Guide](04-Direct-Teradata-to-Snowflake.md) |

## 🚀 Recommended: Option 5 - Hybrid CDC Approach

### Why This is Best for You

Your requirement: "Migrate 5TB in 10 minutes"

**What you actually need:** 10-minute application downtime (not 10-minute total transfer)

**How we achieve it:**
```
┌─────────────────────────────────────────────────────────────┐
│  Week Before Cutover (NO DOWNTIME)                          │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  Bulk load 4.95TB historical data → S3 → Snowflake         │
│  (runs overnight, 2-3 days, zero business impact)          │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Continuous CDC (NO DOWNTIME)                               │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  Sync changes every 15 minutes                              │
│  (keeps Snowflake current to within 5 minutes)              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│  Cutover Day (5-10 MINUTE DOWNTIME) ⭐                      │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  1. Stop writes (T+0 min)                                   │
│  2. Sync final delta ~50GB (T+3 min)                        │
│  3. Validate (T+5 min)                                      │
│  4. Switch to Snowflake (T+8 min)                           │
│  5. Resume operations (T+10 min)                            │
└─────────────────────────────────────────────────────────────┘
```

### Cost Breakdown: $94 Total

```
Phase 1: Bulk Historical Load
  ├─ S3 storage (750GB × 7 days)      $18
  ├─ Snowflake SMALL warehouse (6h)   $12
  └─ EC2 for export (8 hours)         $15
                                      ─────
                          Subtotal:    $45

Phase 2: CDC Sync (2-3 days)
  ├─ S3 storage for deltas            $1
  ├─ Snowflake SMALL (15min × 96)     $24
  └─ EC2 continuous                   $20
                                      ─────
                          Subtotal:    $45

Phase 3: Cutover (10 minutes)
  └─ Snowflake SMALL (1h buffer)      $4
                                      ─────
                          Subtotal:    $4

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                     TOTAL COST:      $94
```

## 📊 All Options Compared

### Performance Matrix

```
Option 1: Baseline Python
  Time: ████████████████████ (2-4 hours)
  Cost: █ (<$50)
  Complexity: ██ (Low)

Option 2: Enhanced Python
  Time: ████████ (30-60 min)
  Cost: ███ ($150-300)
  Complexity: ████ (Medium)

Option 3: TPT Enterprise
  Time: ██ (10-20 min)
  Cost: ████████████████████ ($3,800+)
  Complexity: ████████ (High)

Option 4: Direct Stream
  Time: ████ (15-30 min)
  Cost: ██ ($100-200)
  Complexity: ███ (Low-Med)

Option 5: Hybrid CDC ⭐
  Perceived Time: █ (5-10 min downtime!)
  Cost: █ (<$100)
  Complexity: ████ (Medium)
```

### Architecture Comparison

```
Option 1: Baseline Python
┌──────────┐    ┌────────┐    ┌───┐    ┌───────────┐
│ Teradata │───→│ Python │───→│S3 │───→│ Snowflake │
└──────────┘    │ cursor │    └───┘    └───────────┘
                └────────┘
                  Slow ❌

Option 2: Enhanced Python
┌──────────┐    ┌────────────┐    ┌───┐    ┌───────────┐
│ Teradata │───→│ FASTEXPORT │───→│S3 │───→│ Snowflake │
└──────────┘    │  Parallel  │    └───┘    └───────────┘
                └────────────┘
                  Fast ✅

Option 3: TPT Enterprise
┌──────────┐    ┌─────────┐    ┌───┐    ┌───────────┐
│ Teradata │───→│   TPT   │───→│S3 │───→│ Snowflake │
└──────────┘    │ 1000+ │    └───┘    │Multi-cluster│
                │sessions │           └───────────┘
                └─────────┘
                  Fastest ✅ Expensive ❌

Option 5: Hybrid CDC ⭐
┌──────────┐    ┌──────────┐    ┌───┐    ┌───────────┐
│ Teradata │───→│Bulk+CDC  │───→│S3 │───→│ Snowflake │
└──────────┘    │Phased ✅ │    └───┘    └───────────┘
                └──────────┘
                  Smart timing: bulk slow (off-hours)
                               cutover fast (5-10min)
```

## ⚡ Quick Decision Tree

```
START: What's most important?

COST + MINIMAL DOWNTIME
  ↓
  Choose: Option 5 (Hybrid CDC)
  Cost: $94
  Downtime: 5-10 minutes
  Total time: 2-3 days (but runs in background)
  
ABSOLUTE SIMPLICITY
  ↓
  Choose: Option 1 (Baseline Python)
  Cost: <$50
  Downtime: 2-4 hours
  Complexity: Very Low

MAXIMUM SPEED (money no object)
  ↓
  Choose: Option 3 (TPT Enterprise)
  Cost: $3,800+
  Downtime: 10-20 minutes
  Requires: Enterprise infrastructure

ONGOING SYNC (not one-time)
  ↓
  Choose: Option 4 (Direct Stream)
  Cost: $100-200/month
  Real-time sync capability
```

## 🏁 Getting Started with Option 5 (Recommended)

### Step 1: Verify Prerequisites ✓

```bash
# Check if your tables have timestamps for CDC
SELECT COUNT(*) FROM dbc.ColumnsV 
WHERE DatabaseName = 'YOUR_DB' 
AND ColumnName LIKE '%UPDATE%TS%';

# Check network bandwidth (should be >1 Gbps)
iperf3 -c aws-endpoint -t 60

# Verify Python environment
python --version  # Need 3.8+
pip install pyarrow boto3 pandas
```

### Step 2: Run Pilot (100GB Sample)

```bash
# Export sample table
python scripts/pilot_export.py --table SAMPLE_TABLE --size 100GB

# Measure compression ratio
# Expected: 5TB → 1.5-2TB with Parquet+Snappy
du -sh export/  # Note actual compression

# Upload to S3 and time it
time aws s3 sync export/ s3://your-bucket/pilot/

# Load into Snowflake
snowsql -q "COPY INTO pilot_table FROM @stage"
```

### Step 3: Execute Full Migration

```bash
# Week 1: Bulk load (run over weekend)
python scripts/bulk_export.py --all-tables --parallel 10

# Week 2: CDC setup
python scripts/setup_cdc.py --interval 15min

# Week 3: Monitor CDC lag
python scripts/monitor_cdc.py  # Should show <5 min lag

# Week 4: Cutover (10 minute window)
python scripts/cutover.py --validate --switch
```

## 📋 Pre-Migration Checklist

### Business Requirements ✓
- [ ] Stakeholder approval for 2-3 day bulk load period
- [ ] Agreed cutover window (10 minutes downtime)
- [ ] Rollback plan approved
- [ ] Success criteria defined

### Technical Prerequisites ✓
- [ ] Tables have `last_update_ts` or equivalent
- [ ] Network bandwidth tested (>1 Gbps)
- [ ] S3 bucket created with proper IAM roles
- [ ] Snowflake account set up with storage integration
- [ ] EC2 instances provisioned for export

### Testing Completed ✓
- [ ] 100GB pilot successful
- [ ] Compression ratio measured
- [ ] CDC lag tested (<5 minutes)
- [ ] Validation scripts working
- [ ] Rollback procedure tested

## 🔍 Common Questions

### Q: Why not just use the current Python script?
**A:** Current script takes 2+ hours with no CDC strategy. Option 5 gives you 5-10 minute perceived downtime with safety.

### Q: Why not just use TPT if it's fastest?
**A:** TPT is 40x more expensive ($3,800 vs $94) and requires specialized infrastructure. Your business doesn't need 10-minute total transfer, just 10-minute downtime.

### Q: What if CDC lag exceeds 5 minutes?
**A:** 
1. Increase CDC sync frequency (5 min instead of 15)
2. Use MEDIUM warehouse instead of SMALL
3. Add more parallel CDC workers
Cost impact: +$50-100

### Q: What if tables don't have update timestamps?
**A:** 
Option 1: Add timestamps to tables (best)
Option 2: Use Teradata journal tables (complex)
Option 3: Accept longer cutover window (30-60 min)

### Q: Can I reduce costs further?
**A:** Yes, several options:
- Use Spot instances for EC2 (-70%)
- Run Snowflake loads during low-credit periods
- Delete S3 data immediately after validation
- Target cost: <$50

### Q: What's the risk if cutover fails?
**A:** Very low risk:
- Teradata stays available (read-only)
- Can rollback within 24 hours
- All data in S3 for replay
- CDC can re-sync if needed

## 📚 Documentation Index

1. [README.md](README.md) - Overview of all options
2. [01-Baseline-Python.md](01-Baseline-Python.md) - Simple Python approach
3. [02-Enhanced-Python-FASTEXPORT.md](02-Enhanced-Python-FASTEXPORT.md) - Optimized Python
4. [03-Teradata-TPT-to-S3-to-Snowflake.md](03-Teradata-TPT-to-S3-to-Snowflake.md) - Enterprise TPT
5. [04-Direct-Teradata-to-Snowflake.md](04-Direct-Teradata-to-Snowflake.md) - Direct streaming
6. **[05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md) - ⭐ RECOMMENDED**
7. [Comparison-and-Recommendation.md](Comparison-and-Recommendation.md) - Detailed comparison

## 🎯 Bottom Line

**For your 5TB migration with 10-minute downtime requirement:**

Choose **Option 5 (Cost-Optimized Hybrid with CDC)**

- ✅ Achieves 5-10 minute perceived downtime
- ✅ Costs <$100 (97% cheaper than enterprise)
- ✅ Low risk with phased validation
- ✅ Uses proven Python-based tools
- ✅ Realistic performance expectations

**Start here:** [05-Cost-Optimized-Hybrid.md](05-Cost-Optimized-Hybrid.md)

---

*Need help choosing? Read the [full comparison](Comparison-and-Recommendation.md)*
