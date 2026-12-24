---
name: loop-registry
description: Manages the hierarchical multi-loop C2 registry (loops, parent-child contracts, and cross-loop dependency rules) in state/c2_state.db with app-level validation against state/ltv_database.db.
---

# Loop Registry Skill (`loop-registry`)

Goal: Register domain-specific C2 decision loops (e.g., `top`, `sec-compliance`, `data-apps`), persist active top-down `loop_contracts`, and bind bottom-up `loop_dependencies` with explicit significance rules.

## Commands

1. **Register a Loop:**
   ```bash
   python skills/loop-registry/scripts/manage_loops.py --action add_loop \
     --loop_id "sec-compliance" --name "Security & Regulatory Compliance" \
     --parent "top" --domain "SECURITY" --comdiv_role "CISO"
   ```
2. **Set Active Top-Down Contract (Parent → Child):**
   ```bash
   python skills/loop-registry/scripts/manage_loops.py --action set_contract \
     --parent_loop_id "top" --child_loop_id "sec-compliance" \
     --source_opord "OPORD-TOP-01" \
     --effet_majeur "Maintain EU audit readiness for Q3 platform launch" \
     --constraints '{"max_slip_days": 14, "budget_cap": "$500k"}'
   ```
3. **Link Bottom-Up Significance Dependency (or `ROLLUP` Rule):**
   ```bash
   python3 skills/loop-registry/scripts/manage_loops.py --action link_dependency \
     --child_loop_id "sec-compliance" --parent_loop_id "top" \
     --link_type "NODE_POINT" --child_ref "NP-SEC-Audit-Cert" --parent_ref "NP-TOP-EU-Launch-Q3" \
     --rule '{"max_slip_days": 14, "on_status": ["SLIPPED", "RETIRED"]}' --severity "HIGH"

   # Per-parent cumulative ROLLUP rule (supports node_slip_days, node_status_count, bpr_value)
   python3 skills/loop-registry/scripts/manage_loops.py --action link_dependency \
     --child_loop_id "sec-compliance" --parent_loop_id "top" \
     --link_type "ROLLUP" --child_ref "BPR:BPR-SEC-BUDGET-OVERRUN" --parent_ref "ROLLUP-BUDGET-OVERRUN" \
     --rule '{"source": "bpr_value", "aggregate": "sum", "operator": ">", "threshold": 10.0}' --severity "HIGH"
   ```
4. **Inspect Hierarchy, Contracts & Dependencies:**
   ```bash
   python skills/loop-registry/scripts/manage_loops.py --action get_tree
   python skills/loop-registry/scripts/manage_loops.py --action get_contracts --child_loop_id "sec-compliance"
   ```

## Constraints
- Never edit `state/c2_state.db` or `state/ltv_database.db` manually.
- App-level validation checks that referenced loops exist and (when present) referenced `NODE_POINT`s and `BPR_METRIC`s exist in their respective databases.
