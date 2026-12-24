#!/usr/bin/env python3
"""Threat Wargamer — Multi-Loop ME1/ME2 Threat Modeling & B2 vs. B5 COA Confrontation (v2 Option A)."""

import argparse
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "c2_state.db")
VALID_THREATS = ["ME1", "ME2"]
VALID_MAS = ["MA0", "MA1", "MA2", "MA3"]
VALID_RESILIENCE = ["NONE", "WEAK", "MODERATE", "STRONG"]
VALID_BLAST_RADIUS = ["LOCAL", "CROSS_DOMAIN"]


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
    ensure_column(cur, "threats_me", "blast_radius", "TEXT DEFAULT 'LOCAL'")
    conn.commit()
    conn.close()


def define_threat(db_path, args):
    ttype = args.threat_type.upper()
    if ttype not in VALID_THREATS:
        print(f"Error: --threat_type must be one of {VALID_THREATS}")
        sys.exit(1)

    blast = (args.blast_radius or "LOCAL").upper()
    if blast not in VALID_BLAST_RADIUS:
        print(f"Error: --blast_radius must be one of {VALID_BLAST_RADIUS}")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO threats_me (opord_code, threat_type, title, description, bpr_code, severity, blast_radius)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(opord_code, threat_type) DO UPDATE SET
            title = excluded.title,
            description = excluded.description,
            bpr_code = excluded.bpr_code,
            severity = excluded.severity,
            blast_radius = excluded.blast_radius
        """,
        (args.opord, ttype, args.title, args.description, args.bpr or "", (args.severity or "HIGH").upper(), blast),
    )
    conn.commit()
    conn.close()
    print(f"Threat '{ttype}' [{blast}] saved for '{args.opord}': {args.title}.")


def add_coa(db_path, args):
    ma = args.ma_code.upper()
    if ma not in VALID_MAS:
        print(f"Error: --ma_code must be one of {VALID_MAS}")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO coa_mas (
            opord_code, ma_code, title, description,
            impact_effet_majeur, cost_infra_b6, delivery_complexity
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(opord_code, ma_code) DO UPDATE SET
            title = excluded.title,
            description = excluded.description,
            impact_effet_majeur = excluded.impact_effet_majeur,
            cost_infra_b6 = excluded.cost_infra_b6,
            delivery_complexity = excluded.delivery_complexity
        """,
        (args.opord, ma, args.title, args.description, args.impact, args.cost, args.complexity),
    )
    conn.commit()
    conn.close()
    print(f"Course of Action '{ma}' saved for '{args.opord}': {args.title}.")


def score_confrontation(db_path, args):
    ma = args.ma_code.upper()
    ttype = args.threat_type.upper()
    res = args.resilience.upper()
    if ma not in VALID_MAS:
        print(f"Error: --ma_code must be one of {VALID_MAS}")
        sys.exit(1)
    if ttype not in VALID_THREATS:
        print(f"Error: --threat_type must be one of {VALID_THREATS}")
        sys.exit(1)
    if res not in VALID_RESILIENCE:
        print(f"Error: --resilience must be one of {VALID_RESILIENCE}")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM coa_mas WHERE opord_code = ? AND ma_code = ?", (args.opord, ma))
    if not cur.fetchone():
        conn.close()
        print(f"Error: COA '{ma}' not found for '{args.opord}'. Add it first.")
        sys.exit(1)

    cur.execute("SELECT 1 FROM threats_me WHERE opord_code = ? AND threat_type = ?", (args.opord, ttype))
    if not cur.fetchone():
        conn.close()
        print(f"Error: Threat '{ttype}' not found for '{args.opord}'. Define it first.")
        sys.exit(1)

    cur.execute(
        """
        INSERT INTO wargame_scores (
            opord_code, ma_code, threat_type, resilience_rating,
            failure_modes, mitigation_notes, scored_by
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(opord_code, ma_code, threat_type) DO UPDATE SET
            resilience_rating = excluded.resilience_rating,
            failure_modes = excluded.failure_modes,
            mitigation_notes = excluded.mitigation_notes,
            scored_by = excluded.scored_by,
            recorded_at = CURRENT_TIMESTAMP
        """,
        (args.opord, ma, ttype, res, args.failure_modes, args.mitigation or "", args.scored_by or "b2-intelligence"),
    )
    conn.commit()
    conn.close()
    print(f"Wargame scored for '{args.opord}': {ma} vs {ttype} => {res}.")


