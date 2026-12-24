#!/usr/bin/env python3
"""LTV Cone Manager — Multi-Loop Cone of Uncertainty Vision & Paths (v2 Option A)."""

import argparse
import json
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "ltv_database.db")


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
        CREATE TABLE IF NOT EXISTS ltv_vision (
            loop_id TEXT PRIMARY KEY,
            as_is TEXT,
            to_be TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cone_paths (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loop_id TEXT NOT NULL DEFAULT 'top',
            name TEXT NOT NULL,
            description TEXT,
            status TEXT,
            metadata JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(loop_id, name)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS node_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loop_id TEXT NOT NULL DEFAULT 'top',
            name TEXT NOT NULL,
            description TEXT,
            timestamp TEXT,
            baseline_date TEXT DEFAULT '',
            current_target_date TEXT DEFAULT '',
            status TEXT DEFAULT 'ACTIVE',
            metadata JSON,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(loop_id, name)
        )
    """)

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


def set_vision(db_path, loop_id, as_is, to_be):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO ltv_vision (loop_id, as_is, to_be, updated_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(loop_id) DO UPDATE SET
            as_is = excluded.as_is,
            to_be = excluded.to_be,
            updated_at = CURRENT_TIMESTAMP
        """,
        (loop_id, as_is, to_be),
    )
    conn.commit()
    conn.close()
    print(f"Vision updated successfully for loop '{loop_id}'.")


def get_vision(db_path, loop_id):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT as_is, to_be FROM ltv_vision WHERE loop_id = ?", (loop_id,))
    row = cursor.fetchone()
    conn.close()

    if row:
        print(f"[Loop: {loop_id}]\nAS-IS: {row['as_is']}\nTO-BE: {row['to_be']}")
    else:
        print(f"No vision set yet for loop '{loop_id}'.")


def add_path(db_path, loop_id, name, description, status, metadata=None):
    conn = get_conn(db_path)
    cursor = conn.cursor()

    metadata_json = json.dumps(metadata) if metadata else "{}"
    try:
        cursor.execute(
            "INSERT INTO cone_paths (loop_id, name, description, status, metadata) VALUES (?, ?, ?, ?, ?)",
            (loop_id, name, description, status, metadata_json),
        )
        conn.commit()
        print(f"Path '{name}' added successfully to loop '{loop_id}'.")
    except sqlite3.IntegrityError:
        print(f"Error: Path '{name}' already exists in loop '{loop_id}'.")
        sys.exit(1)
    finally:
        conn.close()


def update_path_status(db_path, loop_id, name, status):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE cone_paths SET status = ? WHERE loop_id = ? AND name = ?",
        (status, loop_id, name),
    )

    if cursor.rowcount > 0:
        print(f"Path '{name}' in loop '{loop_id}' status updated to '{status}'.")
    else:
        print(f"Error: Path '{name}' not found in loop '{loop_id}'.")
        conn.close()
        sys.exit(1)

    conn.commit()
    conn.close()


def get_all_paths(db_path, loop_id, all_loops=False):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    if all_loops:
        cursor.execute("SELECT loop_id, name, description, status, metadata FROM cone_paths ORDER BY loop_id, id")
    else:
        cursor.execute(
            "SELECT loop_id, name, description, status, metadata FROM cone_paths WHERE loop_id = ? ORDER BY id",
            (loop_id,),
        )
    rows = cursor.fetchall()
    conn.close()

    if rows:
        for r in rows:
            print(f"- [{r['loop_id']}] {r['name']} ({r['status']}): {r['description']} [Meta: {r['metadata']}]")
    else:
        print(f"No paths found for loop '{loop_id}'." if not all_loops else "No paths found.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage Multi-Loop LTV Cone")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to LTV SQLite database")
    parser.add_argument("--loop_id", default="top", help="Target loop ID (default: top)")
    parser.add_argument("--all_loops", action="store_true", help="List paths across all loops")
    parser.add_argument(
        "--action",
        required=True,
        choices=["set_vision", "get_vision", "add_path", "update_path_status", "get_all_paths"],
    )
    parser.add_argument("--as_is", help="AS-IS state description")
    parser.add_argument("--to_be", help="TO-BE state description")
    parser.add_argument("--name", help="Name of the path")
    parser.add_argument("--description", help="Description of the path")
    parser.add_argument("--status", help="Status of the path (e.g., hypothetical, aligned, eliminated)")
    parser.add_argument("--metadata", help="JSON string of metadata")

    args = parser.parse_args()
    if getattr(args, "loop_id", None) and not getattr(args, "all_loops", False):
        validate_loop(args.db, args.loop_id)
    init_db(args.db)

    if args.action == "set_vision":
        if not args.as_is or not args.to_be:
            print("Error: --as_is and --to_be are required for set_vision")
            sys.exit(1)
        set_vision(args.db, args.loop_id, args.as_is, args.to_be)
    elif args.action == "get_vision":
        get_vision(args.db, args.loop_id)
    elif args.action == "add_path":
        if not args.name or not args.description or not args.status:
            print("Error: --name, --description, and --status are required for add_path")
            sys.exit(1)
        meta = json.loads(args.metadata) if args.metadata else None
        add_path(args.db, args.loop_id, args.name, args.description, args.status, meta)
    elif args.action == "update_path_status":
        if not args.name or not args.status:
            print("Error: --name and --status are required for update_path_status")
            sys.exit(1)
        update_path_status(args.db, args.loop_id, args.name, args.status)
    elif args.action == "get_all_paths":
        get_all_paths(args.db, args.loop_id, args.all_loops)
