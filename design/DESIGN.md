# IT C2 Agent — Design Document

**Architecture:** Declarative Markdown (`.md`) Agent Charter, Specialized Sub-Agents, and Modular Skills  
**Operational Pattern:** Command Cycle C2 — Decision-Making Loop (MEDO + LTV)  
**LTV & Uncertainty Backbone:** [Cone-of-Uncertainty](https://github.com/dotness/Cone-of-Uncertainty)

---

## 1. Executive Summary

The **IT C2 Agent** is a modular, declarative **decision-making agent** for general IT organizations. Rather than managing tactical rollouts or day-to-day operations, it acts as an analytical **Command & Control (C2) Decision Engine**: whenever a strategic **Effet Majeur** changes, new **Intelligence** arrives, or a **Decision Point (DP)** triggers, the agent executes a structured loop—updating the Long Term Vision (**B2** via [Cone-of-Uncertainty](https://github.com/dotness/Cone-of-Uncertainty)), drafting infrastructure-backed Courses of Action (**B5 + B6**), running adversarial **Wargaming (B2 vs. B5)**, and producing an executive **Decision Report (1-Page MEDO Brief / OPORD)** for human sign-off (**COMDIV**).

Downstream execution and rollout remain with autonomous IT teams (*Commandement par Objectifs*), whose ground-truth telemetry and DP triggers feed back into the next decision cycle.

---

## 2. Core Doctrinal Principles & Guardrails

1. **Decision Support, Not Rollout Management:**  
   The agent produces rigorously wargamed, evidence-backed Decision Reports (OPORDs) with pre-planned *Variantes* and quantitative Decision Points. Autonomous IT delivery teams own implementation.
2. **Intelligence Precedes Action:**  
   No Course of Action (*Mode d'Action* — MA) is proposed without a **Cynefin** pre-flight check, an updated **Cone-of-Uncertainty** LTV model, and explicit **ME1 / ME2** threat modeling.
3. **Adversarial Confrontation (B2 vs. B5):**  
   Planners (**B5**) never self-approve their own proposals. Intelligence (**B2**) independently stress-tests every MA against Most Likely (**ME1**) and Most Dangerous (**ME2**) threats before any brief reaches **COMDIV**.
4. **Ground Truth Over Optimism (The "No-Watermelon" Rule):**  
   Incoming field reports (*CR de Liaison*) are audited for contradictions. Superficial "green" reporting that masks friction or low adoption is flagged as a False Cone / intelligence anomaly.
5. **Human Command Authority (COMDIV Gate):**  
   The agent prepares the decision; the human **COMDIV** approves the *Effet Majeur*, selects the winning MA, or orders rework.

---

## 3. Command Cycle C2: Decision-Making Loop

The loop is **event-driven** and activates on any of three triggers: an **Effet Majeur** change, new **Intelligence / Field Telemetry**, or a **Decision Point (DP)** threshold breach.

```mermaid
flowchart TD
    subgraph Triggers ["Incoming Triggers (Loop Entry)"]
        T1["Trigger A: Effet Majeur / Strategic Intent Change"]
        T2["Trigger B: New Intelligence, BPR Signal or 5-Line Field Report"]
        T3["Trigger C: Decision Point (DP1 / DP2 / DP3) Triggered"]
    end

    CEM["CEM Sub-Agent: Trigger Intake, Routing & Decision Brief Assembly"]

    subgraph S1 ["Stage 1: B2 Intelligence & LTV Update (Cone-of-Uncertainty)"]
        CY["B2 Pre-Flight: cynefin-domain-assessor (Clear / Complicated / Complex / Chaotic)"]
        LTV["B2 LTV Update: ltv-cone-manager, node-point-adder, ltv-reversed-cone-builder"]
        FC["B2 Filter: false-cone-detector (Reject Hype, Vanity Metrics & Tech Debt)"]
        ME["B2 Threat Model: threat-wargamer (ME1 Most Likely & ME2 Most Dangerous)"]
    end

    subgraph S2 ["Stage 2: B5 + B6 Course of Action Formulation"]
        B5["B5 Sub-Agent: Draft Courses of Action (MA1 Primary, MA2 Alternative, MA0 Status Quo)"]
        B6["B6 Sub-Agent: Attach Capacity, Cost, Security & Compliance Envelopes"]
        OLCHK["OL Sub-Agent: Ground-Truth Feasibility Check (No-Watermelon Audit)"]
    end

    subgraph S3 ["Stage 3: Confrontation / Wargaming (B2 vs. B5)"]
        WG["B2 vs. B5 Wargaming: threat-wargamer (Stress-Test MA1 / MA2 / MA0 vs. ME1 / ME2)"]
        DPDEF["B5 + B2: Define Quantitative DP1 / DP2 / DP3 Triggers & Pre-Planned Variantes"]
    end

    subgraph S4 ["Stage 4: Decision Report & COMDIV Gate"]
        REP["B5 + CEM: medo-opord-builder (1-Page MEDO Decision Report / OPORD)"]
        COMDIV["COMDIV (Human IT Lead): Go / Pivot / Rework / Kill Decision"]
    end

    EXT["External Downstream IT Teams: Execute Signed OPORD & Emit Telemetry / DP Events"]

    T1 --> CEM
    T2 --> CEM
    T3 --> CEM
    CEM --> CY

    CY -- "Complicated (Full LTV + MEDO)" --> LTV
    CY -- "Complex (Probe First)" --> EXT
    CY -- "Clear (Direct SOP)" --> COMDIV
    CY -- "Chaotic (Stabilize First)" --> EXT

    LTV --> FC
    FC --> ME
    ME --> B5

    B5 --> B6
    B6 --> OLCHK
    OLCHK --> WG

    WG --> DPDEF
    DPDEF --> REP
    REP --> COMDIV

    COMDIV -- "Rework Requested" --> B5
    COMDIV -- "Signed Decision / OPORD" --> EXT
    EXT -- "New Telemetry or DP Trigger" --> T3
    EXT -- "5-Line Field Reports" --> T2
```

### Stage-by-Stage Breakdown

| Stage | Owner(s) | Core Function | Output Artifact |
| :--- | :--- | :--- | :--- |
| **0. Trigger Intake** | `cem-orchestrator` + `ol-liaison-sensor` | Ingest an *Effet Majeur* change, new BPR/field intelligence (`liaison-report-ingestor`, `bpr-tracker`), or DP breach (`dp-gate-evaluator`). | Normalized Decision Request |
| **1. B2 LTV Update** | `b2-intelligence` | Run Cynefin pre-flight check, update `AS-IS`/`TO-BE` Inverted Cone & Node Points via `Cone-of-Uncertainty`, filter False Cones, and model `ME1`/`ME2` threats. | Updated LTV State + B2 Threat Brief |
| **2. B5 + B6 COA Design** | `b5-planner` + `b6-infra-support` (+ `ol-liaison-sensor`) | Draft 2–3 distinct Courses of Action (`MA1`, `MA2`, `MA0`) aligned to LTV Node Points; attach B6 infrastructure, cost, security, and compliance envelopes; sanity-check field feasibility with OL. | Candidate COA Package |
| **3. Wargaming (B2 vs. B5)** | `b2-intelligence` vs. `b5-planner` | Stress-test every MA against `ME1` and `ME2`, expose edge-case failure modes and lock-in risks, score the COA Matrix, and define DP1/DP2/DP3 triggers + *Variantes*. | Scored Wargaming Matrix + DP Rules |
| **4. Decision Report & Gate** | `b5-planner` + `cem-orchestrator` → **COMDIV** | Render the 1-Page MEDO Decision Report (`medo-opord-builder`) for human **COMDIV** sign-off. Hand off signed decision to downstream IT teams. | Signed 1-Page Decision Report (OPORD) |

---

## 4. Repository Structure (`.md` Files, Sub-Agents & Skills)

```text
it-c2-agent/
├── VERSION                                  # Semantic version checked on agent initialization
├── AGENTS.md                                # Root C2 decision charter, guardrails & routing
├── design/
│   ├── DESIGN.md                            # This design document
│   └── design.html                          # Interactive HTML architecture & flow viewer
├── agents/                                  # Specialized sub-agent definitions (.md)
│   ├── cem-orchestrator.md                  # Trigger intake, loop coordinator & brief packager
│   ├── b2-intelligence.md                   # LTV Cone-of-Uncertainty & ME1/ME2 threat analyst
│   ├── b5-planner.md                        # Course of Action (MA) & OPORD/Decision Report author
│   ├── b6-infra-support.md                  # Infrastructure, cost, security & compliance evaluator
│   └── ol-liaison-sensor.md                 # Ground-truth field telemetry & feasibility sensor
├── skills/                                  # Modular agent skills (SKILL.md + CLI scripts)
│   ├── cone-of-uncertainty/                 # Imported from github.com/dotness/Cone-of-Uncertainty
│   │   ├── cynefin-domain-assessor/         # Pre-flight domain classification
│   │   ├── ltv-cone-manager/                # AS-IS / TO-BE vision & cone paths
│   │   ├── node-point-adder/                # Critical LTV milestones / gateways
│   │   ├── false-cone-detector/             # Hype, bubble & tech-debt filtering
│   │   ├── ltv-reversed-cone-builder/       # Iterative backward research orchestrator
│   │   └── ooda-loop-navigator/             # Optional micro-probing when Cynefin = Complex
│   ├── bpr-tracker/                         # Priority Intelligence Requirements & signals
│   │   ├── SKILL.md
│   │   └── scripts/manage_bpr.py
│   ├── liaison-report-ingestor/             # 5-line CR de Liaison ingestion & No-Watermelon audit
│   │   ├── SKILL.md
│   │   └── scripts/ingest_cr.py
│   ├── threat-wargamer/                     # ME1/ME2 threat modeling & B2-vs-B5 confrontation
│   │   ├── SKILL.md
│   │   └── scripts/wargame.py
│   ├── medo-opord-builder/                  # 1-page MEDO Decision Report / OPORD generator
│   │   ├── SKILL.md
│   │   └── scripts/manage_opord.py
│   └── dp-gate-evaluator/                   # Quantitative Decision Point trigger evaluator
│       ├── SKILL.md
│       └── scripts/evaluate_dp.py
├── templates/                               # Standardized Markdown output templates
│   ├── cr-liaison-template.md               # 5-Line Ground-Truth Field Report
│   └── decision-report-template.md          # 1-Page MEDO Decision Report (OPORD)
└── state/                                   # Local persistent SQLite stores (git-ignored)
    ├── ltv_database.db                      # Managed exclusively by Cone-of-Uncertainty scripts
    └── c2_state.db                          # Managed exclusively by C2 decision skill scripts
```

---

## 5. Declarative Agent Architecture (`.md` Files & Sub-Agents)

### 5.1 Root Charter: `AGENTS.md`

`AGENTS.md` governs every agent invocation:
- **Version Check:** Read `VERSION` at startup to verify schema and skill compatibility.
- **Database Integrity:** Never modify `ltv_database.db` or `c2_state.db` manually; always use the skill CLI scripts.
- **Mandatory Sequence:** Every decision cycle runs `Trigger Intake → B2 LTV Update → B5+B6 COAs → B2 vs. B5 Wargaming → Decision Report`. No stage may be skipped for *Complicated* problems.
- **Adversarial Separation:** `b5-planner` cannot self-score wargaming; `b2-intelligence` must independently evaluate every MA against `ME1` and `ME2`.
- **Human Sign-Off Rule:** No Decision Report transitions from `DRAFT` to `APPROVED` without explicit **COMDIV** (human) sign-off.

### 5.2 Sub-Agent Specifications (`agents/*.md`)

| Sub-Agent File | Doctrinal Role | Permitted Skills | Core Responsibility in the Decision Loop |
| :--- | :--- | :--- | :--- |
| **`cem-orchestrator.md`** | **CEM** (*Chef d'État-Major*) | `dp-gate-evaluator`, read-only access to all state scripts | Accepts incoming triggers (*Effet Majeur* change, intelligence, DP trigger), orchestrates the B2 → B5+B6 → Wargaming sequence, and delivers the final Decision Report to COMDIV. |
| **`b2-intelligence.md`** | **B2** (*Renseignement*) | `cynefin-domain-assessor`, `ltv-cone-manager`, `node-point-adder`, `false-cone-detector`, `ltv-reversed-cone-builder`, `bpr-tracker`, `threat-wargamer`, `dp-gate-evaluator` | Updates the Cone-of-Uncertainty LTV model, filters False Cones, defines `ME1`/`ME2` threats, and acts as the red-team adversary during B2 vs. B5 wargaming. |
| **`b5-planner.md`** | **B5** (*Planification*) | `ltv-cone-manager` (read), `node-point-adder` (read/propose), `threat-wargamer`, `medo-opord-builder` | Crafts 2–3 distinct Courses of Action (`MA1`, `MA2`, `MA0`) aligned to LTV Node Points, defends them in wargaming, and authors the 1-Page MEDO Decision Report with DP triggers and *Variantes*. |
| **`b6-infra-support.md`** | **B6** (*SIC & Soutien*) | `medo-opord-builder` (infra/governance sections), `bpr-tracker` (capacity telemetry) | Supplies realistic capacity, cost, architecture, security, and compliance envelopes for every candidate MA so COMDIV decides on grounded constraints. |
| **`ol-liaison-sensor.md`** | **OL** (*Officier de Liaison*) | `liaison-report-ingestor`, `medo-opord-builder` (feasibility check) | Feeds unfiltered 5-Line field telemetry into B2, enforces the No-Watermelon Rule, and validates whether B5's proposed MAs are realistic on the ground before wargaming concludes. |

---

## 6. Skills Architecture

### 6.1 LTV & Uncertainty Skills (from `dotness/Cone-of-Uncertainty`)

| Skill (`Cone-of-Uncertainty`) | Script | Owner | Role in the Decision Loop |
| :--- | :--- | :--- | :--- |
| **`cynefin-domain-assessor`** | `assess_domain.py` | B2 | **Pre-Flight Gate.** Classifies the trigger as *Clear* (direct SOP), *Complicated* (full LTV + MEDO decision loop), *Complex* (probe first via OODA), or *Chaotic* (stabilize first). |
| **`ltv-cone-manager`** | `manage_cone.py` | B2 (write), B5 (read) | **LTV State.** Updates `AS-IS` / `TO-BE` states and path statuses (`hypothetical` → `aligned` / `eliminated`) whenever an *Effet Majeur* or intel trigger arrives. |
| **`node-point-adder`** | `add_node.py` | B2, B5 | **Milestones.** Adds or updates mandatory convergence gateways (Node Points) that anchor B5's Courses of Action. |
| **`false-cone-detector`** | `log_false_cone.py` | B2 | **Noise Filter.** Logs rejected vendor hype, vanity metrics, and dead-end paths so B5 never re-proposes them in future COAs. |
| **`ltv-reversed-cone-builder`** | Orchestrator skill | B2 | **Backward Research.** Iteratively researches prerequisite capabilities and sub-paths working backward from target `TO-BE` Node Points. |
| **`ooda-loop-navigator`** *(optional)* | `navigate_ooda.py` | B2 / External Probe | **Complex-Domain Probe.** Used only when Cynefin classifies a trigger as *Complex* to run safe-to-fail micro-hypotheses until patterns stabilize for full MEDO planning. |

### 6.2 C2 Decision-Making Skills

1. **`bpr-tracker` (`scripts/manage_bpr.py`)** — Tracks Priority Intelligence Requirements (BPRs), incoming telemetry signals, and variance/threshold distance (`add_bpr`, `log_signal`, `get_bprs`).
2. **`liaison-report-ingestor` (`scripts/ingest_cr.py`)** — Ingests 5-Line *CR de Liaison* reports and runs automated `audit_watermelon` checks (`submit_cr`, `audit_watermelon`, `get_crs`).
3. **`threat-wargamer` (`scripts/wargame.py`)** — Defines `ME1`/`ME2` threats, registers `MA1`/`MA2`/`MA0` Courses of Action, and records B2 vs. B5 confrontation scores (`define_threat`, `add_coa`, `score_confrontation`).
4. **`medo-opord-builder` (`scripts/manage_opord.py`)** — Assembles, versions, and renders the 1-Page MEDO Decision Report / OPORD with DP triggers, *Variantes*, and COMDIV sign-off (`create_opord`, `attach_dp`, `set_decision`, `render_opord`).
5. **`dp-gate-evaluator` (`scripts/evaluate_dp.py`)** — Evaluates incoming telemetry against active OPORD Decision Points (`DP1` Pivot, `DP2` Scale-Up, `DP3` Stop/Kill) and fires a new decision cycle when breached (`evaluate_all`, `trigger_dp`, `record_variante_action`).

---

## 7. Data Model & Cross-Database Bridge

```mermaid
erDiagram
    LTV_VISION ||--o{ LTV_NODE_POINT : "defines milestones"
    LTV_NODE_POINT ||--o{ BPR : "monitored by"
    LTV_NODE_POINT ||--o{ OPORD : "targeted by"

    BPR ||--o{ BPR_SIGNAL : "collects"
    BPR ||--o{ THREAT_ME : "informs"

    OPORD ||--o{ COA_MA : "evaluates"
    OPORD ||--o{ DECISION_POINT : "embeds"
    OPORD ||--o{ LIAISON_CR : "validated by"

    THREAT_ME ||--o{ WARGAME_SCORE : "stress-tests"
    COA_MA ||--o{ WARGAME_SCORE : "scored in"

    DECISION_POINT ||--o{ DP_EVENT : "triggers next loop"
```

- **LTV → Decision:** Every Decision Report (`OPORD`) links to one or more `LTV_NODE_POINT` records in `ltv_database.db`.
- **Wargaming Traceability:** Every `COA_MA` is explicitly scored against `THREAT_ME` (`ME1` / `ME2`) before `medo-opord-builder` allows rendering a final Decision Report.
- **Feedback → Re-Evaluation:** Any triggered `DP_EVENT` or `LIAISON_CR` anomaly feeds directly back into `b2-intelligence` to update `cone_paths` or log a new `false_cone`.

---

## 8. Decision Sequence (B2 → B5+B6 → Wargaming → COMDIV)

```mermaid
sequenceDiagram
    participant TRIG as Trigger (Effet Majeur / Intel / DP)
    participant CEM as CEM Orchestrator
    participant B2 as B2 Intelligence (LTV)
    participant B5 as B5 Planner
    participant B6 as B6 Infra & Support
    participant OL as OL Liaison Sensor
    participant COMDIV as COMDIV (Human)

    TRIG->>CEM: Fire Decision Cycle
    CEM->>B2: Route Trigger + Ground-Truth Telemetry
    B2->>B2: Run cynefin-domain-assessor (Pre-Flight)
    B2->>B2: Update Inverted Cone, Node Points & False Cones
    B2->>B2: Define / Update ME1 & ME2 Threat Scenarios
    B2-->>CEM: Return Updated LTV State & B2 Intel Brief

    CEM->>B5: Request Courses of Action (MA1 / MA2 / MA0)
    B5->>B6: Request Capacity, Cost, Security & Compliance Envelopes
    B6-->>B5: Return Hardened B6 Constraints
    B5->>OL: Validate Ground-Truth Feasibility
    OL-->>B5: Return Unvarnished Field Check

    B5->>B2: Submit MA1 / MA2 / MA0 for Confrontation Wargaming
    B2-->>B5: Stress-Test Matrix (MA vs. ME1 / ME2) & Failure Modes
    B5->>CEM: Deliver 1-Page MEDO Decision Report (OPORD + DPs + Variantes)

    CEM->>COMDIV: Present Decision Report for Sign-Off
    alt Approved
        COMDIV-->>CEM: Sign Decision Report (Selected MA & Effet Majeur)
    else Rework
        COMDIV-->>B5: Return Directives for Revised COA / Wargaming
    end
```

---

## 9. Standardized Decision Artifacts

### 9.1 5-Line *CR de Liaison* (`templates/cr-liaison-template.md`)

```markdown
1. GROUND-TRUTH ADOPTION: [Active Users vs. Provisioned; Genuine Usage vs. Shelfware]
2. VELOCITY SIGNAL: [Concrete measurable IT outcome; e.g., lead time / MTTR delta or tool bypass]
3. TOP OPERATIONAL BLOCKER: [Primary friction point affecting feasibility or value]
4. SHADOW IT / MARKET SIGNAL: [Unsanctioned workarounds, emerging tools, or external shifts]
5. READINESS / RISK SIGNAL: [GREEN / AMBER / RED + single-sentence evidence-based justification]
```

### 9.2 1-Page MEDO Decision Report / OPORD (`templates/decision-report-template.md`)

```markdown
# DECISION REPORT / OPORD-[ID]: [Initiative or Pivot Name]
**Trigger:** [Effet Majeur Change | New Intelligence | DP Trigger]
**Decision Authority (COMDIV):** [Role] | **Author (B5):** b5-planner
**Target LTV Node Point(s):** [Node Name(s) from Cone-of-Uncertainty]

## 1. Situation & B2 Intelligence (Cone-of-Uncertainty)
- **Operational Baseline:** [Verified telemetry / trigger context]
- **Cynefin Domain & Cone Index:** [Domain + Confidence / Variance Band]
- **ME1 (Most Likely Threat):** [Adoption, integration, or friction risk]
- **ME2 (Most Dangerous Threat):** [Security, compliance, outage, or lock-in risk]

## 2. Mission & Effet Majeur (COMDIV Intent)
- **Mission:** [Who, what, where, measurable target]
- **Effet Majeur:** [Single decisive outcome that defines success]

## 3. Courses of Action (B5 + B6) & Wargaming Matrix (B2 vs. B5)
| Criterion | MA1 (Recommended) | MA2 (Alternative) | MA0 (Status Quo) |
| :--- | :--- | :--- | :--- |
| Impact on Effet Majeur | ... | ... | ... |
| Cost & Infra Envelope (B6) | ... | ... | ... |
| Resilience vs. ME1 / ME2 (B2) | ... | ... | ... |
| Delivery Complexity & Risks | ... | ... | ... |

## 4. Embedded Decision Points & Pre-Planned Variantes
| Decision Point | Quantitative Trigger | Pre-Planned Variante / Next Loop Action |
| :--- | :--- | :--- |
| **DP1 (Go / Pivot)** | [Metric below floor] | Activate Variante A / trigger pivot decision cycle |
| **DP2 (Scale-Up)** | [Metric above target, zero critical incidents] | Trigger Scale-Up decision cycle |
| **DP3 (Stop / Kill)** | [ME2 risk breach or budget/SLA overrun] | Immediate freeze; trigger emergency MEDO review |

## 5. B6 Governance Posture & COMDIV Decision
- **Infra, Security & Compliance:** [Hardened constraints & non-negotiable guardrails]
- **COMDIV Verdict:** `[ ] MA1 Approved` | `[ ] MA2 Approved` | `[ ] Rework` | `[ ] Rejected`
```
