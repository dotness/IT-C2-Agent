---
name: medo-opord-builder
description: Builds, versions, validates, and renders 1-Page MEDO Decision Reports (OPORDs) with embedded Decision Points, Variantes, B6 governance posture, and COMDIV sign-off state.
---

# MEDO OPORD Builder Skill

Goal: Assemble and render concise 1-Page MEDO Decision Reports (OPORDs) from persisted B2 intelligence, B5+B6 Courses of Action, B2 vs. B5 wargaming scores, and Decision Point triggers.

## Instructions

1. **Create or Update Draft OPORD (B5 — scoped by `--loop_id`, default `top`):**
   Supports `--trigger_type` values `EFFET_MAJEUR`, `INTELLIGENCE`, `DP_TRIGGER`, `CHILD_ESCALATION`, and `PARENT_DIRECTIVE`, plus optional `--parent_opord` and `--parent_impact`:
   ```bash
   python3 skills/medo-opord-builder/scripts/manage_opord.py --loop_id "top" --action create_opord \
     --opord "OPORD-2026-01" --title "Enterprise CI Triage Automation" \
     --trigger_type "EFFET_MAJEUR" --trigger_summary "Executive mandate to cut release latency" \
     --comdiv_role "VP Platform Engineering" --node_points "Automated CI Gateway" \
     --baseline "40% of senior engineers spent on manual flaky-test triage" \
     --cynefin "Complicated" --cone_index "Moderate Variance (Converging)" \
     --mission "Deploy automated failure triage in primary CI pipeline" \
     --effet_majeur "Make automated root-cause attribution faster and more trusted than manual triage" \
     --parent_impact "Within contracted envelope"
   ```

2. **Attach B6 Governance Posture (B6):**
   ```bash
   python3 skills/medo-opord-builder/scripts/manage_opord.py --action update_b6_posture \
     --opord "OPORD-2026-01" \
     --b6_posture "Hardened internal Kubernetes runners; P95 < 2.5s; RBAC on CI logs; zero external egress"
   ```

3. **Attach Decision Points & Variantes (B5 + B2):**
   ```bash
   python3 skills/medo-opord-builder/scripts/manage_opord.py --action attach_dp \
     --opord "OPORD-2026-01" --dp_code "DP1" --dp_name "Go / Pivot" \
     --bpr "BPR-1" --metric "triage_accuracy_pct" --operator "<" --threshold 75.0 \
     --variante "Activate Variante A: Switch to human-in-the-loop summaries and re-calibrate"
   ```

4. **Render 1-Page Decision Report:**
   ```bash
   python3 skills/medo-opord-builder/scripts/manage_opord.py --action render_opord \
     --opord "OPORD-2026-01" --output "state/OPORD-2026-01.md"
   ```

5. **Record Human COMDIV Verdict (or Transition Status to `SUPERSEDED` / `REWORK_REQUIRED`):**
   ```bash
   python3 skills/medo-opord-builder/scripts/manage_opord.py --action set_decision \
     --opord "OPORD-2026-01" --decision "APPROVED" --selected_ma "MA1" \
     --directives "Enforce strict RBAC on CI artifacts before broad rollout."
   python3 skills/medo-opord-builder/scripts/manage_opord.py --action set_status \
     --opord "OPORD-2026-01" --status "SUPERSEDED"
   ```

## Constraints
- An OPORD cannot be marked `APPROVED` unless `b2-intelligence` has recorded wargaming scores for the selected MA in `wargame_scores` (unless `cynefin_domain` is `Clear`).
- Never record `APPROVED` without explicit human COMDIV confirmation.
