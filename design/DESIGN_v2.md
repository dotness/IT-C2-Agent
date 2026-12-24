# IT C2 Agent — v2 Design Document (Option A: Hierarchical Multi-Loop Shared-DB Architecture)

**Target Version:** `2.0.0` (Design Proposal — Supersedes single-loop `1.0.0`)  
**Architecture Pattern:** Nested Command Cycle C2 Echelons (Multi-Loop MEDO + Multi-Cone LTV)  
**Persistence Strategy:** **Option A** — Unified Shared SQLite Databases (`state/ltv_database.db` & `state/c2_state.db`) scoped by `loop_id` with explicit cross-loop dependency contracts and a Significance Gate.

---

## 1. Executive Summary

In `v1.0.0`, the IT C2 Agent operates as a **single flat decision loop** backed by a single Long Term Vision (`ltv_vision.id = 1`). While effective for one initiative or one IT domain, real IT organizations operate across **specialized, coupled domains** (e.g., **Security & Compliance**, **Data & Customer Apps**, **Cloud Operations**) that all contribute to an overarching **Enterprise IT (Top)** vision.

**v2 (Option A)** introduces **Hierarchical Multi-Loop C2**:
- Every domain owns its own **LTV Cone of Uncertainty**, **BPRs**, **Threats (`ME1`/`ME2`)**, **Courses of Action (`MA1`/`MA2`/`MA0`)**, and **OPORDs**, scoped by `loop_id` inside the shared SQLite stores.
- **Top-Down Intent:** A parent loop's signed OPORD defines the *Effet Majeur*, target Node Points, and B6 constraint envelopes for its child loops.
- **Bottom-Up Intelligence with Significance Filtering:** New intelligence enters the specific domain loop (e.g., `sec-compliance`). The child loop updates its own cone and evaluates a **Significance & Escalation Gate**. Minor local changes are **absorbed locally**; material breaches **escalate bottom-up** as a structured trigger into the parent loop, which may then cascade updated constraints down to sibling loops (e.g., `data-apps`).

---

## 2. Core Doctrinal Principles (v2 Additions)

All `v1.0.0` guardrails remain mandatory (Cynefin Pre-Flight, Adversarial B2 vs. B5 Separation, No-Watermelon Rule, Human COMDIV Gate, Script-Only DB Access). **v2 adds four multi-loop guardrails:**

1. **Scoped Ownership (`loop_id` Isolation):**
   Every intelligence signal, LTV Cone update, BPR, Threat, COA, and OPORD belongs to exactly one `loop_id`. A child loop's `b2-intelligence` may **never** directly mutate a parent or sibling loop's LTV cone.
2. **Strict Stage 5 Escalation (Local COMDIV Accountability):**
   A child loop must **always** complete Stages 1–4 and obtain local COMDIV sign-off (including when the local Decision Report concludes *"No Local Mitigation — Escalate to Parent"*) before Stage 5 (`loop-escalator`) may fire `ESCALATE_PARENT`. Unvetted draft findings never wake up a parent loop.
3. **Local Absorption by Default (Signal-to-Noise Discipline):**
   Child loops exist to absorb operational complexity. If new intelligence or a local pivot stays within the active `loop_contracts` envelope (Node Points, budget, SLA, and `ME2`), it is resolved locally (`ABSORB_LOCAL`) and **does not** wake up the Top loop.
4. **Parent-Arbitrated Sibling Cascades & Cross-Cutting Intake:**
   Sibling loops (e.g., `Security & Compliance` and `Data & Customer Apps`) do **not** overwrite each other's plans directly. Cross-domain impacts flow `Child A → Parent (Arbitration & COMDIV Decision) → Child B`. Similarly, incoming intelligence that spans multiple domains routes directly to `top` first rather than fanning out to children in parallel.
5. **Auto-Chain to Next Human Gate:**
   Once a COMDIV signs an OPORD that triggers `ESCALATE_PARENT` or `CASCADE_CHILDREN`, the agent **auto-chains** the target loop(s) through Stages 0 → 1 → 2 → 3 and pauses strictly at the target loop's **Stage 4 COMDIV Gate** with a wargamed 1-Page Decision Report ready for human sign-off.
6. **Governed Global False Cones:**
   A child loop's `b2-intelligence` may log a local False Cone and mark it `global_status = 'PROPOSED'`, but **only `top` B2** can promote it to `CONFIRMED` global visibility across sibling loops.

---

