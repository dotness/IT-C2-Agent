---
name: c2-decision-loop
description: >-
  Orchestrates the end-to-end IT C2 Decision-Making Loop (Trigger Intake -> B2 LTV Update -> B5+B6 COAs -> B2 vs. B5 Wargaming -> 1-Page MEDO Decision Report for COMDIV sign-off). Use this skill whenever an Effet Majeur changes, new IT intelligence or a 5-Line field report arrives, or a Decision Point (DP) triggers.
---

# IT C2 Decision Loop Orchestrator Skill (`/c2-decision-loop`)

Goal: Execute the complete **Command Cycle C2 Decision-Making Loop** for an incoming IT trigger and produce a wargamed, evidence-backed **1-Page MEDO Decision Report (OPORD)** ready for human **COMDIV** sign-off.

## Prerequisites
1. Read `VERSION` and `AGENTS.md` to confirm active guardrails.
2. Follow the sub-agent roles defined in `agents/` (`cem-orchestrator.md`, `b2-intelligence.md`, `b5-planner.md`, `b6-infra-support.md`, `ol-liaison-sensor.md`).

## Step-by-Step Execution Procedure

### Stage 0 — Trigger Intake & Ground-Truth Audit (`CEM` + `OL`)
1. Identify the trigger type: `EFFET_MAJEUR`, `INTELLIGENCE`, or `DP_TRIGGER`.
2. If a 5-Line field report (*CR de Liaison*) is provided, ingest it via `skills/liaison-report-ingestor/scripts/ingest_cr.py --action submit_cr` and immediately run `--action audit_watermelon`. Escalate any detected Watermelon anomaly to B2.
3. If quantitative telemetry is provided, log it via `skills/bpr-tracker/scripts/manage_bpr.py --action log_signal` (registering the BPR first with `--action add_bpr` if new).
4. If evaluating active OPORDs, run `skills/dp-gate-evaluator/scripts/evaluate_dp.py --action evaluate_all`.

### Stage 1 — B2 Intelligence & Cone-of-Uncertainty LTV Update (`B2`)
1. **Cynefin Pre-Flight Gate (Mandatory):** Classify the trigger using `skills/cone-of-uncertainty/cynefin-domain-assessor/scripts/assess_domain.py --action log_assessment`.
   - `Clear`: Skip full wargaming; prepare a lightweight confirmation brief for COMDIV.
   - `Complex`: Suspend OPORD drafting; recommend safe-to-fail probing via `skills/cone-of-uncertainty/ooda-loop-navigator/scripts/navigate_ooda.py`.
   - `Chaotic`: Suspend LTV planning; issue an immediate stabilization directive first.
   - `Complicated`: Continue to Step 2.
2. **Update LTV Model:** Use the `Cone-of-Uncertainty` skills (`manage_cone.py`, `add_node.py`, `log_false_cone.py`, and optionally `ltv-reversed-cone-builder`) to update `AS-IS`/`TO-BE`, aligned/eliminated paths, Node Points, and False Cones.
3. **Define Threats:** Record **ME1** (Most Likely) and **ME2** (Most Dangerous) threats via `skills/threat-wargamer/scripts/wargame.py --action define_threat`.

### Stage 2 — B5 + B6 Course of Action Formulation (`B5` + `B6` + `OL`)
1. Read current LTV vision, Node Points, and False Cones (never re-propose a logged False Cone).
2. Draft 2–3 distinct Courses of Action (`MA1` Recommended, `MA2` Alternative, `MA0` Status Quo) via `skills/threat-wargamer/scripts/wargame.py --action add_coa`, incorporating B6 capacity, cost, security, and compliance envelopes and an OL ground-truth feasibility check.
3. Create the draft OPORD (`manage_opord.py --action create_opord`), attach B6 governance posture (`--action update_b6_posture`), and attach quantitative `DP1` (Go/Pivot), `DP2` (Scale-Up), and `DP3` (Stop/Kill) triggers (`--action attach_dp`).

### Stage 3 — Adversarial Confrontation Wargaming (`B2` vs. `B5`)
1. Independently stress-test every candidate MA (`MA1`, `MA2`, `MA0`) against both `ME1` and `ME2` using `skills/threat-wargamer/scripts/wargame.py --action score_confrontation` (`--scored_by "b2-intelligence"`).
2. Review the full confrontation matrix via `--action get_matrix`.

### Stage 4 — 1-Page MEDO Decision Report & COMDIV Gate (`CEM` + `B5` → Human `COMDIV`)
1. Render the concise 1-Page MEDO Decision Report via `skills/medo-opord-builder/scripts/manage_opord.py --action render_opord`.
2. Present the Decision Report to the human **COMDIV** and stop for explicit sign-off (`APPROVED`, `REWORK`, or `REJECTED`).
3. Once COMDIV responds, record the verdict via `manage_opord.py --action set_decision`.

## Constraints
- Never self-approve an OPORD (`set_decision --decision APPROVED` requires explicit human COMDIV confirmation and completed B2 wargaming scores).
- Never modify `ltv_database.db` or `state/c2_state.db` manually.
