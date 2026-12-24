#!/usr/bin/env python3
"""MEDO OPORD Builder — Multi-Loop 1-Page Decision Report Generator & COMDIV Sign-Off Gate (v2 Option A)."""

import argparse
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "c2_state.db")
VALID_TRIGGERS = ["EFFET_MAJEUR", "INTELLIGENCE", "DP_TRIGGER", "CHILD_ESCALATION", "PARENT_DIRECTIVE"]
VALID_DECISIONS = ["APPROVED", "REWORK", "REJECTED"]
VALID_STATUSES = ["DRAFT", "ACTIVE", "REWORK", "REJECTED", "SUPERSEDED", "REWORK_REQUIRED"]
VALID_DPS = ["DP1", "DP2", "DP3"]
VALID_OPERATORS = ["<", "<=", ">", ">=", "=="]


def validate_loop(anchor_db, loop_id):
    """App-level referential check: once a loop registry exists, reject unknown/archived loop_ids.

    'top' is always allowed (v1 compatibility). If no registry is present yet, validation is skipped.
    """
    if loop_id == "top":
        return
    anchor = os.path.abspath(anchor_db)
    candidates = [anchor, os.path.join(os.path.dirname(anchor), "c2_state.db")]
    for path in candidates:
        if not os.path.exists(path):
            continue
        conn = sqlite3.connect(path)
        try:
            has = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='loops'").fetchone()
            if not has:
                continue
            if conn.execute("SELECT COUNT(*) FROM loops").fetchone()[0] == 0:
                return
            row = conn.execute("SELECT status FROM loops WHERE loop_id = ?", (loop_id,)).fetchone()
        finally:
            conn.close()
        if row is None:
            print(f"Error: Unknown loop_id '{loop_id}'. Register it first via loop-registry --action add_loop.")
            sys.exit(1)
        if row[0] == "ARCHIVED":
            print(f"Error: Loop '{loop_id}' is ARCHIVED and cannot accept new data.")
            sys.exit(1)
        return


def get_conn(db_path):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_column(cur, table, col_name, col_def):
    cur.execute(f"PRAGMA table_info({table})")
    cols = {r["name"] for r in cur.fetchall()}
    if col_name not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")