def get_matrix(db_path, opord_code):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT * FROM threats_me WHERE opord_code = ? ORDER BY threat_type ASC", (opord_code,))
    threats = cur.fetchall()
    cur.execute("SELECT * FROM coa_mas WHERE opord_code = ? ORDER BY ma_code ASC", (opord_code,))
    mas = cur.fetchall()
    cur.execute("SELECT * FROM wargame_scores WHERE opord_code = ?", (opord_code,))
    scores = {(r["ma_code"], r["threat_type"]): r for r in cur.fetchall()}
    conn.close()

    print(f"=== Wargaming Matrix for {opord_code} ===")
    print("Threats:")
    for t in threats:
        print(f"  - {t['threat_type']} [{t['severity']} / {t['blast_radius']}]: {t['title']} — {t['description']}")

    print("\nCourses of Action & Confrontation:")
    for m in mas:
        print(f"  * {m['ma_code']}: {m['title']}")
        print(f"    Impact:     {m['impact_effet_majeur']}")
        print(f"    Cost/Infra: {m['cost_infra_b6']}")
        print(f"    Complexity: {m['delivery_complexity']}")
        for tt in VALID_THREATS:
            sc = scores.get((m["ma_code"], tt))
            if sc:
                print(f"    vs {tt}: {sc['resilience_rating']} | Failure: {sc['failure_modes']} | Mitigation: {sc['mitigation_notes']}")
            else:
                print(f"    vs {tt}: [UNSCORED]")


def main():
    parser = argparse.ArgumentParser(description="ME1/ME2 Threat Modeling & B2 vs. B5 Wargaming")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to C2 SQLite database")
    parser.add_argument(
        "--action",
        required=True,
        choices=["define_threat", "add_coa", "score_confrontation", "get_matrix"],
    )
    parser.add_argument("--opord", required=True, help="OPORD code (e.g., OPORD-2026-01)")
    parser.add_argument("--threat_type", help="ME1 or ME2")
    parser.add_argument("--title", help="Threat or COA title")
    parser.add_argument("--description", help="Threat or COA description")
    parser.add_argument("--bpr", help="Linked BPR code")
    parser.add_argument("--severity", default="HIGH", help="Threat severity")
    parser.add_argument("--blast_radius", default="LOCAL", help="LOCAL or CROSS_DOMAIN")
    parser.add_argument("--ma_code", help="MA1, MA2, MA0, or MA3")
    parser.add_argument("--impact", help="Impact on Effet Majeur")
    parser.add_argument("--cost", help="B6 cost & infrastructure envelope")
    parser.add_argument("--complexity", help="Delivery complexity & risks")
    parser.add_argument("--resilience", help="NONE, WEAK, MODERATE, or STRONG")
    parser.add_argument("--failure_modes", help="Identified failure modes during wargaming")
    parser.add_argument("--mitigation", help="Recommended mitigation or Variante")
    parser.add_argument("--scored_by", default="b2-intelligence", help="Scoring sub-agent")

    args = parser.parse_args()
    init_db(args.db)

    if args.action == "define_threat":
        if not args.threat_type or not args.title or not args.description:
            print("Error: --threat_type, --title, and --description are required.")
            sys.exit(1)
        define_threat(args.db, args)
    elif args.action == "add_coa":
        required = [args.ma_code, args.title, args.description, args.impact, args.cost, args.complexity]
        if any(v is None for v in required):
            print("Error: --ma_code, --title, --description, --impact, --cost, and --complexity are required.")
            sys.exit(1)
        add_coa(args.db, args)
    elif args.action == "score_confrontation":
        required = [args.ma_code, args.threat_type, args.resilience, args.failure_modes]
        if any(v is None for v in required):
            print("Error: --ma_code, --threat_type, --resilience, and --failure_modes are required.")
            sys.exit(1)
        score_confrontation(args.db, args)
    elif args.action == "get_matrix":
        get_matrix(args.db, args.opord)


if __name__ == "__main__":
    main()
