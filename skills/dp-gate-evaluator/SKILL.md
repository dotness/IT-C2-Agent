---
name: dp-gate-evaluator
description: Evaluates live BPR telemetry signals against active OPORD Decision Points (DP1 Pivot, DP2 Scale-Up, DP3 Stop/Kill) and logs triggered Variantes to initiate the next decision cycle.
---

# Decision Point (DP) Gate Evaluator Skill

Goal: Compare latest BPR signals against armed Decision Points (`DP1`, `DP2`, `DP3`) on active OPORDs, flag threshold breaches, and log executed *Variantes* to feed back into the next decision loop.

## Instructions

1. **Evaluate All Armed Decision Points (optionally scoped by `--loop_id`):**
   ```bash
   python3 skills/dp-gate-evaluator/scripts/evaluate_dp.py --action evaluate_all [--loop_id "top"]
   ```

2. **Record a Triggered Decision Point Event:**
   ```bash
   python3 skills/dp-gate-evaluator/scripts/evaluate_dp.py --action trigger_dp \
     --opord "OPORD-2026-01" --dp_code "DP1" --observed 68.0 \
     --notes "Triage accuracy dropped below 75% floor; initiating pivot decision cycle"
   ```

3. **Record Variante Execution / Next Cycle Outcome:**
   ```bash
   python3 skills/dp-gate-evaluator/scripts/evaluate_dp.py --action record_variante_action \
     --event_id 1 --variante_executed "Variante A activated: human-in-the-loop mode & re-calibration"
   ```

## Constraints
- Any triggered `DP1`, `DP2`, or `DP3` must be routed through `cem-orchestrator` to start the next B2 → B5+B6 → Wargaming → Decision Report cycle.
