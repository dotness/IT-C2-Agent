<p align="center">
  <img src="assets/logo.svg" alt="IT C2 Decision Agent Logo" width="160" />
</p>

# IT C2 Decision Agent

A declarative, domain-agnostic **Command & Control (C2) Decision-Making Agent** for general IT organizations.

Defined through Markdown agent charters (`.md`), specialized sub-agents, and zero-dependency Python CLI skills backed by SQLite, the IT C2 Agent implements an event-driven **MEDO + Long Term Vision (LTV)** decision loop powered by [Cone-of-Uncertainty](https://github.com/dotness/Cone-of-Uncertainty).

> **Design Docs:** Read [design/DESIGN_v2.md](design/DESIGN_v2.md) (v2 Option A multi-loop) or open [design/design_v2.html](design/design_v2.html) in any browser for an interactive multi-loop simulator. *(Legacy v1 single-loop spec: [design/DESIGN.md](design/DESIGN.md) / [design/design.html](design/design.html).)*

---

## Overview

Rather than managing tactical rollouts, the IT C2 Agent prepares rigorous, evidence-backed decisions for human leadership (**COMDIV**):

```mermaid
flowchart LR
    T["Triggers: Effet Majeur Change, New Intel, or DP Breach"]
    B2["B2 Intelligence: Cynefin + Cone-of-Uncertainty LTV + ME1/ME2"]
    B56["B5 + B6 Planning: MA1 / MA2 / MA0 + Infra Envelopes + OL Check"]
    WG["Wargaming: B2 vs. B5 Stress-Testing"]
    REP["1-Page MEDO Decision Report -> Human COMDIV Gate"]

    T --> B2
    B2 --> B56
    B56 --> WG
    WG --> REP
    REP -. "Signed OPORD -> Downstream IT Teams emit new Intel / DP Triggers" .-> T
```

### Core Guardrails
- **Cynefin Pre-Flight Check:** Classifies every trigger (`Clear`, `Complicated`, `Complex`, `Chaotic`) before running backward LTV planning.
- **Adversarial Wargaming (B2 vs. B5):** `b5-planner` cannot self-approve Courses of Action. `medo-opord-builder` blocks `APPROVED` sign-off until `b2-intelligence` records confrontation scores against `ME1` (Most Likely) and `ME2` (Most Dangerous) threats.
- **No-Watermelon Rule:** `liaison-report-ingestor` audits incoming 5-Line field reports (*CR de Liaison*) and flags contradictory `GREEN` statuses hiding low adoption, negative velocity, or severe blockers.
- **Human Command Authority:** Only a human **COMDIV** approves, reworks, or rejects a Decision Report.

---

## Repository Structure

```text
it-c2-agent/
├── VERSION                          # Active semantic version (checked by agents on init)
├── RELEASE_NOTES.md                 # Version changelog
├── AGENTS.md                        # Root C2 decision charter & guardrails
├── LICENSE                          # MIT License
├── .agents/
│   └── skills.json                  # Registers all workspace skills for /skill discovery
├── design/
│   ├── DESIGN.md                    # v1 single-loop architecture specification
│   ├── design.html                  # v1 interactive HTML viewer
│   ├── DESIGN_v2.md                 # v2 Option A hierarchical multi-loop specification
│   └── design_v2.html               # v2 interactive multi-loop simulator & schema viewer
├── scripts/
│   └── migrate_v1_to_v2.py          # Zero-downtime v1 -> v2 SQLite migration utility
├── agents/                          # Specialized sub-agent definitions
│   ├── cem-orchestrator.md          # Trigger intake, loop routing & Stage 5 orchestration
│   ├── b2-intelligence.md           # Scoped LTV Cone-of-Uncertainty & ME1/ME2 red-team
│   ├── b5-planner.md                # COA (MA1/MA2/MA0) & Decision Report author
│   ├── b6-infra-support.md          # Capacity, cost, security & compliance envelopes
│   └── ol-liaison-sensor.md         # 5-Line field reports & feasibility checks
├── skills/
│   ├── c2-decision-loop/            # Top-level orchestrator (/c2-decision-loop)
│   ├── cone-of-uncertainty/         # 6 multi-loop LTV skills (Cynefin, Cone, Nodes, False Cones, OODA)
│   ├── bpr-tracker/                 # Priority Intelligence Requirements & telemetry
│   ├── liaison-report-ingestor/     # 5-Line CR ingestion & No-Watermelon audit
│   ├── threat-wargamer/             # ME1/ME2 threats (LOCAL/CROSS_DOMAIN) & B2 vs. B5 wargaming
│   ├── medo-opord-builder/          # 1-Page MEDO Decision Report & COMDIV sign-off
│   ├── dp-gate-evaluator/           # Decision Point (DP1/DP2/DP3) threshold evaluator
│   ├── loop-registry/               # Multi-loop hierarchy, loop_contracts & loop_dependencies
│   └── loop-escalator/              # Stage 5 Significance Gate, escalation, cascade & roll-up drift
├── templates/
│   ├── cr-liaison-template.md       # 5-Line Field Report template
│   └── decision-report-template.md  # 1-Page MEDO Decision Report template
└── tests/
    ├── test_e2e_decision_loop.py    # v1 backward-compatibility E2E verification suite
    └── test_e2e_v2_multiloop.py     # v2 multi-loop, escalation, cascade & migration E2E suite
```

---

## Prerequisites

- **Python 3.8+** (uses standard library only: `sqlite3`, `argparse`, `json` — no `pip install` required).
- Any AI coding agent or multi-agent runner that reads `AGENTS.md` and `skills/*/SKILL.md` (optional — all skills can also be run directly from the CLI).

---

## How to Use It

### Option A: With an AI Agent via `/c2-decision-loop` (Recommended)

`.agents/skills.json` automatically registers the top-level orchestrator skill and all 13 individual skills (including `loop-registry` and `loop-escalator`) for workspace discovery. You can trigger the full decision loop directly with `/c2-decision-loop`:

1. **Effet Majeur / Strategic Intent Change:**
   ```text
   /c2-decision-loop Trigger: Effet Majeur change — migrate legacy build pipelines to a self-hosted containerized CI platform without increasing release escape rates.
   ```
2. **New Intelligence / Field Report:**
   ```text
   /c2-decision-loop Trigger: New 5-Line CR de Liaison from Core-Platform — ingest, run No-Watermelon audit, log BPR signal, and evaluate Decision Points.
   ```
3. **Decision Point (DP) Trigger:**
   ```text
   /c2-decision-loop Trigger: Evaluate all active Decision Points and initiate a pivot decision cycle for any breached threshold.
   ```

You can also invoke individual skills directly via `/<skill-name>` (e.g., `/bpr-tracker`, `/liaison-report-ingestor`, `/threat-wargamer`, `/medo-opord-builder`, `/dp-gate-evaluator`, `/ltv-cone-manager`, `/cynefin-domain-assessor`).

When the agent finishes Stage 4, review the rendered **1-Page MEDO Decision Report** and give your explicit **COMDIV** verdict (`APPROVED` with selected MA, `REWORK`, or `REJECTED`).

---

### Option B: Directly via Skill CLI Scripts

All persistent state is stored in `state/c2_state.db` and `state/ltv_database.db` (both git-ignored, scoped by `--loop_id`, defaulting to `top`). Run the full decision loop step-by-step:

#### 1. Trigger Intake & Ground-Truth Telemetry (OL + B2)
```bash
# Register a Priority Intelligence Requirement (BPR)
python3 skills/bpr-tracker/scripts/manage_bpr.py --action add_bpr \
  --code "BPR-1" --domain "Delivery Velocity" \
  --question "Does automated CI failure triage achieve >= 75% accuracy?" \
  --sensor "CI telemetry + OL reports" --node_point "Unified CI Gateway" \
  --metric "triage_accuracy_pct" --operator ">=" --threshold 75.0 --owner "B5"

# Log a telemetry signal
python3 skills/bpr-tracker/scripts/manage_bpr.py --action log_signal \
  --code "BPR-1" --value 84.0 --unit "%" \
  --summary "Baseline benchmark reached 84% accuracy" --source "CI-Eval"

# Ingest a 5-Line CR de Liaison and run No-Watermelon audit
python3 skills/liaison-report-ingestor/scripts/ingest_cr.py --action submit_cr \
  --team "Core-Platform" --opord "OPORD-2026-01" \
  --adoption "45/100 active engineers" --adoption_pct 45 \
  --velocity "MTTR reduced by 22%" \
  --blocker "SSO token refresh timeout on staging" --blocker_severity "MEDIUM" \
  --shadow_it "None" --rag "AMBER" \
  --justification "Velocity improving; staging auth fix pending"

python3 skills/liaison-report-ingestor/scripts/ingest_cr.py --action audit_watermelon
```

#### 2. B2 Intelligence & Cone-of-Uncertainty LTV Update
```bash
# Cynefin pre-flight classification
python3 skills/cone-of-uncertainty/cynefin-domain-assessor/scripts/assess_domain.py \
  --action log_assessment --name "CI Triage Modernization" --domain "Complicated" \
  --reason "Analyzable via internal CI benchmarks"

# Update LTV vision, paths, Node Points, and False Cones
python3 skills/cone-of-uncertainty/ltv-cone-manager/scripts/manage_cone.py \
  --action set_vision \
  --as_is "Manual flaky-test triage consuming 40% senior engineering time" \
  --to_be "Self-service, policy-compliant automated CI/CD platform"

python3 skills/cone-of-uncertainty/node-point-adder/scripts/add_node.py \
  --action add_node --name "Unified CI Gateway" \
  --description "Authenticated gateway for CI telemetry and triage" --timestamp "Milestone-1"

python3 skills/cone-of-uncertainty/false-cone-detector/scripts/log_false_cone.py \
  --action log_cone --name "Unvetted External SaaS Bot" \
  --reason "Violates internal data egress policy and creates vendor lock-in"

# Define ME1 (Most Likely) and ME2 (Most Dangerous) threats
python3 skills/threat-wargamer/scripts/wargame.py --action define_threat \
  --opord "OPORD-2026-01" --threat_type "ME1" \
  --title "Fragmented Squad Adoption" \
  --description "Teams bypass tool if latency or false positives are high" --bpr "BPR-1"

python3 skills/threat-wargamer/scripts/wargame.py --action define_threat \
  --opord "OPORD-2026-01" --threat_type "ME2" \
  --title "Unauthorized Log Exfiltration" \
  --description "Build logs leak outside corporate boundary" --bpr "BPR-1" --severity "CRITICAL"
```

#### 3. B5 + B6 Course of Action Design & Draft OPORD
```bash
# Register Courses of Action (repeat for MA2 and MA0)
python3 skills/threat-wargamer/scripts/wargame.py --action add_coa \
  --opord "OPORD-2026-01" --ma_code "MA1" --title "Self-Hosted CI Gateway" \
  --description "Containerized internal triage service on Kubernetes" \
  --impact "High: Cuts triage latency by 35% with full auditability" \
  --cost "Fits existing K8s cluster; low recurring OPEX" \
  --complexity "Moderate (SSO + CI webhook integration)"

# Create Draft OPORD, attach B6 governance posture and Decision Points
python3 skills/medo-opord-builder/scripts/manage_opord.py --action create_opord \
  --opord "OPORD-2026-01" --title "Automated CI Failure Triage" \
  --trigger_type "EFFET_MAJEUR" --trigger_summary "Mandate to cut CI triage latency" \
  --comdiv_role "VP Platform Engineering" --node_points "Unified CI Gateway" \
  --baseline "40% senior engineering capacity spent on manual triage" \
  --cynefin "Complicated" --cone_index "Moderate Variance (Converging)" \
  --mission "Deploy automated failure triage in primary CI pipeline" \
  --effet_majeur "Make automated root-cause attribution faster and more trusted than manual triage"

python3 skills/medo-opord-builder/scripts/manage_opord.py --action update_b6_posture \
  --opord "OPORD-2026-01" \
  --b6_posture "Hardened internal K8s runners; P95 < 2.5s; RBAC on CI logs; zero external egress"

python3 skills/medo-opord-builder/scripts/manage_opord.py --action attach_dp \
  --opord "OPORD-2026-01" --dp_code "DP1" --dp_name "Go / Pivot" \
  --bpr "BPR-1" --metric "triage_accuracy_pct" --operator "<" --threshold 75.0 \
  --variante "Activate Variante A: Human-in-the-loop summaries and re-calibration"
```

#### 4. Confrontation Wargaming (B2 vs. B5) & COMDIV Decision Report
```bash
# B2 stress-tests each MA against ME1 and ME2
python3 skills/threat-wargamer/scripts/wargame.py --action score_confrontation \
  --opord "OPORD-2026-01" --ma_code "MA1" --threat_type "ME2" \
  --resilience "STRONG" --failure_modes "Misconfigured RBAC on logs" \
  --mitigation "Enforce B6 least-privilege RBAC" --scored_by "b2-intelligence"

# Render 1-Page MEDO Decision Report for COMDIV review
python3 skills/medo-opord-builder/scripts/manage_opord.py --action render_opord \
  --opord "OPORD-2026-01" --output "state/OPORD-2026-01.md"

# Record human COMDIV sign-off
python3 skills/medo-opord-builder/scripts/manage_opord.py --action set_decision \
  --opord "OPORD-2026-01" --decision "APPROVED" --selected_ma "MA1" \
  --directives "Enforce strict RBAC on CI artifacts."
```

#### 5. Continuous Decision Point Evaluation
```bash
# Check latest BPR telemetry against all active OPORD Decision Points
python3 skills/dp-gate-evaluator/scripts/evaluate_dp.py --action evaluate_all
```

---

## Running the End-to-End Tests

Run both isolated end-to-end test suites (each uses a temporary directory and does not pollute `state/`):

```bash
python3 tests/test_e2e_decision_loop.py
python3 tests/test_e2e_v2_multiloop.py
```

---

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
