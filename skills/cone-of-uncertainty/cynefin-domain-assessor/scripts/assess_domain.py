#!/usr/bin/env python3
"""Cynefin Domain Assessor — Multi-Loop Pre-Flight Gate (v2 Option A)."""

import argparse
import json
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "ltv_database.db")
VALID_DOMAINS = ["Clear", "Complicated", "Complex", "Chaotic"]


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


def init_db(db_path):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cynefin_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loop_id TEXT NOT NULL DEFAULT 'top',
            name TEXT NOT NULL,
            domain TEXT NOT NULL,
            reason TEXT NOT NULL,
            metadata TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def log_assessment(db_path, loop_id, name, domain, reason, metadata=None):
    if domain not in VALID_DOMAINS:
        print(f"Error: Domain must be one of {VALID_DOMAINS}")
        sys.exit(1)

    conn = get_conn(db_path)
    cursor = conn.cursor()
    meta_json = json.dumps(metadata) if metadata else None

    cursor.execute(
        """
        INSERT INTO cynefin_assessments (loop_id, name, domain, reason, metadata)
        VALUES (?, ?, ?, ?, ?)
        """,
        (loop_id, name, domain, reason, meta_json),
    )

    conn.commit()
    print(f"Logged Cynefin assessment [{loop_id}]: '{name}' classified as '{domain}'.")
    conn.close()


def get_assessments(db_path, loop_id, all_loops=False):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    if all_loops:
        cursor.execute("SELECT loop_id, name, domain, reason, metadata, timestamp FROM cynefin_assessments ORDER BY timestamp DESC")
    else:
        cursor.execute(
            "SELECT loop_id, name, domain, reason, metadata, timestamp FROM cynefin_assessments WHERE loop_id = ? ORDER BY timestamp DESC",
            (loop_id,),
        )
    assessments = cursor.fetchall()

    if not assessments:
        print(f"No Cynefin assessments logged yet for loop '{loop_id}'.")
    else:
        print("--- Cynefin Domain Assessments ---")
        for a in assessments:
            print(f"[{a['timestamp']}] [{a['loop_id']}] {a['name']}")
            print(f"  Domain: {a['domain']}")
            print(f"  Reason: {a['reason']}")
            if a["metadata"]:
                print(f"  Metadata: {a['metadata']}")
            print("-" * 20)

    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Cynefin Domain Assessor Script")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to LTV SQLite database")
    parser.add_argument("--loop_id", default="top", help="Target loop ID (default: top)")
    parser.add_argument("--all_loops", action="store_true", help="List assessments across all loops")
    parser.add_argument("--action", choices=["log_assessment", "get_assessments"], required=True)
    parser.add_argument("--name", type=str, help="Name of the architectural challenge or market signal")
    parser.add_argument("--domain", type=str, choices=VALID_DOMAINS, help="Cynefin domain classification")
    parser.add_argument("--reason", type=str, help="Justification for the classification")
    parser.add_argument("--metadata", type=str, help="Optional metadata in JSON format")

    args = parser.parse_args()
    if getattr(args, "loop_id", None) and not getattr(args, "all_loops", False):
        validate_loop(args.db, args.loop_id)
    init_db(args.db)

    if args.action == "log_assessment":
        if not args.name or not args.domain or not args.reason:
            print("Error: --name, --domain, and --reason are required for log_assessment.")
            sys.exit(1)

        metadata_dict = None
        if args.metadata:
            try:
                metadata_dict = json.loads(args.metadata)
            except json.JSONDecodeError:
                print("Error: --metadata must be valid JSON.")
                sys.exit(1)

        log_assessment(args.db, args.loop_id, args.name, args.domain, args.reason, metadata_dict)

    elif args.action == "get_assessments":
        get_assessments(args.db, args.loop_id, args.all_loops)


if __name__ == "__main__":
    main()
