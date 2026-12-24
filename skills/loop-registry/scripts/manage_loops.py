#!/usr/bin/env python3
"""Loop Registry — Hierarchical Multi-Loop Registry, Top-Down Contracts & Dependency Links (v2 Option A)."""

import argparse
import json
import os
import sqlite3
import sys

DEFAULT_C2_DB = os.path.join(os.getcwd(), "state", "c2_state.db")
DEFAULT_LTV_DB = os.path.join(os.getcwd(), "state", "ltv_database.db")
VALID_LOOP_STATUSES = ["ACTIVE", "PAUSED", "ARCHIVED"]
VALID_LINK_TYPES = ["NODE_POINT", "BPR_METRIC", "DP_EVENT", "ME2_THREAT", "ROLLUP"]
VALID_ROLLUP_SOURCES = ["node_slip_days", "node_status_count", "bpr_value"]
VALID_ROLLUP_AGGS = ["sum", "max", "count"]
VALID_ROLLUP_OPS = ["<", "<=", ">", ">=", "=="]
VALID_SEVERITIES = ["MEDIUM", "HIGH", "CRITICAL"]


def get_conn(db_path):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS loops (
            loop_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            parent_loop_id TEXT REFERENCES loops(loop_id),
            domain TEXT NOT NULL,
            comdiv_role TEXT NOT NULL,
            status TEXT DEFAULT 'ACTIVE',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS loop_contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
            child_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
            source_opord_code TEXT NOT NULL,
            effet_majeur_mandate TEXT NOT NULL,
            constraints_json TEXT NOT NULL,
            status TEXT DEFAULT 'ACTIVE',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS loop_dependencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
            parent_loop_id TEXT NOT NULL REFERENCES loops(loop_id),
            link_type TEXT NOT NULL,
            child_ref TEXT NOT NULL,
            parent_ref TEXT NOT NULL,
            significance_rule TEXT NOT NULL,
            severity TEXT DEFAULT 'HIGH',
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def table_exists(conn, table_name):
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    return cur.fetchone() is not None


def add_loop(db_path, args):
    status = (args.status or "ACTIVE").upper()
    if status not in VALID_LOOP_STATUSES:
        print(f"Error: --status must be one of {VALID_LOOP_STATUSES}")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    parent_id = args.parent if args.parent else None
    if parent_id:
        if parent_id == args.loop_id:
            conn.close()
            print(f"Error: Loop '{args.loop_id}' cannot be its own parent.")
            sys.exit(1)
        cur.execute("SELECT 1 FROM loops WHERE loop_id = ?", (parent_id,))
        if not cur.fetchone():
            conn.close()
            print(f"Error: Parent loop '{parent_id}' not found. Register it first.")
            sys.exit(1)
        # Cycle guard: walking up from the proposed parent must never reach this loop
        cursor_id, seen = parent_id, set()
        while cursor_id and cursor_id not in seen:
            if cursor_id == args.loop_id:
                conn.close()
                print(f"Error: Setting parent '{parent_id}' would create a cycle in the loop hierarchy.")
                sys.exit(1)
            seen.add(cursor_id)
            cur.execute("SELECT parent_loop_id FROM loops WHERE loop_id = ?", (cursor_id,))
            nxt = cur.fetchone()
            cursor_id = nxt["parent_loop_id"] if nxt else None

    cur.execute(
        """
        INSERT INTO loops (loop_id, name, parent_loop_id, domain, comdiv_role, status)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(loop_id) DO UPDATE SET
            name = excluded.name,
            parent_loop_id = excluded.parent_loop_id,
            domain = excluded.domain,
            comdiv_role = excluded.comdiv_role,
            status = excluded.status
        """,
        (args.loop_id, args.name, parent_id, args.domain.upper(), args.comdiv_role, status),
    )
    conn.commit()
    conn.close()
    print(f"Loop '{args.loop_id}' ({args.name}) registered [Parent: {parent_id or 'ROOT'}, COMDIV: {args.comdiv_role}].")


def set_contract(db_path, args):
    try:
        constraints = json.dumps(json.loads(args.constraints))
    except json.JSONDecodeError:
        print("Error: --constraints must be valid JSON.")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    for lid in (args.parent_loop_id, args.child_loop_id):
        cur.execute("SELECT 1 FROM loops WHERE loop_id = ?", (lid,))
        if not cur.fetchone():
            conn.close()
            print(f"Error: Loop '{lid}' not found in loops registry.")
            sys.exit(1)

    cur.execute("SELECT parent_loop_id FROM loops WHERE loop_id = ?", (args.child_loop_id,))
    if cur.fetchone()["parent_loop_id"] != args.parent_loop_id:
        conn.close()
        print(f"Error: '{args.child_loop_id}' is not a direct child of '{args.parent_loop_id}'.")
        sys.exit(1)

    cur.execute(
        """
        UPDATE loop_contracts
        SET status = 'SUPERSEDED', updated_at = CURRENT_TIMESTAMP
        WHERE parent_loop_id = ? AND child_loop_id = ? AND status = 'ACTIVE'
        """,
        (args.parent_loop_id, args.child_loop_id),
    )
    cur.execute(
        """
        INSERT INTO loop_contracts (
            parent_loop_id, child_loop_id, source_opord_code, effet_majeur_mandate, constraints_json, status
        ) VALUES (?, ?, ?, ?, ?, 'ACTIVE')
        """,
        (args.parent_loop_id, args.child_loop_id, args.source_opord, args.effet_majeur, constraints),
    )
    cid = cur.lastrowid
    conn.commit()
    conn.close()
    print(f"Contract #{cid} ACTIVE: {args.parent_loop_id} -> {args.child_loop_id} (Source: {args.source_opord}).")


def get_contracts(db_path, child_loop_id=None, active_only=True):
    conn = get_conn(db_path)
    cur = conn.cursor()
    query = "SELECT * FROM loop_contracts WHERE 1=1"
    params = []
    if child_loop_id:
        query += " AND child_loop_id = ?"
        params.append(child_loop_id)
    if active_only:
        query += " AND status = 'ACTIVE'"
    query += " ORDER BY id DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    if not rows:
        print("No loop contracts found.")
        return
    for r in rows:
        print(
            f"- Contract #{r['id']} [{r['status']}] {r['parent_loop_id']} -> {r['child_loop_id']} "
            f"(OPORD: {r['source_opord_code']})"
        )
        print(f"  Effet Majeur: {r['effet_majeur_mandate']}")
        print(f"  Constraints:  {r['constraints_json']}")


def link_dependency(db_path, ltv_db_path, args):
    link_type = args.link_type.upper()
    severity = (args.severity or "HIGH").upper()
    if link_type not in VALID_LINK_TYPES:
        print(f"Error: --link_type must be one of {VALID_LINK_TYPES}")
        sys.exit(1)
    if severity not in VALID_SEVERITIES:
        print(f"Error: --severity must be one of {VALID_SEVERITIES}")
        sys.exit(1)

    try:
        rule_json = json.dumps(json.loads(args.rule))
    except json.JSONDecodeError:
        print("Error: --rule must be valid JSON.")
        sys.exit(1)

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT parent_loop_id FROM loops WHERE loop_id = ?", (args.child_loop_id,))
    child_row = cur.fetchone()
    if not child_row:
        conn.close()
        print(f"Error: Child loop '{args.child_loop_id}' not found.")
        sys.exit(1)
    cur.execute("SELECT 1 FROM loops WHERE loop_id = ?", (args.parent_loop_id,))
    if not cur.fetchone():
        conn.close()
        print(f"Error: Parent loop '{args.parent_loop_id}' not found.")
        sys.exit(1)
    if child_row["parent_loop_id"] != args.parent_loop_id:
        conn.close()
        print(
            f"Error: Loop '{args.child_loop_id}' has parent '{child_row['parent_loop_id']}', "
            f"not '{args.parent_loop_id}'."
        )
        sys.exit(1)

    # App-level cross-DB referential validation
    if link_type == "NODE_POINT" and os.path.exists(ltv_db_path):
        lconn = get_conn(ltv_db_path)
        if table_exists(lconn, "node_points"):
            lcur = lconn.cursor()
            lcur.execute(
                "SELECT 1 FROM node_points WHERE loop_id = ? AND name = ?",
                (args.child_loop_id, args.child_ref),
            )
            if not lcur.fetchone():
                lconn.close()
                conn.close()
                print(
                    f"Error: Validation failed — child Node Point '{args.child_ref}' not found in "
                    f"loop '{args.child_loop_id}' ({ltv_db_path})."
                )
                sys.exit(1)
            lcur.execute(
                "SELECT 1 FROM node_points WHERE loop_id = ? AND name = ?",
                (args.parent_loop_id, args.parent_ref),
            )
            if not lcur.fetchone():
                lconn.close()
                conn.close()
                print(
                    f"Error: Validation failed — parent Node Point '{args.parent_ref}' not found in "
                    f"loop '{args.parent_loop_id}' ({ltv_db_path})."
                )
                sys.exit(1)
        lconn.close()
    elif link_type == "BPR_METRIC" and table_exists(conn, "bprs"):
        cur.execute("SELECT 1 FROM bprs WHERE loop_id = ? AND code = ?", (args.child_loop_id, args.child_ref))
        if not cur.fetchone():
            conn.close()
            print(f"Error: Validation failed — child BPR '{args.child_ref}' not found in loop '{args.child_loop_id}'.")
            sys.exit(1)
        cur.execute("SELECT 1 FROM bprs WHERE loop_id = ? AND code = ?", (args.parent_loop_id, args.parent_ref))
        if not cur.fetchone():
            conn.close()
            print(f"Error: Validation failed — parent BPR '{args.parent_ref}' not found in loop '{args.parent_loop_id}'.")
            sys.exit(1)
    elif link_type == "DP_EVENT" and args.child_ref.upper() not in ("DP1", "DP2", "DP3"):
        conn.close()
        print(f"Error: Validation failed — DP_EVENT child_ref '{args.child_ref}' must be DP1, DP2, or DP3.")
        sys.exit(1)
    elif link_type == "ROLLUP":
        rule_obj = json.loads(rule_json)
        if rule_obj.get("source") not in VALID_ROLLUP_SOURCES:
            conn.close()
            print(f"Error: ROLLUP rule 'source' must be one of {VALID_ROLLUP_SOURCES}.")
            sys.exit(1)
        if rule_obj.get("aggregate") not in VALID_ROLLUP_AGGS:
            conn.close()
            print(f"Error: ROLLUP rule 'aggregate' must be one of {VALID_ROLLUP_AGGS}.")
            sys.exit(1)
        if rule_obj.get("operator") not in VALID_ROLLUP_OPS or rule_obj.get("threshold") is None:
            conn.close()
            print(f"Error: ROLLUP rule requires valid 'operator' ({VALID_ROLLUP_OPS}) and numeric 'threshold'.")
            sys.exit(1)
        kind, sep, ref = args.child_ref.partition(":")
        if not sep or kind not in ("NODE_POINT", "BPR") or not ref:
            conn.close()
            print("Error: ROLLUP child_ref must be formatted as 'NODE_POINT:<name>' or 'BPR:<code>'.")
            sys.exit(1)
        if kind == "NODE_POINT" and os.path.exists(ltv_db_path):
            lconn = get_conn(ltv_db_path)
            if table_exists(lconn, "node_points"):
                if not lconn.execute(
                    "SELECT 1 FROM node_points WHERE loop_id = ? AND name = ?",
                    (args.child_loop_id, ref),
                ).fetchone():
                    lconn.close()
                    conn.close()
                    print(f"Error: Validation failed — ROLLUP Node Point '{ref}' not found in loop '{args.child_loop_id}'.")
                    sys.exit(1)
            lconn.close()
        elif kind == "BPR" and table_exists(conn, "bprs"):
            if not conn.execute(
                "SELECT 1 FROM bprs WHERE loop_id = ? AND code = ?",
                (args.child_loop_id, ref),
            ).fetchone():
                conn.close()
                print(f"Error: Validation failed — ROLLUP BPR '{ref}' not found in loop '{args.child_loop_id}'.")
                sys.exit(1)

    cur.execute(
        """
        INSERT INTO loop_dependencies (
            child_loop_id, parent_loop_id, link_type, child_ref, parent_ref, significance_rule, severity, active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (args.child_loop_id, args.parent_loop_id, link_type, args.child_ref, args.parent_ref, rule_json, severity),
    )
    dep_id = cur.lastrowid
    conn.commit()
    conn.close()
    print(
        f"Dependency #{dep_id} linked [{link_type}]: {args.child_loop_id}:{args.child_ref} "
        f"-> {args.parent_loop_id}:{args.parent_ref} (Rule: {rule_json})."
    )


def get_tree(db_path):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT * FROM loops ORDER BY (parent_loop_id IS NOT NULL), parent_loop_id, loop_id ASC")
    loops = cur.fetchall()
    cur.execute("SELECT * FROM loop_dependencies WHERE active = 1 ORDER BY id ASC")
    deps = cur.fetchall()
    conn.close()

    if not loops:
        print("No loops registered.")
        return

    print("=== C2 Loop Hierarchy ===")
    for lp in loops:
        parent_str = lp["parent_loop_id"] or "ROOT"
        print(f"- {lp['loop_id']} ({lp['name']}) | Domain: {lp['domain']} | Parent: {parent_str} | COMDIV: {lp['comdiv_role']} [{lp['status']}]")

    print("\n=== Active Dependency Contracts ===")
    if not deps:
        print("  (None)")
    for d in deps:
        print(
            f"  * #{d['id']} [{d['link_type']} / {d['severity']}] "
            f"{d['child_loop_id']}:{d['child_ref']} -> {d['parent_loop_id']}:{d['parent_ref']} "
            f"| Rule: {d['significance_rule']}"
        )


def main():
    parser = argparse.ArgumentParser(description="Manage Multi-Loop C2 Registry, Contracts & Dependencies")
    parser.add_argument("--db", default=DEFAULT_C2_DB, help="Path to C2 SQLite database")
    parser.add_argument("--ltv_db", default=DEFAULT_LTV_DB, help="Path to LTV SQLite database for ref validation")
    parser.add_argument(
        "--action",
        required=True,
        choices=["add_loop", "set_contract", "get_contracts", "link_dependency", "get_tree"],
    )
    parser.add_argument("--loop_id", help="Loop ID (e.g., top, sec-compliance, data-apps)")
    parser.add_argument("--name", help="Human-readable loop name")
    parser.add_argument("--parent", help="Parent loop ID (omit for root)")
    parser.add_argument("--domain", help="Domain label (e.g., ENTERPRISE, SECURITY, DATA_APPS)")
    parser.add_argument("--comdiv_role", help="COMDIV human authority role")
    parser.add_argument("--status", default="ACTIVE", help="ACTIVE, PAUSED, or ARCHIVED")
    parser.add_argument("--parent_loop_id", help="Parent loop ID for contract/dependency")
    parser.add_argument("--child_loop_id", help="Child loop ID for contract/dependency")
    parser.add_argument("--source_opord", help="Signed parent OPORD code establishing contract")
    parser.add_argument("--effet_majeur", help="Delegated Effet Majeur mandate")
    parser.add_argument("--constraints", help="JSON string of contracted constraints")
    parser.add_argument("--all_contracts", action="store_true", help="Include SUPERSEDED contracts")
    parser.add_argument("--link_type", help="NODE_POINT, BPR_METRIC, DP_EVENT, ME2_THREAT, or ROLLUP")
    parser.add_argument("--child_ref", help="Child Node Point name, BPR code, or DP code")
    parser.add_argument("--parent_ref", help="Parent Node Point name or BPR code")
    parser.add_argument("--rule", help="JSON significance rule")
    parser.add_argument("--severity", default="HIGH", help="MEDIUM, HIGH, or CRITICAL")

    args = parser.parse_args()
    init_db(args.db)

    if args.action == "add_loop":
        if not args.loop_id or not args.name or not args.domain or not args.comdiv_role:
            print("Error: --loop_id, --name, --domain, and --comdiv_role are required for add_loop.")
            sys.exit(1)
        add_loop(args.db, args)
    elif args.action == "set_contract":
        required = [args.parent_loop_id, args.child_loop_id, args.source_opord, args.effet_majeur, args.constraints]
        if any(v is None for v in required):
            print("Error: --parent_loop_id, --child_loop_id, --source_opord, --effet_majeur, and --constraints are required.")
            sys.exit(1)
        set_contract(args.db, args)
    elif args.action == "get_contracts":
        get_contracts(args.db, args.child_loop_id, active_only=not args.all_contracts)
    elif args.action == "link_dependency":
        required = [args.child_loop_id, args.parent_loop_id, args.link_type, args.child_ref, args.parent_ref, args.rule]
        if any(v is None for v in required):
            print("Error: --child_loop_id, --parent_loop_id, --link_type, --child_ref, --parent_ref, and --rule are required.")
            sys.exit(1)
        link_dependency(args.db, args.ltv_db, args)
    elif args.action == "get_tree":
        get_tree(args.db)


if __name__ == "__main__":
    main()
