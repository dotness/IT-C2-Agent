#!/usr/bin/env python3
"""BPR Tracker — Priority Intelligence Requirements & Telemetry Signals."""

import argparse
import json
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "c2_state.db")
VALID_OPERATORS = ["<", "<=", ">", ">=", "=="]


def get_conn(db_path):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bprs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            domain TEXT NOT NULL,
            question TEXT NOT NULL,
            primary_sensor TEXT,
            node_point_name TEXT,
            metric_name TEXT,
            threshold_operator TEXT,
            threshold_value REAL,
            owner_on_trigger TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bpr_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bpr_code TEXT NOT NULL,
            metric_value REAL NOT NULL,
            unit TEXT,
            summary TEXT NOT NULL,
            source TEXT,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def add_bpr(db_path, args):
    if args.operator and args.operator not in VALID_OPERATORS:
        print(f"Error: --operator must be one of {VALID_OPERATORS}")
        sys.exit(1)

    meta_json = "{}"
    if args.metadata:
        try:
            meta_json = json.dumps(json.loads(args.metadata))
        except json.JSONDecodeError:
            print("Error: --metadata must be valid JSON.")
            sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO bprs (
                code, domain, question, primary_sensor, node_point_name,
                metric_name, threshold_operator, threshold_value, owner_on_trigger, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                args.code,
                args.domain,
                args.question,
                args.sensor or "",
                args.node_point or "",
                args.metric or "",
                args.operator or "",
                args.threshold,
                args.owner or "",
                meta_json,
            ),
        )
        conn.commit()
        print(f"BPR '{args.code}' ({args.domain}) registered successfully.")
    except sqlite3.IntegrityError:
        print(f"Error: BPR '{args.code}' already exists.")
        sys.exit(1)
    finally:
        conn.close()


def log_signal(db_path, args):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT code FROM bprs WHERE code = ?", (args.code,))
    if not cur.fetchone():
        conn.close()
        print(f"Error: BPR '{args.code}' not found.")
        sys.exit(1)

    cur.execute(
        """
        INSERT INTO bpr_signals (bpr_code, metric_value, unit, summary, source)
        VALUES (?, ?, ?, ?, ?)
        """,
        (args.code, args.value, args.unit or "", args.summary, args.source or ""),
    )
    conn.commit()
    conn.close()
    print(f"Logged signal for '{args.code}': {args.value}{args.unit or ''} ({args.summary}).")


def get_bprs(db_path, code=None):
    conn = get_conn(db_path)
    cur = conn.cursor()
    if code:
        cur.execute("SELECT * FROM bprs WHERE code = ?", (code,))
    else:
        cur.execute("SELECT * FROM bprs ORDER BY code ASC")
    rows = cur.fetchall()

    if not rows:
        print("No BPRs registered.")
        conn.close()
        return

    for row in rows:
        cur.execute(
            "SELECT metric_value, unit, summary, source, recorded_at FROM bpr_signals WHERE bpr_code = ? ORDER BY id DESC LIMIT 1",
            (row["code"],),
        )
        sig = cur.fetchone()
        latest = (
            f"{sig['metric_value']}{sig['unit']} ({sig['summary']}) [{sig['recorded_at']}]"
            if sig
            else "No signals logged"
        )
        threshold_str = (
            f"{row['metric_name']} {row['threshold_operator']} {row['threshold_value']}"
            if row["threshold_operator"] and row["threshold_value"] is not None
            else "Not set"
        )
        print(f"- {row['code']} [{row['domain']}] (Node: {row['node_point_name'] or 'N/A'})")
        print(f"  Question:  {row['question']}")
        print(f"  Threshold: {threshold_str} | Owner: {row['owner_on_trigger'] or 'N/A'}")
        print(f"  Latest:    {latest}")

    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Manage Priority Intelligence Requirements (BPRs)")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to C2 SQLite database")
    parser.add_argument("--action", required=True, choices=["add_bpr", "log_signal", "get_bprs"])
    parser.add_argument("--code", help="Unique BPR code (e.g., BPR-1)")
    parser.add_argument("--domain", help="IT domain for the BPR")
    parser.add_argument("--question", help="Core intelligence question")
    parser.add_argument("--sensor", help="Primary telemetry/intelligence sensor")
    parser.add_argument("--node_point", help="Linked LTV Node Point name")
    parser.add_argument("--metric", help="Quantitative metric name")
    parser.add_argument("--operator", help="Comparison operator (<, <=, >, >=, ==)")
    parser.add_argument("--threshold", type=float, help="Numeric threshold value")
    parser.add_argument("--owner", help="Owner on trigger (e.g., B5, B6)")
    parser.add_argument("--metadata", help="Optional JSON metadata")
    parser.add_argument("--value", type=float, help="Observed numeric metric value for log_signal")
    parser.add_argument("--unit", help="Unit for observed metric value")
    parser.add_argument("--summary", help="Summary of observed signal")
    parser.add_argument("--source", help="Source of observed signal")

    args = parser.parse_args()
    init_db(args.db)

    if args.action == "add_bpr":
        if not args.code or not args.domain or not args.question:
            print("Error: --code, --domain, and --question are required for add_bpr.")
            sys.exit(1)
        add_bpr(args.db, args)
    elif args.action == "log_signal":
        if not args.code or args.value is None or not args.summary:
            print("Error: --code, --value, and --summary are required for log_signal.")
            sys.exit(1)
        log_signal(args.db, args)
    elif args.action == "get_bprs":
        get_bprs(args.db, args.code)


if __name__ == "__main__":
    main()