## 3. How Option A Affects the Current Loop (v1.0.0 → v2.0.0)

Option A preserves the familiar 5-stage MEDO + LTV pipeline inside every loop, while adding **Loop Routing** at entry and a **Significance & Escalation Gate** at exit.

```mermaid
flowchart TD
    subgraph Entry ["Stage 0 // Trigger Intake & Loop Routing (Updated in v2)"]
        IN["Incoming Trigger: Intel / CR / DP / Parent Directive / Child Escalation"]
        ROUTE["CEM Loop Router: Resolve target loop_id (e.g., sec-compliance, data-apps, top)"]
    end

    subgraph Core ["Stages 1 to 4 // Scoped C2 Decision Loop (--loop_id)"]
        S1["Stage 1: B2 Cynefin Check + Scoped LTV Cone Update (loop_id)"]
        S2["Stage 2: B5 + B6 Scoped COAs (Bounded by Parent Contract Envelope)"]
        S3["Stage 3: B2 vs. B5 Adversarial Wargaming (Scoped ME1 / ME2)"]
        S4["Stage 4: 1-Page MEDO Decision Report + Scoped COMDIV Gate"]
    end

    subgraph Gate ["Stage 5 // Significance & Escalation Gate (NEW in v2)"]
        EVAL{"loop-escalator: Breaches loop_dependencies or Parent BPR?"}
        ABSORB["ABSORB_LOCAL: Close cycle inside child loop"]
        ESC["ESCALATE_PARENT: Queue Upward Escalation Brief to parent_loop_id"]
        CASC["CASCADE_CHILDREN: Push Top-Down Effet Majeur / Constraints to affected child loops"]
    end

    IN --> ROUTE
    ROUTE --> S1
    S1 --> S2
    S2 --> S3
    S3 --> S4
    S4 --> EVAL

    EVAL -- "Child Loop: Within Envelope" --> ABSORB
    EVAL -- "Child Loop: Contract Breached" --> ESC
    EVAL -- "Parent Loop: Signed OPORD Alters Child Contract" --> CASC

    ESC -. "Fires Stage 0 on Parent Loop" .-> IN
    CASC -. "Fires Stage 0 on Child Loops" .-> IN
```

### Stage-by-Stage Impact Matrix

| Stage | v1.0.0 Behavior | v2.0.0 (Option A) Change |
| :--- | :--- | :--- |
| **Stage 0: Trigger Intake** | Single implicit loop; accepts `EFFET_MAJEUR`, `INTELLIGENCE`, `DP_TRIGGER`. | **Updated:** CEM resolves `--loop_id` via `loop-registry`. Cross-cutting (multi-domain) intel routes to `top` first. Adds `CHILD_ESCALATION` (bottom-up) and `PARENT_DIRECTIVE` (top-down) triggers. |
| **Stage 1: B2 LTV Update** | Mutates global `ltv_vision (id=1)`, `cone_paths`, `node_points`, `false_cones`. | **Updated:** All reads/writes scoped by `--loop_id`. `node_points` tracks `baseline_date` + `current_target_date` + `status` (`update_node` / `retire_node`). B2 reads active `loop_contracts` and `CONFIRMED` global False Cones (children may `PROPOSE` global; `top` B2 confirms). |
| **Stage 2: B5 + B6 COAs** | Drafts `MA1`/`MA2`/`MA0` against global LTV and B6 constraints. | **Updated:** B5 & B6 read the active `loop_contracts` row(s) for `--loop_id` to inherit parent budget caps, target dates, and interface constraints as hard boundaries. |
| **Stage 3: Wargaming** | B2 scores `MA` vs. `ME1`/`ME2` inside single loop. | **Updated:** B2 tags threats with `blast_radius` (`LOCAL` vs. `CROSS_DOMAIN`). Any `CROSS_DOMAIN` `ME2` is flagged for Stage 5 escalation once local COMDIV signs off. |
| **Stage 4: Decision Report** | Single COMDIV approves OPORD. | **Updated:** Each loop has its own `comdiv_role` (e.g., `CISO`, `Head of Data`, `CIO / Enterprise COMDIV`). Decision Report includes a **"Parent Contract Impact"** block. When a parent `DOWNWARD_DIRECTIVE` overrides an active child OPORD, the prior child OPORD transitions to `SUPERSEDED` (or `REWORK_REQUIRED` if in `DRAFT`). |
| **Stage 5: Escalation Gate** | *Did not exist in v1.0.0.* | **NEW (Strict Post-Stage-4):** Runs only after local COMDIV sign-off. `loop-escalator` evaluates `loop_dependencies` + `baseline_date` slip math. Emits `ABSORB_LOCAL`, `ESCALATE_PARENT`, or `CASCADE_CHILDREN`, then **auto-chains** target loop(s) through Stages 1–3 and pauses at the next COMDIV Gate. Also supports `evaluate_rollup` on `top` to catch cumulative sibling drift. |

