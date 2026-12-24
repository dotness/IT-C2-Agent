#!/usr/bin/env python3
"""Liaison Report Ingestor — Multi-Loop 5-Line CR de Liaison & No-Watermelon Rule Audit (v2 Option A)."""

import argparse
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "c2_state.db")
VALID_RAGS = ["GREEN", "AMBER", "RED"]
VALID_SEVERITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
NEGATIVE_VELOCITY_TERMS = ["bypass", "stalled", "stall", "regression", "outage", "blocked", "abandoned", "zero"]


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
        CREATE TABLE IF NOT EXISTS liaison_crs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loop_id TEXT NOT NULL DEFAULT 'top',
            team_id TEXT NOT NULL,
            opord_code TEXT,
            adoption_ground_truth TEXT NOT NULL,
            adoption_pct REAL,
            velocity_signal TEXT NOT NULL,
            top_blocker TEXT NOT NULL,
            blocker_severity TEXT NOT NULL,
            shadow_it_signal TEXT,
            readiness_rag TEXT NOT NULL,
            justification TEXT NOT NULL,
            watermelon_flag INTEGER DEFAULT 0,
            watermelon_reason TEXT,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    ensure_column(cur, "liaison_crs", "loop_id", "TEXT NOT NULL DEFAULT 'top'")
    conn.commit()
    conn.close()


def check_watermelon(rag, adoption_pct, blocker_severity, velocity_signal):
    reasons = []
    if rag == "GREEN":
        if adoption_pct is not None and adoption_pct < 25.0:
            reasons.append(f"GREEN reported despite low adoption ({adoption_pct}%)")
        if blocker_severity in ("HIGH", "CRITICAL"):
            reasons.append(f"GREEN reported despite {blocker_severity} operational blocker")
        vel_lower = (velocity_signal or "").lower()
        hit_terms = [t for t in NEGATIVE_VELOCITY_TERMS if t in vel_lower]
        if hit_terms:
            reasons.append(f"GREEN reported despite negative velocity signal ({', '.join(hit_terms)})")
    return (1 if reasons else 0), "; ".join(reasons)


def submit_cr(db_path, args):
    rag = args.rag.upper()
    sev = (args.blocker_severity or "MEDIUM").upper()
    if rag not in VALID_RAGS:
        print(f"Error: --rag must be one of {VALID_RAGS}")
        sys.exit(1)
    if sev not in VALID_SEVERITIES:
        print(f"Error: --blocker_severity must be one of {VALID_SEVERITIES}")
        sys.exit(1)

    wf_flag, wf_reason = check_watermelon(rag, args.adoption_pct, sev, args.velocity)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO liaison_crs (
            loop_id, team_id, opord_code, adoption_ground_truth, adoption_pct,
            velocity_signal, top_blocker, blocker_severity, shadow_it_signal,
            readiness_rag, justification, watermelon_flag, watermelon_reason
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            args.loop_id,
            args.team,
            args.opord or "",
            args.adoption,
            args.adoption_pct,
            args.velocity,
            args.blocker,
            sev,
            args.shadow_it or "None observed",
            rag,
            args.justification,
            wf_flag,
            wf_reason,
        ),
    )
    cr_id = cur.lastrowid
    conn.commit()
    conn.close()

    print(f"CR de Liaison #{cr_id} logged for team '{args.team}' in loop '{args.loop_id}' [RAG: {rag}].")
    if wf_flag:
        print(f"WATERMELON ANOMALY DETECTED: {wf_reason}")


