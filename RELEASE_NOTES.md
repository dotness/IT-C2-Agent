# Release Notes

All notable changes to this project will be documented in this file.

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
