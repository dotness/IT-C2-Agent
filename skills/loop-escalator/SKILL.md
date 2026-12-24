---
name: loop-escalator
description: Evaluates Stage 5 Significance Gates after local COMDIV sign-off, queues bottom-up ESCALATE_PARENT briefs, emits top-down CASCADE_CHILDREN directives, and checks cumulative sibling roll-up drift.
---

# Loop Escalator Skill (`loop-escalator`)

Goal: Enforce signal-to-noise discipline across nested C2 loops. Routine local decisions are absorbed (`ABSORB_LOCAL`), while material contract breaches escalate bottom-up (`ESCALATE_PARENT`) and signed parent OPORDs cascade updated constraints downward (`CASCADE_CHILDREN`).

## Non-Negotiable Guardrails
- **Strict Stage 5 Only:** `evaluate_loop` refuses to run unless the child OPORD has received a final local COMDIV verdict (`APPROVED` or `REJECTED`; `PENDING` and `REWORK` are blocked). A `REJECTED` OPORD is still evaluated on contract data because rejection does not remove an underlying breach.
- **No Unapproved Cascades:** `emit_directive` refuses to fire unless the parent OPORD is `APPROVED` (`status = 'ACTIVE'`).
- **Auto-Derived Chain & Anti-Oscillation:** Pass `--from_event <id>` (a `CONSUMED` event) on chained `evaluate_loop` / `emit_directive` calls to automatically inherit `correlation_id` and `hop_count = prev.hop_count + 1` (hard cap `hop_count <= 4`).
- **Cascade Acknowledgement & Child Re-Baseline:** `emit_directive` records a state-signature acknowledgement in `dependency_acks` for the child's currently breached `NODE_POINT`/`BPR_METRIC` dependencies so unchanged state does not immediately re-escalate. As Step 1 of its cascaded cycle, the child loop must re-baseline its Node Point via `add_node.py --action update_node`.

## Commands

1. **Evaluate Child Loop at Stage 5 (`ABSORB_LOCAL` vs `ESCALATE_PARENT`):**
   ```bash
   python3 skills/loop-escalator/scripts/evaluate_escalation.py --action evaluate_loop \
     --loop_id "sec-compliance" --opord "OPORD-SEC-01" [--correlation_id "CORR-2027-042" | --from_event 3]
   ```
2. **Emit Top-Down Directive After Parent COMDIV Sign-Off (`CASCADE_CHILDREN`):**
   ```bash
   python3 skills/loop-escalator/scripts/evaluate_escalation.py --action emit_directive \
     --loop_id "top" --opord "OPORD-TOP-09" --child_loop_id "data-apps" \
     --effet_majeur "Eliminate cross-region PII replication; align on Federated Regional Queries" \
     --constraints '{"max_slip_days": 14, "residency": "EU-REGIONAL"}' \
     --summary "Top MA2 approved: pivot Data & Apps to Federated Regional Queries" \
     --from_event 2
   ```
3. **Check Cumulative Sibling Drift (`evaluate_rollup` — configured `ROLLUP` rules or slip fallback):**
   ```bash
   python3 skills/loop-escalator/scripts/evaluate_escalation.py --action evaluate_rollup \
     --parent_loop_id "top"
   ```
4. **Inspect & Consume Queued Events (for Auto-Chaining Stages 0 → 3):**
   ```bash
   python3 skills/loop-escalator/scripts/evaluate_escalation.py --action get_pending --loop_id "top"
   python3 skills/loop-escalator/scripts/evaluate_escalation.py --action consume_event --event_id 2
   ```
