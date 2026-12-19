#!/usr/bin/env python3
"""DP Gate Evaluator — Quantitative Decision Point & Variante Trigger Engine."""

import argparse
import operator
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.getcwd(), "state", "c2_state.db")
OPS = {
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "==": operator.eq,
}


def get_conn(db_path):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dp_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            opord_code TEXT NOT NULL,
            dp_code TEXT NOT NULL,
            observed_value REAL NOT NULL,
            triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            variante_executed TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        )
    """)
    conn.commit()
    conn.close()


def table_exists(cur, table_name):
    cur.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    return cur.fetchone() is not None


def evaluate_all(db_path, include_drafts=False):
    conn = get_conn(db_path)
    cur = conn.cursor()
    if not table_exists(cur, "decision_points") or not table_exists(cur, "opords"):
        print("No armed Decision Points found for evaluation.")
        conn.close()
        return
    if include_drafts:
        cur.execute("""
            SELECT dp.*, op.status AS opord_status
            FROM decision_points dp
            JOIN opords op ON dp.opord_code = op.opord_code
            ORDER BY dp.opord_code, dp.dp_code
        """)
    else:
        cur.execute("""
            SELECT dp.*, op.status AS opord_status
            FROM decision_points dp
            JOIN opords op ON dp.opord_code = op.opord_code
            WHERE op.status = 'ACTIVE'
            ORDER BY dp.opord_code, dp.dp_code
        """)
    dps = cur.fetchall()

    if not dps:
        print("No armed Decision Points found for evaluation.")
        conn.close()
        return

    triggered_count = 0
    for dp in dps:
        if not dp["bpr_code"]:
            print(f"- {dp['opord_code']} {dp['dp_code']} ({dp['dp_name']}): NO BPR LINKED")
            continue

        cur.execute(
            "SELECT metric_value, unit, summary, recorded_at FROM bpr_signals WHERE bpr_code = ? ORDER BY id DESC LIMIT 1",
            (dp["bpr_code"],),
        )
        sig = cur.fetchone()
        if not sig:
            print(f"- {dp['opord_code']} {dp['dp_code']} ({dp['dp_name']}): AWAITING SIGNAL ({dp['bpr_code']})")
            continue

        op_fn = OPS.get(dp["operator"])
        val = sig["metric_value"]
        is_hit = op_fn(val, dp["threshold_value"]) if op_fn else False
        if is_hit:
            triggered_count += 1
            print(
                f"- [TRIGGERED] {dp['opord_code']} {dp['dp_code']} ({dp['dp_name']}): "
                f"Observed {val}{sig['unit']} {dp['operator']} {dp['threshold_value']} "
                f"=> Recommend: {dp['variante_action']}"
            )
        else:
            print(
                f"- [OK] {dp['opord_code']} {dp['dp_code']} ({dp['dp_name']}): "
                f"Observed {val}{sig['unit']} (Trigger: {dp['operator']} {dp['threshold_value']})"
            )

    print(f"\nEvaluation complete: {triggered_count} Decision Point(s) triggered.")
    conn.close()


def trigger_dp(db_path, args):
    dp_code = args.dp_code.upper()
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT dp_name, variante_action FROM decision_points WHERE opord_code = ? AND dp_code = ?",
        (args.opord, dp_code),
    )
    dp = cur.fetchone()
    if not dp:
        conn.close()
        print(f"Error: Decision Point '{dp_code}' not found for '{args.opord}'.")
        sys.exit(1)

    cur.execute(
        "UPDATE decision_points SET status = 'TRIGGERED' WHERE opord_code = ? AND dp_code = ?",
        (args.opord, dp_code),
    )
    cur.execute(
        "INSERT INTO dp_events (opord_code, dp_code, observed_value, notes) VALUES (?, ?, ?, ?)",
        (args.opord, dp_code, args.observed, args.notes or ""),
    )
    event_id = cur.lastrowid
    conn.commit()
    conn.close()
    print(
        f"DP Event #{event_id} logged: {args.opord} {dp_code} ({dp['dp_name']}) "
        f"at observed={args.observed}. Pre-planned Variante: {dp['variante_action']}"
    )


def record_variante_action(db_path, event_id, variante_executed):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "UPDATE dp_events SET variante_executed = ? WHERE id = ?",
        (variante_executed, event_id),
    )
    if cur.rowcount == 0:
        conn.close()
        print(f"Error: DP Event #{event_id} not found.")
        sys.exit(1)
    conn.commit()
    conn.close()
    print(f"DP Event #{event_id} updated with executed Variante: {variante_executed}")


def main():
    parser = argparse.ArgumentParser(description="Evaluate Decision Point Gates & Log Triggered Variantes")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to C2 SQLite database")
    parser.add_argument(
        "--action",
        required=True,
        choices=["evaluate_all", "trigger_dp", "record_variante_action"],
    )
    parser.add_argument("--include_drafts", action="store_true", help="Include DRAFT OPORDs in evaluation")
    parser.add_argument("--opord", help="OPORD code")
    parser.add_argument("--dp_code", help="DP1, DP2, or DP3")
    parser.add_argument("--observed", type=float, help="Observed metric value")
    parser.add_argument("--notes", help="Notes explaining trigger context")
    parser.add_argument("--event_id", type=int, help="DP Event ID")
    parser.add_argument("--variante_executed", help="Description of executed Variante or next decision cycle")

    args = parser.parse_args()
    init_db(args.db)

    if args.action == "evaluate_all":
        evaluate_all(args.db, args.include_drafts)
    elif args.action == "trigger_dp":
        if not args.opord or not args.dp_code or args.observed is None:
            print("Error: --opord, --dp_code, and --observed are required.")
            sys.exit(1)
        trigger_dp(args.db, args)
    elif args.action == "record_variante_action":
        if args.event_id is None or not args.variante_executed:
            print("Error: --event_id and --variante_executed are required.")
            sys.exit(1)
        record_variante_action(args.db, args.event_id, args.variante_executed)


if __name__ == "__main__":
    main()