def init_db(db_path):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS opords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loop_id TEXT NOT NULL DEFAULT 'top',
            parent_opord_code TEXT DEFAULT '',
            opord_code TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            trigger_type TEXT NOT NULL,
            trigger_summary TEXT NOT NULL,
            comdiv_role TEXT DEFAULT 'IT Executive Lead',
            node_points TEXT NOT NULL,
            baseline TEXT NOT NULL,
            cynefin_domain TEXT NOT NULL,
            cone_index TEXT NOT NULL,
            mission TEXT NOT NULL,
            effet_majeur TEXT NOT NULL,
            b6_posture TEXT DEFAULT 'Pending B6 evaluation',
            parent_contract_impact TEXT DEFAULT 'Within contracted envelope',
            status TEXT DEFAULT 'DRAFT',
            comdiv_decision TEXT DEFAULT 'PENDING',
            selected_ma TEXT DEFAULT '',
            directives TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS decision_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            opord_code TEXT NOT NULL,
            dp_code TEXT NOT NULL,
            dp_name TEXT NOT NULL,
            bpr_code TEXT,
            metric_name TEXT NOT NULL,
            operator TEXT NOT NULL,
            threshold_value REAL NOT NULL,
            variante_action TEXT NOT NULL,
            status TEXT DEFAULT 'ARMED',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(opord_code, dp_code)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS threats_me (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            opord_code TEXT NOT NULL,
            threat_type TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            bpr_code TEXT,
            severity TEXT DEFAULT 'HIGH',
            blast_radius TEXT DEFAULT 'LOCAL',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(opord_code, threat_type)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS coa_mas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            opord_code TEXT NOT NULL,
            ma_code TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            impact_effet_majeur TEXT NOT NULL,
            cost_infra_b6 TEXT NOT NULL,
            delivery_complexity TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(opord_code, ma_code)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS wargame_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            opord_code TEXT NOT NULL,
            ma_code TEXT NOT NULL,
            threat_type TEXT NOT NULL,
            resilience_rating TEXT NOT NULL,
            failure_modes TEXT NOT NULL,
            mitigation_notes TEXT,
            scored_by TEXT DEFAULT 'b2-intelligence',
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(opord_code, ma_code, threat_type)
        )
    """)
    ensure_column(cur, "opords", "loop_id", "TEXT NOT NULL DEFAULT 'top'")
    ensure_column(cur, "opords", "parent_opord_code", "TEXT DEFAULT ''")
    ensure_column(cur, "opords", "parent_contract_impact", "TEXT DEFAULT 'Within contracted envelope'")
    ensure_column(cur, "threats_me", "blast_radius", "TEXT DEFAULT 'LOCAL'")
    conn.commit()
    conn.close()


def create_opord(db_path, args):
    ttype = args.trigger_type.upper()
    if ttype not in VALID_TRIGGERS:
        print(f"Error: --trigger_type must be one of {VALID_TRIGGERS}")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO opords (
            loop_id, parent_opord_code, opord_code, title, trigger_type, trigger_summary, comdiv_role,
            node_points, baseline, cynefin_domain, cone_index, mission, effet_majeur, parent_contract_impact
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(opord_code) DO UPDATE SET
            loop_id = excluded.loop_id,
            parent_opord_code = excluded.parent_opord_code,
            title = excluded.title,
            trigger_type = excluded.trigger_type,
            trigger_summary = excluded.trigger_summary,
            comdiv_role = excluded.comdiv_role,
            node_points = excluded.node_points,
            baseline = excluded.baseline,
            cynefin_domain = excluded.cynefin_domain,
            cone_index = excluded.cone_index,
            mission = excluded.mission,
            effet_majeur = excluded.effet_majeur,
            parent_contract_impact = excluded.parent_contract_impact,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            args.loop_id,
            args.parent_opord or "",
            args.opord,
            args.title,
            ttype,
            args.trigger_summary,
            args.comdiv_role or "IT Executive Lead",
            args.node_points,
            args.baseline,
            args.cynefin,
            args.cone_index,
            args.mission,
            args.effet_majeur,
            args.parent_impact or "Within contracted envelope",
        ),
    )
    conn.commit()
    conn.close()
    print(f"Draft OPORD '{args.opord}' ({args.title}) saved in loop '{args.loop_id}'.")


def update_b6_posture(db_path, opord_code, b6_posture):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "UPDATE opords SET b6_posture = ?, updated_at = CURRENT_TIMESTAMP WHERE opord_code = ?",
        (b6_posture, opord_code),
    )
    if cur.rowcount == 0:
        conn.close()
        print(f"Error: OPORD '{opord_code}' not found.")
        sys.exit(1)
    conn.commit()
    conn.close()
    print(f"B6 governance posture updated for '{opord_code}'.")


def attach_dp(db_path, args):
    dp_code = args.dp_code.upper()
    if dp_code not in VALID_DPS:
        print(f"Error: --dp_code must be one of {VALID_DPS}")
        sys.exit(1)
    if args.operator not in VALID_OPERATORS:
        print(f"Error: --operator must be one of {VALID_OPERATORS}")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM opords WHERE opord_code = ?", (args.opord,))
    if not cur.fetchone():
        conn.close()
        print(f"Error: OPORD '{args.opord}' not found.")
        sys.exit(1)

    cur.execute(
        """
        INSERT INTO decision_points (
            opord_code, dp_code, dp_name, bpr_code, metric_name,
            operator, threshold_value, variante_action
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(opord_code, dp_code) DO UPDATE SET
            dp_name = excluded.dp_name,
            bpr_code = excluded.bpr_code,
            metric_name = excluded.metric_name,
            operator = excluded.operator,
            threshold_value = excluded.threshold_value,
            variante_action = excluded.variante_action
        """,
        (
            args.opord,
            dp_code,
            args.dp_name,
            args.bpr or "",
            args.metric,
            args.operator,
            args.threshold,
            args.variante,
        ),
    )
    conn.commit()
    conn.close()
    print(f"Decision Point '{dp_code}' ({args.dp_name}) attached to '{args.opord}'.")


def set_decision(db_path, args):
    decision = args.decision.upper()
    if decision not in VALID_DECISIONS:
        print(f"Error: --decision must be one of {VALID_DECISIONS}")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT cynefin_domain, loop_id FROM opords WHERE opord_code = ?", (args.opord,))
    row = cur.fetchone()
    if not row:
        conn.close()
        print(f"Error: OPORD '{args.opord}' not found.")
        sys.exit(1)

    selected_ma = (args.selected_ma or "").upper()
    if decision == "APPROVED":
        if not selected_ma and row["cynefin_domain"] != "Clear":
            conn.close()
            print("Error: --selected_ma is required when approving a non-Clear OPORD.")
            sys.exit(1)
        if row["cynefin_domain"] != "Clear":
            cur.execute(
                "SELECT COUNT(*) AS cnt FROM wargame_scores WHERE opord_code = ? AND ma_code = ?",
                (args.opord, selected_ma),
            )
            if cur.fetchone()["cnt"] == 0:
                conn.close()
                print(
                    f"Error: Cannot approve '{args.opord}' ({selected_ma}) — no B2 vs. B5 wargaming scores found. "
                    "Run threat-wargamer --action score_confrontation first."
                )
                sys.exit(1)
        new_status = "ACTIVE"
    elif decision == "REWORK":
        new_status = "REWORK"
    else:
        new_status = "REJECTED"

    cur.execute(
        """
        UPDATE opords
        SET status = ?, comdiv_decision = ?, selected_ma = ?, directives = ?, updated_at = CURRENT_TIMESTAMP
        WHERE opord_code = ?
        """,
        (new_status, decision, selected_ma, args.directives or "", args.opord),
    )
    conn.commit()
    conn.close()
    print(
        f"COMDIV decision recorded for '{args.opord}' [{row['loop_id']}]: "
        f"{decision} (Selected MA: {selected_ma or 'N/A'}, Status: {new_status})."
    )


def set_status(db_path, opord_code, new_status):
    st = new_status.upper()
    if st not in VALID_STATUSES:
        print(f"Error: --status must be one of {VALID_STATUSES}")
        sys.exit(1)
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "UPDATE opords SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE opord_code = ?",
        (st, opord_code),
    )
    if cur.rowcount == 0:
        conn.close()
        print(f"Error: OPORD '{opord_code}' not found.")
        sys.exit(1)
    conn.commit()
    conn.close()
    print(f"OPORD '{opord_code}' status updated to '{st}'.")


def render_opord(db_path, opord_code, output_path=None):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT * FROM opords WHERE opord_code = ?", (opord_code,))
    op = cur.fetchone()
    if not op:
        conn.close()
        print(f"Error: OPORD '{opord_code}' not found.")
        sys.exit(1)

    cur.execute("SELECT * FROM threats_me WHERE opord_code = ? ORDER BY threat_type ASC", (opord_code,))
    threats = {r["threat_type"]: r for r in cur.fetchall()}

    cur.execute("SELECT * FROM coa_mas WHERE opord_code = ? ORDER BY ma_code ASC", (opord_code,))
    mas = {r["ma_code"]: r for r in cur.fetchall()}

    cur.execute("SELECT * FROM wargame_scores WHERE opord_code = ?", (opord_code,))
    scores = {(r["ma_code"], r["threat_type"]): r for r in cur.fetchall()}

    cur.execute("SELECT * FROM decision_points WHERE opord_code = ? ORDER BY dp_code ASC", (opord_code,))
    dps = cur.fetchall()
    conn.close()

    ma_order = [m for m in ["MA1", "MA2", "MA0"] if m in mas] or list(mas.keys())

    def fmt_resilience(ma_code):
        parts = []
        for tt in ["ME1", "ME2"]:
            sc = scores.get((ma_code, tt))
            if sc:
                parts.append(f"{tt}: {sc['resilience_rating']} ({sc['failure_modes']})")
            else:
                parts.append(f"{tt}: UNSCORED")
        return "; ".join(parts)

    def fmt_threat(tt):
        if tt not in threats:
            return "Not defined"
        t = threats[tt]
        return f"[{t['blast_radius']}] {t['title']} — {t['description']}"

    lines = [
        f"# DECISION REPORT / {op['opord_code']}: {op['title']}",
        "",
        f"- **Loop:** `{op['loop_id']}` | **Parent OPORD:** `{op['parent_opord_code'] or 'Root / None'}`",
        f"- **Trigger:** `{op['trigger_type']}` — {op['trigger_summary']}",
        f"- **Decision Authority (COMDIV):** {op['comdiv_role']} | **Author (B5):** `b5-planner`",
        f"- **Target LTV Node Point(s):** {op['node_points']}",
        f"- **Status:** `{op['status']}` | **COMDIV Verdict:** `{op['comdiv_decision']}`",
        "",
        "---",
        "",
        "## 1. Situation & B2 Intelligence (Cone-of-Uncertainty)",
        "",
        f"- **Operational Baseline:** {op['baseline']}",
        f"- **Cynefin Domain & Cone Index:** {op['cynefin_domain']} | {op['cone_index']}",
        f"- **ME1 (Most Likely):** {fmt_threat('ME1')}",
        f"- **ME2 (Most Dangerous):** {fmt_threat('ME2')}",
        "",
        "## 2. Mission & Effet Majeur (COMDIV Intent)",
        "",
        f"- **Mission:** {op['mission']}",
        f"- **Effet Majeur:** {op['effet_majeur']}",
        "",
        "## 3. Courses of Action (B5 + B6) & Wargaming Matrix (B2 vs. B5)",
        "",
    ]

    if ma_order:
        header = "| Criterion | " + " | ".join(f"{m}: {mas[m]['title']}" for m in ma_order) + " |"
        sep = "| :--- | " + " | ".join(":---" for _ in ma_order) + " |"
        r_impact = "| **Impact on Effet Majeur** | " + " | ".join(mas[m]["impact_effet_majeur"] for m in ma_order) + " |"
        r_cost = "| **Cost & Infra (B6)** | " + " | ".join(mas[m]["cost_infra_b6"] for m in ma_order) + " |"
        r_res = "| **Resilience vs. ME1 / ME2 (B2)** | " + " | ".join(fmt_resilience(m) for m in ma_order) + " |"
        r_comp = "| **Delivery Complexity** | " + " | ".join(mas[m]["delivery_complexity"] for m in ma_order) + " |"
        lines.extend([header, sep, r_impact, r_cost, r_res, r_comp, ""])
    else:
        lines.extend(["*No Courses of Action registered yet.*", ""])

    lines.extend([
        "## 4. Embedded Decision Points & Pre-Planned Variantes",
        "",
        "| Decision Point | Quantitative Trigger | Pre-Planned Variante / Next Loop Action | Status |",
        "| :--- | :--- | :--- | :--- |",
    ])
    if dps:
        for dp in dps:
            trig = f"`{dp['metric_name']} {dp['operator']} {dp['threshold_value']}` (BPR: {dp['bpr_code'] or 'N/A'})"
            lines.append(f"| **{dp['dp_code']} ({dp['dp_name']})** | {trig} | {dp['variante_action']} | `{dp['status']}` |")
    else:
        lines.append("| *None* | — | — | — |")

    lines.extend([
        "",
        "## 5. B6 Governance Posture, Parent Contract Impact & COMDIV Sign-Off",
        "",
        f"- **Infrastructure, Security & Compliance (B6):** {op['b6_posture']}",
        f"- **Parent Contract Impact:** {op['parent_contract_impact']}",
        f"- **COMDIV Verdict:** `{op['comdiv_decision']}` | **Selected MA:** `{op['selected_ma'] or 'Pending'}`",
        f"- **Directives:** {op['directives'] or 'None'}",
        "",
    ])

    rendered = "\n".join(lines)
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(rendered)
        print(f"Decision Report rendered to '{output_path}'.")
    else:
        print(rendered)


def main():
    parser = argparse.ArgumentParser(description="Build & Render Multi-Loop 1-Page MEDO Decision Reports (OPORDs)")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to C2 SQLite database")
    parser.add_argument("--loop_id", default="top", help="Target loop ID (default: top)")
    parser.add_argument(
        "--action",
        required=True,
        choices=["create_opord", "update_b6_posture", "attach_dp", "set_decision", "set_status", "render_opord"],
    )
    parser.add_argument("--opord", required=True, help="Unique OPORD code (e.g., OPORD-2026-01)")
    parser.add_argument("--parent_opord", help="Parent OPORD code authorizing this loop")
    parser.add_argument("--parent_impact", help="Assessment of impact on active parent loop_contracts")
    parser.add_argument("--title", help="Initiative title")
    parser.add_argument("--trigger_type", help="EFFET_MAJEUR, INTELLIGENCE, DP_TRIGGER, CHILD_ESCALATION, or PARENT_DIRECTIVE")
    parser.add_argument("--trigger_summary", help="Summary of the triggering event")
    parser.add_argument("--comdiv_role", help="Human decision authority title")
    parser.add_argument("--node_points", help="Target LTV Node Point(s)")
    parser.add_argument("--baseline", help="Verified operational baseline")
    parser.add_argument("--cynefin", help="Cynefin domain classification")
    parser.add_argument("--cone_index", help="Cone-of-Uncertainty variance/confidence index")
    parser.add_argument("--mission", help="Mission statement")
    parser.add_argument("--effet_majeur", help="Single decisive effect")
    parser.add_argument("--b6_posture", help="B6 infrastructure, security & compliance posture")
    parser.add_argument("--dp_code", help="DP1, DP2, or DP3")
    parser.add_argument("--dp_name", help="Decision Point label (e.g., Go / Pivot)")
    parser.add_argument("--bpr", help="Linked BPR code")
    parser.add_argument("--metric", help="Quantitative metric name")
    parser.add_argument("--operator", help="Comparison operator (<, <=, >, >=, ==)")
    parser.add_argument("--threshold", type=float, help="Numeric threshold value")
    parser.add_argument("--variante", help="Pre-planned Variante / next loop action")
    parser.add_argument("--decision", help="APPROVED, REWORK, or REJECTED")
    parser.add_argument("--status", help="Target OPORD status for set_status (e.g., SUPERSEDED, REWORK_REQUIRED)")
    parser.add_argument("--selected_ma", help="Selected MA code (e.g., MA1)")
    parser.add_argument("--directives", help="Special COMDIV directives")
    parser.add_argument("--output", help="Optional Markdown file path to write rendered OPORD")

    args = parser.parse_args()
    if getattr(args, "loop_id", None) and not getattr(args, "all_loops", False):
        validate_loop(args.db, args.loop_id)
    init_db(args.db)

    if args.action == "create_opord":
        required = [
            args.title, args.trigger_type, args.trigger_summary, args.node_points,
            args.baseline, args.cynefin, args.cone_index, args.mission, args.effet_majeur,
        ]
        if any(v is None for v in required):
            print("Error: Missing required arguments for create_opord.")
            sys.exit(1)
        create_opord(args.db, args)
    elif args.action == "update_b6_posture":
        if not args.b6_posture:
            print("Error: --b6_posture is required.")
            sys.exit(1)
        update_b6_posture(args.db, args.opord, args.b6_posture)
    elif args.action == "attach_dp":
        required = [args.dp_code, args.dp_name, args.metric, args.operator, args.threshold, args.variante]
        if any(v is None for v in required):
            print("Error: --dp_code, --dp_name, --metric, --operator, --threshold, and --variante are required.")
            sys.exit(1)
        attach_dp(args.db, args)
    elif args.action == "set_decision":
        if not args.decision:
            print("Error: --decision is required.")
            sys.exit(1)
        set_decision(args.db, args)
    elif args.action == "set_status":
        if not args.status:
            print("Error: --status is required.")
            sys.exit(1)
        set_status(args.db, args.opord, args.status)
    elif args.action == "render_opord":
        render_opord(args.db, args.opord, args.output)


if __name__ == "__main__":
    main()
