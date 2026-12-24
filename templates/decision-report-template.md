# DECISION REPORT / OPORD-{{OPORD_ID}}: {{TITLE}}

- **Loop:** `{{LOOP_ID}}` | **Parent OPORD:** `{{PARENT_OPORD}}`
- **Trigger:** `{{TRIGGER_TYPE}}` — {{TRIGGER_SUMMARY}}
- **Decision Authority (COMDIV):** {{COMDIV_ROLE}} | **Author (B5):** `b5-planner`
- **Target LTV Node Point(s):** {{NODE_POINTS}}
- **Status:** `{{STATUS}}` | **COMDIV Verdict:** `{{COMDIV_DECISION}}`

---

## 1. Situation & B2 Intelligence (Cone-of-Uncertainty)

- **Operational Baseline:** {{BASELINE}}
- **Cynefin Domain & Cone Index:** {{CYNEFIN_DOMAIN}} | {{CONE_INDEX}}
- **ME1 (Most Likely Threat):** `[{{ME1_BLAST_RADIUS}}]` {{ME1_SUMMARY}}
- **ME2 (Most Dangerous Threat):** `[{{ME2_BLAST_RADIUS}}]` {{ME2_SUMMARY}}

## 2. Mission & Effet Majeur (COMDIV Intent)

- **Mission:** {{MISSION}}
- **Effet Majeur:** {{EFFET_MAJEUR}}

## 3. Courses of Action (B5 + B6) & Wargaming Matrix (B2 vs. B5)

| Criterion | MA1 (Recommended) | MA2 (Alternative) | MA0 (Status Quo) |
| :--- | :--- | :--- | :--- |
| **Impact on Effet Majeur** | {{MA1_IMPACT}} | {{MA2_IMPACT}} | {{MA0_IMPACT}} |
| **Cost & Infra Envelope (B6)** | {{MA1_COST}} | {{MA2_COST}} | {{MA0_COST}} |
| **Resilience vs. ME1 / ME2 (B2)** | {{MA1_RESILIENCE}} | {{MA2_RESILIENCE}} | {{MA0_RESILIENCE}} |
| **Delivery Complexity & Risks** | {{MA1_COMPLEXITY}} | {{MA2_COMPLEXITY}} | {{MA0_COMPLEXITY}} |

## 4. Embedded Decision Points & Pre-Planned Variantes

| Decision Point | Quantitative Trigger | Pre-Planned Variante / Next Loop Action |
| :--- | :--- | :--- |
| **DP1 (Go / Pivot)** | {{DP1_TRIGGER}} | {{DP1_VARIANTE}} |
| **DP2 (Scale-Up)** | {{DP2_TRIGGER}} | {{DP2_VARIANTE}} |
| **DP3 (Stop / Kill)** | {{DP3_TRIGGER}} | {{DP3_VARIANTE}} |

## 5. B6 Governance Posture, Parent Contract Impact & COMDIV Decision

- **Infrastructure, Security & Compliance (B6):** {{B6_POSTURE}}
- **Parent Contract Impact:** {{PARENT_CONTRACT_IMPACT}}
- **COMDIV Verdict:** `{{COMDIV_DECISION}}` | **Selected Course of Action:** `{{SELECTED_MA}}`
- **Directives:** {{DIRECTIVES}}
