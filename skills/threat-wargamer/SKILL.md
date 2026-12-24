---
name: threat-wargamer
description: Models ME1 (Most Likely) and ME2 (Most Dangerous) threats, registers B5 Courses of Action (MA1/MA2/MA0), and records adversarial B2 vs. B5 confrontation wargaming scores.
---

# Threat Wargamer Skill

Goal: Formalize threat hypotheses (ME1/ME2), register candidate Courses of Action (MA1/MA2/MA0) with B6 envelopes, and execute independent B2 vs. B5 confrontation wargaming prior to Decision Report assembly.

## Instructions

1. **Define Threats (B2 — tag `--blast_radius` as `LOCAL` or `CROSS_DOMAIN`):**
   ```bash
   python3 skills/threat-wargamer/scripts/wargame.py --action define_threat \
     --opord "OPORD-2026-01" --threat_type "ME1" \
     --title "Fragmented Team Adoption" \
     --description "Squads bypass new workflow due to latency and migration overhead." \
     --bpr "BPR-1" --severity "HIGH" --blast_radius "LOCAL"
   ```

2. **Add Courses of Action (B5 + B6):**
   ```bash
   python3 skills/threat-wargamer/scripts/wargame.py --action add_coa \
     --opord "OPORD-2026-01" --ma_code "MA1" \
     --title "Self-Hosted Platform Gateway" \
     --description "Deploy internal containerized gateway integrated with existing CI." \
     --impact "High: Cuts triage latency by 35% with full auditability" \
     --cost "Medium CAPEX, low recurring OPEX; fits current Kubernetes quota" \
     --complexity "Moderate (requires SSO & pipeline hook integration)"
   ```

3. **Score Confrontation Wargaming (B2 vs. B5):**
   ```bash
   python3 skills/threat-wargamer/scripts/wargame.py --action score_confrontation \
     --opord "OPORD-2026-01" --ma_code "MA1" --threat_type "ME2" \
     --resilience "STRONG" \
     --failure_modes "Misconfigured RBAC could expose build artifacts" \
     --mitigation "Enforce B6 least-privilege RBAC and automated policy checks" \
     --scored_by "b2-intelligence"
   ```

4. **View Scored Wargaming Matrix:**
   ```bash
   python3 skills/threat-wargamer/scripts/wargame.py --action get_matrix --opord "OPORD-2026-01"
   ```

## Constraints
- `b5-planner` registers COAs (`add_coa`); `b2-intelligence` owns threat definition (`define_threat`) and confrontation scoring (`score_confrontation`).
- Every active MA must be stress-tested against both `ME1` and `ME2`.
