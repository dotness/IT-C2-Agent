---
name: node-point-adder
description: Adds Node Points (milestones) to the LTV Cone of Uncertainty model in the SQLite database. Use this skill when the user asks to define critical stages.
---

# Node Point Adder Skill

Goal: Identify and add Node Points in the reversed cone of uncertainty model and save them to the SQLite database.

## Instructions

1. **Context Analysis**:
   - Use `python ../ltv-cone-manager/scripts/manage_cone.py --action get_vision` to check the current LTV model.
   - Receive information from the user about a new technology, legal requirement, or milestone.

2. **Adding, Updating, or Retiring a Node Point (`state/ltv_database.db`, scoped by `--loop_id`):**
   - Add (with contracted `--baseline_date` for slip tracking):
     `python3 skills/cone-of-uncertainty/node-point-adder/scripts/add_node.py --loop_id "<id>" --action add_node --name "<name>" --description "<description>" --timestamp "<stage>" --baseline_date "YYYY-MM-DD"`
   - Update forecast date or status (`ACTIVE`, `ACHIEVED`, `AT_RISK`, `SLIPPED`, `RETIRED`):
     `python3 skills/cone-of-uncertainty/node-point-adder/scripts/add_node.py --loop_id "<id>" --action update_node --name "<name>" --current_target_date "YYYY-MM-DD" --status "SLIPPED"`
   - Retire:
     `python3 skills/cone-of-uncertainty/node-point-adder/scripts/add_node.py --loop_id "<id>" --action retire_node --name "<name>"`

3. **Visualizing Node Points:**
   - List for loop (includes computed slip days):
     `python3 skills/cone-of-uncertainty/node-point-adder/scripts/add_node.py --loop_id "<id>" --action get_nodes` (or `--all_loops`).

## Constraints
- A node point must represent a critical gateway in the reversed cone model.
- Ensure the node name is unique.
