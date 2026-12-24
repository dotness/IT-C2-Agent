#!/usr/bin/env python3
"""False Cone Detector — Multi-Loop Hype Filtering with Governed Global Promotion (v2 Option A)."""

import argparse
import json
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "ltv_database.db")
VALID_GLOBAL_STATUSES = ["LOCAL", "PROPOSED", "CONFIRMED"]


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
        CREATE TABLE IF NOT EXISTS false_cones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loop_id TEXT NOT NULL DEFAULT 'top',
            name TEXT NOT NULL,
            reason TEXT,
            global_status TEXT DEFAULT 'LOCAL',
            metadata JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(loop_id, name)
        )
    """)
    conn.commit()
    conn.close()


def log_cone(db_path, loop_id, name, reason, propose_global=False, confirm_global=False, metadata=None):
    if confirm_global and loop_id != "top":
        print("Error: Only loop_id='top' B2 may directly log a CONFIRMED global False Cone. Use --propose_global instead.")
        sys.exit(1)

    global_status = "CONFIRMED" if confirm_global else ("PROPOSED" if propose_global else "LOCAL")

    conn = get_conn(db_path)
    cursor = conn.cursor()
    metadata_json = json.dumps(metadata) if metadata else "{}"
    try:
        cursor.execute(
            """
            INSERT INTO false_cones (loop_id, name, reason, global_status, metadata)
            VALUES (?, ?, ?, ?, ?)
            """,
            (loop_id, name, reason, global_status, metadata_json),
        )
        conn.commit()
        print(f"False Cone '{name}' logged in loop '{loop_id}' [Global: {global_status}].")
    except sqlite3.IntegrityError:
        print(f"Error: False Cone '{name}' already exists in loop '{loop_id}'.")
        sys.exit(1)
    finally:
        conn.close()


def confirm_global_cone(db_path, loop_id, name, source_loop=None):
    if loop_id != "top":
        print("Error: Only loop_id='top' B2 may confirm a global False Cone.")
        sys.exit(1)

    conn = get_conn(db_path)
    cursor = conn.cursor()
    if source_loop:
        cursor.execute(
            "UPDATE false_cones SET global_status = 'CONFIRMED' WHERE loop_id = ? AND name = ?",
            (source_loop, name),
        )
    else:
        cursor.execute(
            "UPDATE false_cones SET global_status = 'CONFIRMED' WHERE name = ? AND global_status = 'PROPOSED'",
            (name,),
        )
    if cursor.rowcount == 0:
        conn.close()
        print(f"Error: Proposed False Cone '{name}' not found.")
        sys.exit(1)
    conn.commit()
    conn.close()
    print(f"False Cone '{name}' confirmed as GLOBAL by top B2.")


def get_cones(db_path, loop_id, include_global=True, proposed_only=False):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    if proposed_only:
        cursor.execute("SELECT * FROM false_cones WHERE global_status = 'PROPOSED' ORDER BY id")
    elif include_global:
        cursor.execute(
            "SELECT * FROM false_cones WHERE loop_id = ? OR global_status = 'CONFIRMED' ORDER BY id",
            (loop_id,),
        )
    else:
        cursor.execute("SELECT * FROM false_cones WHERE loop_id = ? ORDER BY id", (loop_id,))
    rows = cursor.fetchall()
    conn.close()

    if rows:
        for r in rows:
            print(
                f"- [{r['loop_id']}] {r['name']} [Global: {r['global_status']}] "
                f"(Reason: {r['reason']}) [Meta: {r['metadata']}]"
            )
    else:
        print(f"No False Cones logged for loop '{loop_id}'.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Log & Govern Multi-Loop False Cones")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to LTV SQLite database")
    parser.add_argument("--loop_id", default="top", help="Target loop ID (default: top)")
    parser.add_argument("--action", required=True, choices=["log_cone", "confirm_global", "get_cones"])
    parser.add_argument("--name", help="Name of the false trend/cone")
    parser.add_argument("--reason", help="Reason for rejection")
    parser.add_argument("--propose_global", action="store_true", help="Propose this False Cone for global promotion")
    parser.add_argument("--confirm_global", action="store_true", help="Directly confirm global (top loop only)")
    parser.add_argument("--source_loop", help="Source loop_id when confirming a proposed global False Cone")
    parser.add_argument("--proposed_only", action="store_true", help="List only PROPOSED global False Cones")
    parser.add_argument("--local_only", action="store_true", help="Exclude global cones from other loops")
    parser.add_argument("--metadata", help="JSON string of metadata")

    args = parser.parse_args()
    if getattr(args, "loop_id", None) and not getattr(args, "all_loops", False):
        validate_loop(args.db, args.loop_id)
    init_db(args.db)

    if args.action == "log_cone":
        if not args.name or not args.reason:
            print("Error: --name and --reason are required for log_cone")
            sys.exit(1)
        meta = json.loads(args.metadata) if args.metadata else None
        log_cone(args.db, args.loop_id, args.name, args.reason, args.propose_global, args.confirm_global, meta)
    elif args.action == "confirm_global":
        if not args.name:
            print("Error: --name is required for confirm_global")
            sys.exit(1)
        confirm_global_cone(args.db, args.loop_id, args.name, args.source_loop)
    elif args.action == "get_cones":
        get_cones(args.db, args.loop_id, include_global=not args.local_only, proposed_only=args.proposed_only)
