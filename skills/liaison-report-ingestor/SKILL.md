---
name: liaison-report-ingestor
description: Ingests 5-Line CR de Liaison field reports from IT teams and enforces the No-Watermelon Rule via automated contradiction audits.
---

# Liaison Report Ingestor Skill

Goal: Capture unvarnished 5-Line field reports (*CR de Liaison*) from autonomous IT teams and automatically detect "watermelon" reporting (`GREEN` status masking low adoption, negative velocity, or severe blockers).

## Instructions

1. **Submit a 5-Line Field Report (scoped by `--loop_id`, default `top`):**
   ```bash
   python3 skills/liaison-report-ingestor/scripts/ingest_cr.py --loop_id "top" --action submit_cr \
     --team "Platform-Core" --opord "OPORD-2026-01" \
     --adoption "42/120 active users (35%)" --adoption_pct 35 \
     --velocity "PR review latency cut by 18%" \
     --blocker "SSO token refresh timeout on staging clusters" --blocker_severity "HIGH" \
     --shadow_it "2 squads using unmanaged local scripts" \
     --rag "AMBER" --justification "Adoption growing but staging auth blocker slows rollout"
   ```

2. **Audit for No-Watermelon Anomalies:**
   ```bash
   python3 skills/liaison-report-ingestor/scripts/ingest_cr.py --loop_id "top" --action audit_watermelon
   ```
   *(Pass `--all_loops` to audit across all loops.)*

3. **Retrieve Field Reports:**
   ```bash
   python3 skills/liaison-report-ingestor/scripts/ingest_cr.py --action get_crs --opord "OPORD-2026-01"
   ```

## Constraints
- Any `GREEN` report with `adoption_pct < 25`, `blocker_severity` of `HIGH`/`CRITICAL`, or negative velocity indicators is automatically flagged as a **Watermelon Anomaly** and must be escalated to `b2-intelligence`.