---

## 4. Option A Data Model (Two Modular SQLite Databases + App-Level Validation)

Option A preserves the two-database boundary (`state/ltv_database.db` for `Cone-of-Uncertainty` modularity and `state/c2_state.db` for C2 governance & hierarchy), consolidates `cynefin.db` and `ooda.db` into `state/ltv_database.db`, adds persistent `loop_contracts` for top-down constraints, and enforces **app-level referential validation** across both DBs inside the CLI scripts (e.g., rejecting unknown `loop_id`s or unlinked `node_points` before writing).

### 4.1 Entity-Relationship Overview

```mermaid
erDiagram
    LOOPS ||--o{ LOOPS : "parent_loop_id"
    LOOPS ||--|| LTV_VISION : "owns (loop_id)"
    LOOPS ||--o{ CONE_PATHS : "owns (loop_id)"
    LOOPS ||--o{ NODE_POINTS : "owns (loop_id)"
    LOOPS ||--o{ FALSE_CONES : "owns (loop_id)"
    LOOPS ||--o{ BPRS : "monitors (loop_id)"
    LOOPS ||--o{ OPORDS : "decides (loop_id)"

    LOOPS ||--o{ LOOP_CONTRACTS : "inherits (child_loop_id)"
    LOOPS ||--o{ LOOP_DEPENDENCIES : "monitors (child_loop_id)"
    LOOP_DEPENDENCIES ||--o{ ESCALATION_EVENTS : "triggers"
```

### 4.2 New Tables in `state/c2_state.db`

#### 1. `loops` (Hierarchy Registry)
```sql
CREATE TABLE IF NOT EXISTS loops (
    loop_id TEXT PRIMARY KEY,                 -- e.g., 'top', 'sec-compliance', 'data-apps'
    name TEXT NOT NULL,                       -- Human-readable name
    parent_loop_id TEXT REFERENCES loops(loop_id),
    domain TEXT NOT NULL,                     -- e.g., 'ENTERPRISE', 'SECURITY', 'DATA_APPS'
    comdiv_role TEXT NOT NULL,                -- e.g., 'CIO', 'CISO', 'Head of Data'
    status TEXT DEFAULT 'ACTIVE',             -- ACTIVE | PAUSED | ARCHIVED
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 2. `loop_contracts` (Persistent Top-Down Constraints)
Stores the currently active constraints inherited by a child loop from its parent's signed OPORD so child B5/B6 always have a single source of truth.
```sql
CREATE TABLE IF NOT EXISTS loop_contracts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
    child_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
    source_opord_code TEXT NOT NULL,          -- Signed parent OPORD that established this contract
    effet_majeur_mandate TEXT NOT NULL,       -- Delegated strategic intent for the child loop
    constraints_json TEXT NOT NULL,           -- JSON: {"budget_cap": "...", "sla_floor": "...", "target_date": "..."}
    status TEXT DEFAULT 'ACTIVE',             -- ACTIVE | SUPERSEDED
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 3. `loop_dependencies` (Bottom-Up Significance Rules)
Defines *what* in a child loop matters to a parent loop, and *when* a change is significant enough to bubble up.
```sql
CREATE TABLE IF NOT EXISTS loop_dependencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    child_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
    parent_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
    link_type TEXT NOT NULL,                  -- NODE_POINT | BPR_METRIC | DP_EVENT | ME2_THREAT
    child_ref TEXT NOT NULL,                  -- Validated against child node_points / bprs / dps
    parent_ref TEXT NOT NULL,                 -- Validated against parent node_points / bprs
    significance_rule TEXT NOT NULL,          -- JSON: e.g. {"max_slip_days": 14, "on_status": ["SLIPPED", "RETIRED"]}
    severity TEXT DEFAULT 'HIGH',             -- MEDIUM | HIGH | CRITICAL
    active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 4. `escalation_events` (Bottom-Up & Top-Down Message Bus)
```sql
CREATE TABLE IF NOT EXISTS escalation_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    correlation_id TEXT NOT NULL,             -- Tracks a cascade chain & prevents infinite cycles
    direction TEXT NOT NULL,                  -- UPWARD_ESCALATION | DOWNWARD_DIRECTIVE
    source_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
    target_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
    dependency_id INTEGER REFERENCES loop_dependencies(id),
    decision TEXT NOT NULL,                   -- ABSORB_LOCAL | ESCALATE_PARENT | CASCADE_CHILDREN
    summary TEXT NOT NULL,                    -- Compact 5-Line Escalation Brief or Directive
    payload_json TEXT,                        -- Structured delta (slipped node, BPR value, new contract)
    status TEXT DEFAULT 'PENDING',            -- PENDING | CONSUMED | DISMISSED
    hop_count INTEGER DEFAULT 1,              -- Hard cap (max 4 hops) to prevent ping-pong loops
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 4.3 Scoped Modifications to Existing Tables

