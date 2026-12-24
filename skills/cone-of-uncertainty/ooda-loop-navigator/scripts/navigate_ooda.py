#!/usr/bin/env python3
"""OODA Loop Navigator — Multi-Loop Micro-Probing for Complex Domains (v2 Option A)."""

import argparse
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
        CREATE TABLE IF NOT EXISTS ooda_loops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loop_id TEXT NOT NULL DEFAULT 'top',
            target_node TEXT NOT NULL,
            observation TEXT NOT NULL,
            orientation_analysis TEXT,
            anomaly_detected BOOLEAN,
            decision_hypothesis TEXT,
            action_plan TEXT,
            action_outcome TEXT,
            status TEXT DEFAULT 'Observing',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def log_observation(db_path, loop_id, target_node, observation):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO ooda_loops (loop_id, target_node, observation) VALUES (?, ?, ?)",
        (loop_id, target_node, observation),
    )
    oid = cursor.lastrowid
    conn.commit()
    print(f"Logged new OODA loop (ID: {oid}, Loop: {loop_id}) observation for Node Point: '{target_node}'.")
    conn.close()


def log_orientation(db_path, observation_id, analysis, anomaly_detected):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE ooda_loops
        SET orientation_analysis = ?, anomaly_detected = ?, status = 'Oriented', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (analysis, anomaly_detected, observation_id),
    )
    if cursor.rowcount == 0:
        print(f"Error: OODA loop with ID {observation_id} not found.")
        conn.close()
        sys.exit(1)
    print(f"Logged orientation for OODA loop ID: {observation_id}.")
    if anomaly_detected:
        print("WARNING: Anomaly detected! Flagged for architectural review.")
    conn.commit()
    conn.close()


def log_decision(db_path, observation_id, hypothesis, action_plan):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE ooda_loops
        SET decision_hypothesis = ?, action_plan = ?, status = 'Decided', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (hypothesis, action_plan, observation_id),
    )
    if cursor.rowcount == 0:
        print(f"Error: OODA loop with ID {observation_id} not found.")
        conn.close()
        sys.exit(1)
    print(f"Logged decision for OODA loop ID: {observation_id}.")
    conn.commit()
    conn.close()


def log_action(db_path, observation_id, outcome):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE ooda_loops
        SET action_outcome = ?, status = 'Completed', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (outcome, observation_id),
    )
    if cursor.rowcount == 0:
        print(f"Error: OODA loop with ID {observation_id} not found.")
        conn.close()
        sys.exit(1)
    print(f"Logged action outcome for OODA loop ID: {observation_id}. Loop is now Completed.")
    conn.commit()
    conn.close()


def get_loops(db_path, loop_id, target_node=None, all_loops=False):
    conn = get_conn(db_path)
    cursor = conn.cursor()
    query = "SELECT * FROM ooda_loops WHERE 1=1"
    params = []
    if not all_loops:
        query += " AND loop_id = ?"
        params.append(loop_id)
    if target_node:
        query += " AND target_node = ?"
        params.append(target_node)
    query += " ORDER BY updated_at DESC"
    cursor.execute(query, params)
    loops = cursor.fetchall()

    if not loops:
        print("No OODA loops found.")
    else:
        print("--- OODA Loops ---")
        for loop in loops:
            print(f"Loop ID: {loop['id']} | Domain Loop: {loop['loop_id']} | Status: {loop['status']} | Target Node: {loop['target_node']}")
            print(f"  Observed: {loop['observation']}")
            if loop["orientation_analysis"]:
                print(f"  Oriented: {loop['orientation_analysis']} (Anomaly: {bool(loop['anomaly_detected'])})")
            if loop["decision_hypothesis"]:
                print(f"  Decided: {loop['decision_hypothesis']} | Plan: {loop['action_plan']}")
            if loop["action_outcome"]:
                print(f"  Action Outcome: {loop['action_outcome']}")
            print("-" * 20)

    conn.close()


def main():
    parser = argparse.ArgumentParser(description="OODA Loop Navigator Script")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to LTV SQLite database")
    parser.add_argument("--loop_id", default="top", help="Target loop ID (default: top)")
    parser.add_argument("--all_loops", action="store_true", help="List OODA loops across all domain loops")
    parser.add_argument("--action", choices=["log_observation", "log_orientation", "log_decision", "log_action", "get_loops"], required=True)
    parser.add_argument("--target_node", type=str, help="Target Node Point in the Cone")
    parser.add_argument("--observation", type=str, help="Telemetry or market data")
    parser.add_argument("--observation_id", type=int, help="ID of the OODA loop")
    parser.add_argument("--analysis", type=str, help="Contextualization of the observation")
    parser.add_argument("--anomaly_detected", type=str, choices=["True", "False"], help="Is the observation an anomaly?")
    parser.add_argument("--hypothesis", type=str, help="Micro-hypothesis for the next step")
    parser.add_argument("--action_plan", type=str, help="Actionable plan to test hypothesis")
    parser.add_argument("--outcome", type=str, help="Result of the action")

    args = parser.parse_args()
    if getattr(args, "loop_id", None) and not getattr(args, "all_loops", False):
        validate_loop(args.db, args.loop_id)
    init_db(args.db)

    if args.action == "log_observation":
        if not args.target_node or not args.observation:
            print("Error: --target_node and --observation are required.")
            sys.exit(1)
        log_observation(args.db, args.loop_id, args.target_node, args.observation)
    elif args.action == "log_orientation":
        if not args.observation_id or not args.analysis or not args.anomaly_detected:
            print("Error: --observation_id, --analysis, and --anomaly_detected are required.")
            sys.exit(1)
        log_orientation(args.db, args.observation_id, args.analysis, args.anomaly_detected == "True")
    elif args.action == "log_decision":
        if not args.observation_id or not args.hypothesis or not args.action_plan:
            print("Error: --observation_id, --hypothesis, and --action_plan are required.")
            sys.exit(1)
        log_decision(args.db, args.observation_id, args.hypothesis, args.action_plan)
    elif args.action == "log_action":
        if not args.observation_id or not args.outcome:
            print("Error: --observation_id and --outcome are required.")
            sys.exit(1)
        log_action(args.db, args.observation_id, args.outcome)
    elif args.action == "get_loops":
        get_loops(args.db, args.loop_id, args.target_node, args.all_loops)


if __name__ == "__main__":
    main()
