---
name: bpr-tracker
description: Tracks Priority Intelligence Requirements (BPRs), quantitative IT telemetry signals, and Decision Point threshold distances in the C2 SQLite database.
---

# BPR Tracker Skill

Goal: Register Priority Intelligence Requirements (BPRs) anchored to LTV Node Points and log incoming quantitative signals to feed B2 intelligence and Decision Point evaluation.

## Instructions

1. **Register a BPR (scoped by `--loop_id`, default `top`):**
   ```bash
   python3 skills/bpr-tracker/scripts/manage_bpr.py --loop_id "top" --action add_bpr \
     --code "BPR-1" --domain "Platform Velocity" \
     --question "Does automated CI triage cut MTTR by >= 25%?" \
     --sensor "CI telemetry + OL reports" --node_point "Automated CI Gateway" \
     --metric "mttr_reduction_pct" --operator ">=" --threshold 25.0 --owner "B5"
   ```

2. **Log a Telemetry Signal:**
   ```bash
   python3 skills/bpr-tracker/scripts/manage_bpr.py --loop_id "top" --action log_signal \
     --code "BPR-1" --value 28.5 --unit "%" --summary "Pilot teams achieved 28.5% MTTR drop" --source "CI-Telemetry"
   ```

3. **List BPRs & Latest Signals:**
   ```bash
   python3 skills/bpr-tracker/scripts/manage_bpr.py --loop_id "top" --action get_bprs
   ```
   *(Pass `--all_loops` to inspect BPRs across all loops.)*

## Constraints
- Never edit `state/c2_state.db` manually; always use `manage_bpr.py`.
- BPR codes are **globally unique** across loops. For child loops, follow the naming convention `BPR-<LOOP>-<n>` (e.g., `BPR-SEC-1`, `BPR-DATA-1`); `manage_bpr.py` emits a warning if a child-loop BPR code omits its loop prefix.
- Link every BPR to an LTV `node_point_name` when applicable so B2 can correlate signals with the Cone of Uncertainty.