- **`state/ltv_database.db` (Unified LTV Store):**
  - `ltv_vision`: Primary key becomes `loop_id TEXT PRIMARY KEY` (replaces hardcoded `id = 1`).
  - `cone_paths`, `node_points`, `false_cones`: Add `loop_id TEXT NOT NULL DEFAULT 'top'` and change uniqueness constraints to `UNIQUE(loop_id, name)`.
  - `node_points`: Add `baseline_date TEXT` (contracted date), `current_target_date TEXT` (live forecast), and `status TEXT DEFAULT 'ACTIVE'` (`ACTIVE`, `ACHIEVED`, `AT_RISK`, `SLIPPED`, `RETIRED`) so `loop-escalator` computes `slip_days = current_target_date - baseline_date` deterministically.
  - `false_cones`: Add `global_status TEXT DEFAULT 'LOCAL'` (`LOCAL` | `PROPOSED` | `CONFIRMED`) so children can propose global False Cones and `top` B2 confirms them.
  - `cynefin_assessments` & `ooda_loops`: Consolidated into `state/ltv_database.db` with `loop_id TEXT NOT NULL DEFAULT 'top'`.
- **`state/c2_state.db`:**
  - Add `loop_id TEXT NOT NULL DEFAULT 'top'` to `bprs`, `bpr_signals`, `opords`, `liaison_crs`.
  - Add `parent_opord_code TEXT` to `opords` and extend `opords.status` with `SUPERSEDED` and `REWORK_REQUIRED` for clean downward cascades.
  - Add `blast_radius TEXT DEFAULT 'LOCAL'` (`LOCAL` | `CROSS_DOMAIN`) to `threats_me`.

---

## 5. New & Updated Skills

### 5.1 New Skills in v2

1. **`loop-registry` (`skills/loop-registry/scripts/manage_loops.py`)**
   - `add_loop` — Register a loop (`--loop_id`, `--name`, `--parent`, `--domain`, `--comdiv_role`).
   - `set_contract` — Persist or supersede an active `loop_contracts` row for a child loop from a signed parent OPORD.
   - `link_dependency` — Bind a child Node Point / BPR / DP to a parent Node Point / BPR with a `--rule` JSON significance threshold (validates refs across both DBs).
   - `get_tree` — Render the active loop hierarchy, contracts, and dependency rules.
2. **`loop-escalator` (`skills/loop-escalator/scripts/evaluate_escalation.py`)**
   - `evaluate_loop` — Runs strictly **after Stage 4 COMDIV sign-off**. Evaluates `baseline_date` vs. `current_target_date` slip days, BPR thresholds, DP triggers, and `CROSS_DOMAIN` threats against `loop_dependencies`. Records `ABSORB_LOCAL` or `ESCALATE_PARENT`.
   - `evaluate_rollup` — Aggregates sibling metrics/slips under a parent loop to detect cumulative drift even when no single child breached its individual threshold.
   - `emit_directive` — Called after a parent COMDIV signs an OPORD that modifies child contracts; updates `loop_contracts`, marks overridden child OPORDs `SUPERSEDED`/`REWORK_REQUIRED`, and queues `DOWNWARD_DIRECTIVE` events.
   - `get_pending` / `consume_event` — Used by `cem-orchestrator` during auto-chaining (Stages 0 → 3) up to the next COMDIV Gate.

### 5.2 Backward-Compatible Updates to Existing Skills

