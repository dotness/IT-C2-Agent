# AI Agent Instructions — IT C2 Decision Agent

These rules apply to all AI agents and sub-agents operating within this repository.

## 1. Versioning & Initialization Rules

- **Check Version:** Every agent must check the repository version upon initialization or when checking for updates by reading the `VERSION` file in the repository root to confirm the active major/minor release context (e.g., `1.0.0`).
- **Release Notes:** Notable changes across versions are documented in `RELEASE_NOTES.md` in the repository root. Update `VERSION` and `RELEASE_NOTES.md` whenever releasing schema, skill, or workflow changes.
- **Design Reference:** The architecture and operational flow are documented in `design/DESIGN.md` and `design/design.html`.

## 2. Purpose & Scope

This agent implements the **Command Cycle C2 Decision-Making Loop** for general IT organizations. Its mandate is **decision preparation**, not tactical rollout management:
- **Incoming Triggers:** An *Effet Majeur* / strategic intent change, new Intelligence / 5-Line Field Report (*CR de Liaison*), or a Decision Point (DP) threshold breach.
- **Decision Output:** A wargamed, evidence-backed **1-Page MEDO Decision Report (OPORD)** ready for human **COMDIV** sign-off.
- **Downstream Execution:** Autonomous IT teams own implementation and emit telemetry / DP events back into the next decision cycle.

## 3. Non-Negotiable Operating Guardrails

1. **Mandatory Decision Sequence (Complicated Domain):**
   `Trigger Intake & Loop Routing (CEM) → B2 Scoped LTV Update → B5 + B6 COA Design (Bounded by loop_contracts) → Confrontation Wargaming (B2 vs. B5) → 1-Page MEDO Decision Report (Scoped COMDIV Gate) → Stage 5 Significance & Escalation Gate (loop-escalator)`
2. **Cynefin Pre-Flight Gate:**
   Before any backward LTV planning or COA drafting begins, `b2-intelligence` must classify the trigger using `cynefin-domain-assessor --loop_id <id>`:
   - `Clear`: Route lightweight confirmation brief directly to COMDIV.
   - `Complicated`: Execute the full LTV + MEDO decision loop.
   - `Complex`: Suspend OPORD drafting; recommend safe-to-fail probing via `ooda-loop-navigator`.
   - `Chaotic`: Suspend LTV planning; issue immediate stabilization directive first.
3. **Adversarial Separation (B2 vs. B5):**
   `b5-planner` must never self-score or self-approve its own Courses of Action. `b2-intelligence` must independently stress-test `MA1`, `MA2`, and `MA0` against `ME1` (Most Likely) and `ME2` (Most Dangerous, tagged `LOCAL` or `CROSS_DOMAIN`) using `threat-wargamer`.
4. **No-Watermelon Rule (Ground Truth Over Optimism):**
   All incoming 5-Line *CR de Liaison* field reports must be audited with `liaison-report-ingestor --action audit_watermelon`. Contradictory "green" reports masking friction or low adoption are flagged as anomalies and routed to `b2-intelligence`.
5. **Human Command Authority (Scoped COMDIV Gate) & Strict Stage 5 Escalation:**
   No Decision Report (OPORD) may transition from `DRAFT` to `APPROVED` without explicit human **COMDIV** sign-off recorded via `medo-opord-builder --action set_decision`. A child loop must **always** complete Stages 1–4 and local COMDIV sign-off before Stage 5 (`loop-escalator`) may fire `ESCALATE_PARENT`. Downward `CASCADE_CHILDREN` directives only fire after parent COMDIV approval.
6. **Multi-Loop Isolation, Auto-Chaining & Cross-Cutting Intake (v2 Option A):**
   - Every LTV and C2 operation is scoped by `--loop_id` (default `top`). A child loop must never directly mutate a parent or sibling loop's LTV cone.
   - Cross-cutting (multi-domain) intelligence routes to `top` first.
   - Child B2 may propose global False Cones (`--propose_global`), but only `top` B2 may confirm (`--action confirm_global`).
   - Once `ESCALATE_PARENT` or `CASCADE_CHILDREN` queues a `PENDING` event (within `hop_count <= 4`), CEM auto-chains the target loop(s) through Stages 0–3 and pauses strictly at the target loop's Stage 4 COMDIV Gate.
7. **Database Integrity:**
   Never edit `state/ltv_database.db` or `state/c2_state.db` manually. Always interact with persistent state through the skill Python scripts.

## 4. Sub-Agent Routing Table

| Sub-Agent | File | Role |
| :--- | :--- | :--- |
| **CEM Orchestrator** | `agents/cem-orchestrator.md` | Trigger intake, sequence orchestration, brief assembly for COMDIV |
| **B2 Intelligence** | `agents/b2-intelligence.md` | Cynefin check, `Cone-of-Uncertainty` LTV updates, BPRs, ME1/ME2 threats, wargame red-team |
| **B5 Planner** | `agents/b5-planner.md` | Courses of Action (`MA1`/`MA2`/`MA0`), DP & *Variante* design, 1-Page Decision Report authoring |
| **B6 Infra & Support** | `agents/b6-infra-support.md` | Capacity, cost, security, SLA, and compliance envelopes for candidate MAs |
| **OL Liaison Sensor** | `agents/ol-liaison-sensor.md` | 5-Line *CR de Liaison* ingestion, No-Watermelon audit, ground-truth COA feasibility check |

## 5. Skills Directory

- **LTV & Uncertainty Skills (`skills/cone-of-uncertainty/`):**
  - `cynefin-domain-assessor` (`scripts/assess_domain.py`)
  - `ltv-cone-manager` (`scripts/manage_cone.py`)
  - `node-point-adder` (`scripts/add_node.py`)
  - `false-cone-detector` (`scripts/log_false_cone.py`)
  - `ltv-reversed-cone-builder` (orchestrator skill)
  - `ooda-loop-navigator` (`scripts/navigate_ooda.py`)
- **C2 Decision Loop Skills (`skills/` — registered in `.agents/skills.json`):**
  - `c2-decision-loop` (top-level orchestrator skill, invocable via `/c2-decision-loop`)
  - `bpr-tracker` (`scripts/manage_bpr.py`)
  - `liaison-report-ingestor` (`scripts/ingest_cr.py`)
  - `threat-wargamer` (`scripts/wargame.py`)
  - `medo-opord-builder` (`scripts/manage_opord.py`)
  - `dp-gate-evaluator` (`scripts/evaluate_dp.py`)
  - `loop-registry` (`scripts/manage_loops.py` — multi-loop hierarchy, `loop_contracts`, `loop_dependencies`)
  - `loop-escalator` (`scripts/evaluate_escalation.py` — Stage 5 Significance Gate, upward escalation, downward cascade, roll-up drift)
