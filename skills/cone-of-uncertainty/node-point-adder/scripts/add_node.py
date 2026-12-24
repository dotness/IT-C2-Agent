#!/usr/bin/env python3
"""Node Point Manager — Multi-Loop Milestones with Baseline/Forecast Slip Tracking (v2 Option A)."""

import argparse
from datetime import date
import json
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "ltv_database.db")
VALID_STATUSES = ["ACTIVE", "ACHIEVED", "AT_RISK", "SLIPPED", "RETIRED"]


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
    conn.commit()
    conn.close()


def validate_iso_date(value, flag):
    if value in (None, ""):
        return
    try:
        date.fromisoformat(value)
    except ValueError:
        print(f"Error: {flag} must be a valid ISO date (YYYY-MM-DD), got '{value}'.")
        sys.exit(1)


def compute_slip_days(baseline_str, target_str):
    if not baseline_str or not target_str:
        return None
    try:
        b = date.fromisoformat(baseline_str)
        t = date.fromisoformat(target_str)
        return (t - b).days
    except ValueError:
        return None


def add_node(db_path, loop_id, name, description, timestamp, baseline_date="", current_target_date="", status="ACTIVE", metadata=None):
    status = status.upper()
    if status not in VALID_STATUSES:
        print(f"Error: --status must be one of {VALID_STATUSES}")
        sys.exit(1)

    validate_iso_date(baseline_date, "--baseline_date")
    validate_iso_date(current_target_date, "--current_target_date")
    target_date = current_target_date or baseline_date
    conn = get_conn(db_path)
    cursor = conn.cursor()
    metadata_json = json.dumps(metadata) if metadata else "{}"
    try:
        cursor.execute(
            """
            INSERT INTO node_points (
                loop_id, name, description, timestamp, baseline_date,
                current_target_date, status, metadata, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (loop_id, name, description, timestamp, baseline_date, target_date, status, metadata_json),
        )
        conn.commit()
        print(f"Node Point '{name}' added successfully to loop '{loop_id}' [Status: {status}].")
    except sqlite3.IntegrityError:
        print(f"Error: Node Point '{name}' already exists in loop '{loop_id}'.")
        sys.exit(1)
    finally:
        conn.close()


def update_node(db_path, loop_id, name, description=None, timestamp=None, baseline_date=None, current_target_date=None, status=None, metadata=None):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM node_points WHERE loop_id = ? AND name = ?", (loop_id, name))
    row = cursor.fetchone()
    if not row:
        conn.close()
        print(f"Error: Node Point '{name}' not found in loop '{loop_id}'.")
        sys.exit(1)

    validate_iso_date(baseline_date, "--baseline_date")
    validate_iso_date(current_target_date, "--current_target_date")
    new_status = row["status"]
    if status is not None:
        new_status = status.upper()
        if new_status not in VALID_STATUSES:
            conn.close()
            print(f"Error: --status must be one of {VALID_STATUSES}")
            sys.exit(1)

    new_desc = description if description is not None else row["description"]
    new_ts = timestamp if timestamp is not None else row["timestamp"]
    new_base = baseline_date if baseline_date is not None else row["baseline_date"]
    new_target = current_target_date if current_target_date is not None else row["current_target_date"]
    new_meta = json.dumps(metadata) if metadata is not None else row["metadata"]

    cursor.execute(
        """
        UPDATE node_points
        SET description = ?, timestamp = ?, baseline_date = ?, current_target_date = ?,
            status = ?, metadata = ?, updated_at = CURRENT_TIMESTAMP
        WHERE loop_id = ? AND name = ?
        """,
        (new_desc, new_ts, new_base, new_target, new_status, new_meta, loop_id, name),
    )
    conn.commit()
    conn.close()
    slip = compute_slip_days(new_base, new_target)
    slip_msg = f" (Slip: {slip:+d}d)" if slip is not None else ""
    print(f"Node Point '{name}' in loop '{loop_id}' updated [Status: {new_status}]{slip_msg}.")


def retire_node(db_path, loop_id, name):
    update_node(db_path, loop_id, name, status="RETIRED")


def get_nodes(db_path, loop_id, all_loops=False):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    if all_loops:
        cursor.execute("SELECT * FROM node_points ORDER BY loop_id, id")
    else:
        cursor.execute("SELECT * FROM node_points WHERE loop_id = ? ORDER BY id", (loop_id,))
    rows = cursor.fetchall()
    conn.close()

    if rows:
        for r in rows:
            slip = compute_slip_days(r["baseline_date"], r["current_target_date"])
            date_info = ""
            if r["baseline_date"] or r["current_target_date"]:
                slip_part = f", Slip: {slip:+d}d" if slip is not None else ""
                date_info = f" | Baseline: {r['baseline_date'] or 'N/A'}, Forecast: {r['current_target_date'] or 'N/A'}{slip_part}"
            print(
                f"- [{r['loop_id']}] {r['name']} [{r['status']}] (Time: {r['timestamp']}{date_info}): "
                f"{r['description']} [Meta: {r['metadata']}]"
            )
    else:
        print(f"No Node Points found for loop '{loop_id}'." if not all_loops else "No Node Points found.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage Multi-Loop Node Points")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to LTV SQLite database")
    parser.add_argument("--loop_id", default="top", help="Target loop ID (default: top)")
    parser.add_argument("--all_loops", action="store_true", help="List Node Points across all loops")
    parser.add_argument("--action", required=True, choices=["add_node", "update_node", "retire_node", "get_nodes"])
    parser.add_argument("--name", help="Name of the node point")
    parser.add_argument("--description", help="Description")
    parser.add_argument("--timestamp", help="Time or stage of the node")
    parser.add_argument("--baseline_date", help="Contracted baseline date (YYYY-MM-DD)")
    parser.add_argument("--current_target_date", help="Current forecast date (YYYY-MM-DD)")
    parser.add_argument("--status", help="ACTIVE, ACHIEVED, AT_RISK, SLIPPED, or RETIRED")
    parser.add_argument("--metadata", help="JSON string of metadata")

    args = parser.parse_args()
    if getattr(args, "loop_id", None) and not getattr(args, "all_loops", False):
        validate_loop(args.db, args.loop_id)
    init_db(args.db)

    if args.action == "add_node":
        if not args.name or not args.description or not args.timestamp:
            print("Error: --name, --description, and --timestamp are required for add_node")
            sys.exit(1)
        meta = json.loads(args.metadata) if args.metadata else None
        add_node(
            args.db,
            args.loop_id,
            args.name,
            args.description,
            args.timestamp,
            args.baseline_date or "",
            args.current_target_date or "",
            args.status or "ACTIVE",
            meta,
        )
    elif args.action == "update_node":
        if not args.name:
            print("Error: --name is required for update_node")
            sys.exit(1)
        meta = json.loads(args.metadata) if args.metadata else None
        update_node(
            args.db,
            args.loop_id,
            args.name,
            args.description,
            args.timestamp,
            args.baseline_date,
            args.current_target_date,
            args.status,
            meta,
        )
    elif args.action == "retire_node":
        if not args.name:
            print("Error: --name is required for retire_node")
            sys.exit(1)
        retire_node(args.db, args.loop_id, args.name)
    elif args.action == "get_nodes":
        get_nodes(args.db, args.loop_id, args.all_loops)