- Every existing skill CLI (`manage_cone.py`, `add_node.py`, `log_false_cone.py`, `assess_domain.py`, `navigate_ooda.py`, `manage_bpr.py`, `ingest_cr.py`, `wargame.py`, `manage_opord.py`, `evaluate_dp.py`) gains an optional `--loop_id` flag defaulting to `"top"`.
- `add_node.py` gains `--action update_node` and `--action retire_node` so Node Points can transition to `AT_RISK`, `SLIPPED`, `ACHIEVED`, or `RETIRED` as new intelligence arrives.

---

## 6. Concrete Use Examples

Assume a 3-loop hierarchy:
- **`top`** (`Enterprise Digital Platform 2027`, COMDIV: `CIO`)
  - **`sec-compliance`** (`Security & Regulatory Compliance`, parent: `top`, COMDIV: `CISO`)
  - **`data-apps`** (`Data & Customer Applications`, parent: `top`, COMDIV: `Head of Data`)

**Registered `loop_dependencies`:**
1. `sec-compliance` Node `NP-SEC-Audit-Cert` (`target_date: 2027-06-01`) → `top` Node `NP-TOP-EU-Launch-Q3` (`rule: {"max_slip_days": 14, "on_status": ["SLIPPED", "RETIRED"]}`).
2. `sec-compliance` BPR `BPR-SEC-CRITICAL-GAPS` → `top` BPR `BPR-TOP-AUDIT-READINESS` (`rule: {"operator": ">", "threshold": 2}` open critical gaps).
3. `data-apps` Node `NP-DATA-Analytics-v2` → `top` Node `NP-TOP-EU-Launch-Q3` (`rule: {"on_status": ["SLIPPED", "RETIRED"]}`).

---

### Example 1: Insignificant Local Change → **Absorbed Locally (`ABSORB_LOCAL`)**
- **Incoming Intelligence (to `data-apps`):** A legacy nightly reporting connector is deprecated; an open-source replacement adds 15 minutes to batch runtime (still well inside the 4-hour SLA) with zero PII schema or residency changes.
- **Stage 0–1 (`data-apps`):** CEM routes to `--loop_id data-apps`. B2 classifies as `Clear` / low-variance `Complicated`, updates `cone_paths` (`Legacy-ETL-Connector` → `eliminated`, `OpenSource-Connector-v3` → `aligned`). `NP-DATA-Analytics-v2` remains `ACTIVE` on schedule.
- **Stage 4 (`data-apps`):** Head of Data signs lightweight confirmation brief; SLA and security posture stay inside the parent's B6 envelope.
- **Stage 5 (`loop-escalator`):** Evaluates `data-apps` against `loop_dependencies`:
  - Node slip = `0 days` (≤ 14 days)
  - Zero compliance/PII boundary change
  - No `CROSS_DOMAIN` `ME2` threat
  - **Result:** `ABSORB_LOCAL`. **`top` and `sec-compliance` are never disturbed.**

---

### Example 2: Material Disruption → **Bottom-Up Escalation & Sibling Cascade**
- **Incoming Intelligence (to `sec-compliance`):** Legal & regulatory intelligence + 5-Line CR reports a new **strict regional data-residency & customer-managed KMS mandate** taking effect before Q3—opening **5 critical compliance gaps** and slipping `NP-SEC-Audit-Cert` by **+75 days** under the current centralized architecture.
- **Stage 0–1 (`sec-compliance`):** CEM routes to `sec-compliance`. OL passes No-Watermelon audit (signal is verified RED). B2 logs `BPR-SEC-CRITICAL-GAPS = 5`, updates `NP-SEC-Audit-Cert` status to `SLIPPED` (+75 days), and logs `ME2: Regulatory Launch Block / Fines` (`blast_radius = CROSS_DOMAIN`).
- **Stage 2–4 (`sec-compliance`):** Security B5+B6 confirms no purely security-layer patch can close cross-border data replication gaps without changing application data topology; `DP1 (Pivot)` triggers. **CISO (local COMDIV) signs off** on the Security Decision Report confirming *"No Local Mitigation — Escalate to Top"*.
- **Stage 5 (`loop-escalator` on `sec-compliance`):**
  - Breaches dependency #1 (`current_target_date - baseline_date = +75 days > 14 days`, status `SLIPPED`) AND dependency #2 (`5 > 2 critical gaps`).
  - **Result:** `ESCALATE_PARENT` → writes a `PENDING` `UPWARD_ESCALATION` event (`correlation_id: CORR-2027-042`) into `top` and **auto-chains** `top` through Stages 0 → 3.
