---
name: ltv-cone-manager
description: Creates and updates the Cone of Uncertainty model for Long Term Vision (LTV) of IT systems, saving to an SQLite database. Use this skill when the user asks to build, update, or read the LTV model.
---

# LTV Cone Manager Skill

Goal: Create, read, and update the multi-loop Cone of Uncertainty model to support Long Term Vision (LTV) planning for IT systems. State is persistently stored in `state/ltv_database.db` and scoped by `--loop_id` (default: `top`).

## Instructions

1. **Initialization / Reading State**:
   - Always scope reads and writes with `--loop_id <id>` (default `top`):
   - `python3 skills/cone-of-uncertainty/ltv-cone-manager/scripts/manage_cone.py --loop_id "<id>" --action get_vision`

2. **Setting or Updating the Vision**:
   - `python3 skills/cone-of-uncertainty/ltv-cone-manager/scripts/manage_cone.py --loop_id "<id>" --action set_vision --as_is "<as-is>" --to_be "<to-be>"`

3. **Creating & Updating Paths**:
   - Add: `python3 skills/cone-of-uncertainty/ltv-cone-manager/scripts/manage_cone.py --loop_id "<id>" --action add_path --name "<name>" --description "<description>" --status "hypothetical"`
   - Re-classify: `python3 skills/cone-of-uncertainty/ltv-cone-manager/scripts/manage_cone.py --loop_id "<id>" --action update_path_status --name "<name>" --status "aligned|eliminated"`
   - List: `--action get_all_paths` (add `--all_loops` to view across all loops).

4. **Correction against the AI Ecosystem**:
   - Use statuses to reflect the real direction of the market. Paths can have arbitrary JSON metadata assigned (using the `--metadata '{"key": "value"}'` argument).

5. **Visualization / Representation**:
   - After any modifications, always generate a summary (or Mermaid.js diagram) for the user based on the data read from the script (`--action get_all_paths`).

## Constraints
- Do not modify the database manually; always use the provided Python script.
- Ensure that the JSON structure in the metadata (if added) is valid.
