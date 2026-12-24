---
name: false-cone-detector
description: Detects "false cones" of disinformation or technological hype in the AI ecosystem, and logs rejected trends to the SQLite database.
---

# False Cone Detector Skill

Goal: Recognize, filter, and persistently log false cones (technological hype) in the database to protect the Long Term Vision model.

## Instructions

1. **Identification of a Potential False Cone**:
   - Read the vision and paths (using `manage_cone.py`). Compare the new trend with the target goal (TO-BE).
   - Conduct cross-analysis of the trend to detect an "information bubble".

2. **Logging & Governed Global Promotion (`state/ltv_database.db`, scoped by `--loop_id`):**
   - Log locally (or propose global visibility from a child loop with `--propose_global`):
     `python3 skills/cone-of-uncertainty/false-cone-detector/scripts/log_false_cone.py --loop_id "<id>" --action log_cone --name "<trend name>" --reason "<reason>" [--propose_global]`
   - Confirm global promotion (**only `top` B2** is permitted):
     `python3 skills/cone-of-uncertainty/false-cone-detector/scripts/log_false_cone.py --loop_id "top" --action confirm_global --name "<trend name>"`

3. **Review of Rejected Paths:**
   - Returns local False Cones plus all `CONFIRMED` global False Cones:
     `python3 skills/cone-of-uncertainty/false-cone-detector/scripts/log_false_cone.py --loop_id "<id>" --action get_cones` (use `--proposed_only` on `top` to review pending proposals).

## Constraints
- The assessment must be based on objective verification and data fusion.
- Every rejected trend must have a specific reason for rejection.
