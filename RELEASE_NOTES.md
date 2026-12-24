# Release Notes

All notable changes to this project will be documented in this file.

## [2.0.0] - 2026-12-22

### Added
- **Option A Hierarchical Multi-Loop Architecture** (`design/DESIGN_v2.md` and interactive simulator `design/design_v2.html`): supports nested C2 loops (e.g., `sec-compliance`, `data-apps` rolling up into `top`) scoped by `--loop_id` inside modular shared SQLite stores (`state/ltv_database.db` and `state/c2_state.db`).
- **`loop-registry` skill (`skills/loop-registry/scripts/manage_loops.py`):** registers loop hierarchies (`loops`), persistent top-down parent constraints (`loop_contracts`), and bottom-up significance rules (`loop_dependencies`) with app-level cross-DB referential validation.
- **`loop-escalator` skill (`skills/loop-escalator/scripts/evaluate_escalation.py`):** implements the **Stage 5 Significance & Escalation Gate** (`ABSORB_LOCAL`, `ESCALATE_PARENT`, `CASCADE_CHILDREN`, and `evaluate_rollup` for cumulative sibling drift) with Strict Stage 5 enforcement (requires local COMDIV sign-off), hop-cap anti-oscillation (`hop_count <= 4`), and automatic superseding of overridden child OPORDs (`SUPERSEDED` / `REWORK_REQUIRED`).
- **Migration utility (`scripts/migrate_v1_to_v2.py`):** zero-downtime migration from `v1.0.0` single-loop DBs to `v2.0.0` Option A (`loop_id = 'top'`).
- **v2 Multi-Loop E2E Test Suite (`tests/test_e2e_v2_multiloop.py`):** covers local absorption, bottom-up escalation + sibling cascade, governed global False Cones, cumulative roll-up drift, negative guardrails, and migration.

### Changed
- Consolidated all LTV Cone-of-Uncertainty state (including `cynefin_assessments` and `ooda_loops`) into `state/ltv_database.db` with `--loop_id` scoping (default `top` for backward compatibility).
- Extended `node-point-adder` (`add_node.py`) with `baseline_date`, `current_target_date`, `status` (`ACTIVE|ACHIEVED|AT_RISK|SLIPPED|RETIRED`), deterministic slip-day computation, and `update_node` / `retire_node` actions.
- Extended `false-cone-detector` (`log_false_cone.py`) with governed global promotion (`global_status`: `LOCAL|PROPOSED|CONFIRMED`; children propose, only `top` B2 confirms).
- Updated `bpr-tracker`, `liaison-report-ingestor`, `threat-wargamer` (`--blast_radius LOCAL|CROSS_DOMAIN`), `medo-opord-builder` (`CHILD_ESCALATION`/`PARENT_DIRECTIVE`, `parent_opord_code`, `parent_contract_impact`, `set_status`), and `dp-gate-evaluator` for multi-loop operation.
- Updated `AGENTS.md`, `agents/*.md`, and `skills/c2-decision-loop/SKILL.md` with Stage 5, cross-cutting intake routing to `top`, and auto-chaining to the next human COMDIV Gate.

## [1.0.0] - 2026-12-19

### Added
- Initial release of the **IT C2 Decision Agent** implementing the **Command Cycle C2 Decision-Making Loop** (MEDO + LTV) for general IT organizations.
- Introduced `VERSION` file and `AGENTS.md` root charter defining IDE/agent-agnostic guardrails, sub-agent routing, and database integrity rules.
- Added design documentation in `design/DESIGN.md` and an interactive, self-contained HTML architecture viewer in `design/design.html`.
- Created five declarative sub-agent definitions in `agents/`: `cem-orchestrator.md`, `b2-intelligence.md`, `b5-planner.md`, `b6-infra-support.md`, and `ol-liaison-sensor.md`.
- Integrated all six LTV & uncertainty skills from `Cone-of-Uncertainty` (v2.1.0) under `skills/cone-of-uncertainty/` (`cynefin-domain-assessor`, `ltv-cone-manager`, `node-point-adder`, `false-cone-detector`, `ltv-reversed-cone-builder`, `ooda-loop-navigator`).
- Implemented five SQLite-backed C2 decision skills (`SKILL.md` + zero-dependency Python CLI scripts) under `skills/`:
  - `bpr-tracker` (`manage_bpr.py`)
  - `liaison-report-ingestor` (`ingest_cr.py` with automated No-Watermelon contradiction audit)
  - `threat-wargamer` (`wargame.py` for ME1/ME2 threat modeling and B2 vs. B5 confrontation)
  - `medo-opord-builder` (`manage_opord.py` for 1-Page MEDO Decision Reports and COMDIV sign-off gate)
  - `dp-gate-evaluator` (`evaluate_dp.py` for quantitative DP1/DP2/DP3 threshold evaluation and *Variante* tracking)
- Added top-level orchestrator skill `skills/c2-decision-loop/SKILL.md` and `.agents/skills.json` for automatic workspace `/skill` discovery (`/c2-decision-loop`).
- Added standardized Markdown templates (`templates/cr-liaison-template.md`, `templates/decision-report-template.md`), an isolated end-to-end test suite (`tests/test_e2e_decision_loop.py`), `README.md`, and MIT `LICENSE`.