def audit_watermelon(db_path, opord_code=None, loop_id=None):
    conn = get_conn(db_path)
    cur = conn.cursor()
    query = "SELECT * FROM liaison_crs WHERE watermelon_flag = 1"
    params = []
    if loop_id:
        query += " AND loop_id = ?"
        params.append(loop_id)
    if opord_code:
        query += " AND opord_code = ?"
        params.append(opord_code)
    query += " ORDER BY id DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    if not rows:
        print("No-Watermelon Audit: CLEAN (0 anomalies detected).")
        return

    print(f"No-Watermelon Audit: {len(rows)} ANOMALY(IES) DETECTED — Escalate to B2:")
    for r in rows:
        print(
            f"- CR #{r['id']} [{r['loop_id']}] | Team: {r['team_id']} | "
            f"OPORD: {r['opord_code'] or 'N/A'} | RAG: {r['readiness_rag']}"
        )
        print(f"  Reason: {r['watermelon_reason']}")


def get_crs(db_path, opord_code=None, team=None, loop_id=None):
    conn = get_conn(db_path)
    cur = conn.cursor()
    query = "SELECT * FROM liaison_crs WHERE 1=1"
    params = []
    if loop_id:
        query += " AND loop_id = ?"
        params.append(loop_id)
    if opord_code:
        query += " AND opord_code = ?"
        params.append(opord_code)
    if team:
        query += " AND team_id = ?"
        params.append(team)
    query += " ORDER BY id DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    if not rows:
        print("No CR de Liaison reports found.")
        return

    for r in rows:
        flag_str = f" [WATERMELON: {r['watermelon_reason']}]" if r["watermelon_flag"] else ""
        print(f"- CR #{r['id']} [{r['loop_id']} / {r['team_id']}] OPORD={r['opord_code'] or 'N/A'} RAG={r['readiness_rag']}{flag_str}")
        print(f"  1. Adoption:  {r['adoption_ground_truth']}")
        print(f"  2. Velocity:  {r['velocity_signal']}")
        print(f"  3. Blocker:   {r['top_blocker']} (Severity: {r['blocker_severity']})")
        print(f"  4. Shadow IT: {r['shadow_it_signal']}")
        print(f"  5. Readiness: {r['readiness_rag']} — {r['justification']}")


def main():
    parser = argparse.ArgumentParser(description="Ingest Multi-Loop 5-Line CR de Liaison & Audit No-Watermelon Rule")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to C2 SQLite database")
    parser.add_argument("--loop_id", default="top", help="Target loop ID (default: top)")
    parser.add_argument("--all_loops", action="store_true", help="Include all loops on audit/get")
    parser.add_argument("--action", required=True, choices=["submit_cr", "audit_watermelon", "get_crs"])
    parser.add_argument("--team", help="IT team or domain identifier")
    parser.add_argument("--opord", help="Related OPORD code (optional)")
    parser.add_argument("--adoption", help="Line 1: Ground-truth adoption description")
    parser.add_argument("--adoption_pct", type=float, help="Numeric active adoption percentage (0-100)")
    parser.add_argument("--velocity", help="Line 2: Measurable velocity outcome")
    parser.add_argument("--blocker", help="Line 3: Top operational blocker")
    parser.add_argument("--blocker_severity", default="MEDIUM", help="LOW, MEDIUM, HIGH, or CRITICAL")
    parser.add_argument("--shadow_it", help="Line 4: Shadow IT or market signal")
    parser.add_argument("--rag", help="Line 5: GREEN, AMBER, or RED")
    parser.add_argument("--justification", help="Line 5: Evidence-based justification")

    args = parser.parse_args()
    if getattr(args, "loop_id", None) and not getattr(args, "all_loops", False):
        validate_loop(args.db, args.loop_id)
    init_db(args.db)
    scope_loop = None if args.all_loops else args.loop_id

    if args.action == "submit_cr":
        required = [args.team, args.adoption, args.velocity, args.blocker, args.rag, args.justification]
        if any(v is None for v in required):
            print("Error: --team, --adoption, --velocity, --blocker, --rag, and --justification are required.")
            sys.exit(1)
        submit_cr(args.db, args)
    elif args.action == "audit_watermelon":
        audit_watermelon(args.db, args.opord, scope_loop)
    elif args.action == "get_crs":
        get_crs(args.db, args.opord, args.team, scope_loop)


if __name__ == "__main__":
    main()