- **Parent Cycle (`top`):**
  - Stage 0 consumes `UPWARD_ESCALATION` as Trigger `CHILD_ESCALATION`.
  - B2 updates `top` LTV cone: `Centralized-Global-DataLake` path → `eliminated`; `Regional-Sovereign-Tenants` path → `aligned`.
  - B5+B6 drafts `MA1 (Delay EU Launch 90d)`, `MA2 (Regional Sovereign Tenants + Federated Queries)`, `MA0 (Status Quo)`.
  - B2 vs. B5 wargaming validates `MA2` meets `Effet Majeur` while eliminating regulatory `ME2` risk.
  - **Auto-chain pauses at Stage 4:** **CIO (Top COMDIV)** reviews the 1-Page Decision Report and approves `MA2`.
- **Stage 5 (`loop-escalator` on `top`):**
  - Updates `loop_contracts` (superseding prior contracts), marks stale child OPORDs `SUPERSEDED`, and emits two `DOWNWARD_DIRECTIVE` events (`hop_count: 2`, same `correlation_id`), auto-chaining both child loops through Stages 0 → 3:
    1. **To `sec-compliance`:** Re-baseline audit certification to regional KMS envelopes; close centralized cross-border exceptions.
    2. **To `data-apps`:** New *Effet Majeur* constraint — eliminate cross-region PII replication and align `NP-DATA-Analytics-v2` on **Federated Regional Queries** before Q3.
- **Sibling Cycle (`data-apps`):**
  - Consumes `PARENT_DIRECTIVE` in Stage 0, updates its own LTV cone (`Central-PII-Warehouse` → `eliminated`, `Federated-Regional-Query` → `aligned`), runs B5+B6 & wargaming, and pauses at Stage 4 for **Head of Data** sign-off.

---

### Example 3: Cross-Loop Noise Immunity → **Governed Global False Cone**
- **Incoming Intelligence (to `data-apps`):** Market hype wave around an unproven "Zero-Governance Autonomous Data Mesh" tool claiming instant compliance and 10× analytics speed with zero IAM configuration.
- **Stage 1 (`data-apps`):** B2 runs `false-cone-detector` (`log_false_cone.py --loop_id data-apps --propose_global`) after verifying zero audit trail capabilities and failed enterprise PoCs.
- **Result:** Logged locally in `data-apps` with `global_status = 'PROPOSED'` (`ABSORB_LOCAL` — no parent emergency cycle fired). On `top`'s next B2 review (or quick confirmation), `top` B2 promotes it to `global_status = 'CONFIRMED'`, shielding `sec-compliance` and `top` from ever re-proposing it.

---

## 7. Stability Guardrails & Migration from v1.0.0

### Anti-Oscillation Guardrails
- **Correlation ID & Auto-Derived Hop Cap:** Root events start at `hop_count = 1`; chained `evaluate_loop` / `emit_directive` calls pass `--from_event <id>` (a `CONSUMED` event) to automatically inherit `correlation_id` and `hop_count = prev.hop_count + 1` (hard max: `4` hops). A loop cannot re-escalate the same `correlation_id` to its parent twice without new empirical telemetry.
- **Cascade Acknowledgement & Re-Baseline:** `emit_directive` records state-signature acknowledgements in `dependency_acks` for the child's currently breached `NODE_POINT`/`BPR_METRIC` dependencies so unchanged state stays `ABSORB_LOCAL`; the child loop must re-baseline its Node Point via `add_node.py --action update_node` as Step 1 of its cascaded cycle.
- **No Unapproved Cascades:** `CASCADE_CHILDREN` only fires *after* the parent COMDIV explicitly signs (`APPROVED`) the parent OPORD.
- **BPR Naming Convention:** BPR codes are globally unique across loops; child loops follow `BPR-<LOOP>-<n>` (non-fatal warning emitted if omitted).

### Zero-Downtime Migration (`v1.0.0` → `v2.0.0`)
1. Consolidate `ltv_database.db`, `cynefin.db`, and `ooda.db` into `state/ltv_database.db`.
2. Run a one-time migration script that creates `loops`, `loop_dependencies`, `escalation_events`, inserts the default root loop `('top', 'Enterprise IT', NULL, 'ENTERPRISE', 'IT Executive Lead')`, and backfills `loop_id = 'top'` on all existing v1 rows.
3. Add child loops incrementally (`sec-compliance`, `data-apps`, etc.) without disrupting existing `top` OPORDs or BPR history.
