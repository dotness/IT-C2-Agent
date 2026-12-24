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

### Stage 0 — Trigger Intake, Loop Routing & Ground-Truth Audit (`CEM` + `OL`)
1. Resolve the target `--loop_id` via `skills/loop-registry/scripts/manage_loops.py --action get_tree` (default: `top`). Cross-cutting multi-domain intelligence routes directly to `top` first.
2. Identify the trigger type: `EFFET_MAJEUR`, `INTELLIGENCE`, `DP_TRIGGER`, `CHILD_ESCALATION`, or `PARENT_DIRECTIVE`. If consuming a queued escalation/directive, dequeue it via `evaluate_escalation.py --action consume_event`.
3. If a 5-Line field report (*CR de Liaison*) is provided, ingest it via `skills/liaison-report-ingestor/scripts/ingest_cr.py --loop_id <id> --action submit_cr` and immediately run `--action audit_watermelon`. Escalate any detected Watermelon anomaly to B2.
4. If quantitative telemetry is provided, log it via `skills/bpr-tracker/scripts/manage_bpr.py --loop_id <id> --action log_signal` (registering the BPR first with `--action add_bpr` if new).
5. If evaluating active OPORDs, run `skills/dp-gate-evaluator/scripts/evaluate_dp.py --loop_id <id> --action evaluate_all`.

### Stage 1 — B2 Intelligence & Scoped Cone-of-Uncertainty LTV Update (`B2`)
1. **Cynefin Pre-Flight Gate (Mandatory):** Classify the trigger using `skills/cone-of-uncertainty/cynefin-domain-assessor/scripts/assess_domain.py --loop_id <id> --action log_assessment`.
   - `Clear`: Skip full wargaming; prepare a lightweight confirmation brief for COMDIV.
   - `Complex`: Suspend OPORD drafting; recommend safe-to-fail probing via `skills/cone-of-uncertainty/ooda-loop-navigator/scripts/navigate_ooda.py --loop_id <id>`.
   - `Chaotic`: Suspend LTV planning; issue an immediate stabilization directive first.
   - `Complicated`: Continue to Step 2.
2. **Update Scoped LTV Model:** Use the `Cone-of-Uncertainty` skills (`manage_cone.py`, `add_node.py` with `baseline_date`/`current_target_date`/`status`, `log_false_cone.py` with `--propose_global` / `confirm_global`, and optionally `ltv-reversed-cone-builder`) scoped by `--loop_id`. When responding to a `PARENT_DIRECTIVE` cascade, **re-baseline** any previously breached child Node Point (`add_node.py --action update_node` with updated `baseline_date` and `status`) as Step 1 of this stage.
3. **Define Threats:** Record **ME1** and **ME2** via `skills/threat-wargamer/scripts/wargame.py --action define_threat` with `--blast_radius` (`LOCAL` or `CROSS_DOMAIN`).

### Stage 2 — B5 + B6 Course of Action Formulation (`B5` + `B6` + `OL`)
1. Read current LTV vision, Node Points, False Cones (including `CONFIRMED` global False Cones), and active `loop_contracts` (`manage_loops.py --action get_contracts --child_loop_id <id>`).
2. Draft 2–3 distinct Courses of Action (`MA1`, `MA2`, `MA0`) via `wargame.py --action add_coa`, bounded by parent `loop_contracts`, B6 envelopes, and OL ground-truth feasibility checks.
3. Create the draft OPORD (`manage_opord.py --loop_id <id> --action create_opord`), attach B6 governance posture (`--action update_b6_posture`), and attach quantitative `DP1`, `DP2`, `DP3` triggers (`--action attach_dp`).

### Stage 3 — Adversarial Confrontation Wargaming (`B2` vs. `B5`)
1. Independently stress-test every candidate MA (`MA1`, `MA2`, `MA0`) against both `ME1` and `ME2` using `wargame.py --action score_confrontation` (`--scored_by "b2-intelligence"`).
2. Review the full confrontation matrix via `--action get_matrix`.

### Stage 4 — 1-Page MEDO Decision Report & Scoped COMDIV Gate (`CEM` + `B5` → Human `COMDIV`)
1. Render the concise 1-Page MEDO Decision Report via `manage_opord.py --action render_opord`.
2. Present the Decision Report to the loop's human **COMDIV** and stop for explicit sign-off (`APPROVED`, `REWORK`, or `REJECTED`).
3. Once COMDIV responds, record the verdict via `manage_opord.py --action set_decision`.

### Stage 5 — Significance & Escalation Gate (`CEM` via `loop-escalator`)
1. **Strict Post-Stage-4 Rule:** Only run after local COMDIV sign-off is recorded.
2. **For Child Loops:** Run `skills/loop-escalator/scripts/evaluate_escalation.py --action evaluate_loop --loop_id <id> --opord <opord>`.
   - `ABSORB_LOCAL`: Cycle closes inside the child loop; parent and siblings are untouched.
   - `ESCALATE_PARENT`: Queues `UPWARD_ESCALATION` to `parent_loop_id` and **auto-chains** the parent loop through Stages 0 → 3, pausing at the parent Stage 4 COMDIV Gate.
3. **For Parent Loops:** When an `APPROVED` parent OPORD changes child contracts, run `evaluate_escalation.py --action emit_directive` for each affected child loop (updating `loop_contracts`, superseding stale child OPORDs, and auto-chaining affected child loops through Stages 0 → 3 up to each child's Stage 4 COMDIV Gate). Optionally run `--action evaluate_rollup` to detect cumulative sibling drift.

## Constraints
- Never self-approve an OPORD (`set_decision --decision APPROVED` requires explicit human COMDIV confirmation and completed B2 wargaming scores).
- Never modify `state/ltv_database.db` or `state/c2_state.db` manually.
