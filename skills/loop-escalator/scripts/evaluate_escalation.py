#!/usr/bin/env python3
"""Loop Escalator — Stage 5 Significance Gate, Bottom-Up Escalation, Top-Down Cascade & Roll-Up (v2 Option A)."""

import argparse
from datetime import date
import json
import operator
import os
import sqlite3
import sys
import uuid

DEFAULT_C2_DB = os.path.join(os.getcwd(), "state", "c2_state.db")
DEFAULT_LTV_DB = os.path.join(os.getcwd(), "state", "ltv_database.db")
MAX_HOPS = 4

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
    cur.execute("""
        CREATE TABLE IF NOT EXISTS escalation_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            correlation_id TEXT NOT NULL,
            direction TEXT NOT NULL,
            source_loop_id TEXT NOT NULL,
            target_loop_id TEXT NOT NULL,
            dependency_id INTEGER,
            decision TEXT NOT NULL,
            summary TEXT NOT NULL,
            payload_json TEXT,
            status TEXT DEFAULT 'PENDING',
            hop_count INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # A parent cascade acknowledges the child's *current* state-based breaches. The ack is bound to a
    # state signature, so any later change (re-baseline, worsening, new signal) is evaluated afresh.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dependency_acks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dependency_id INTEGER NOT NULL,
            child_loop_id TEXT NOT NULL,
            correlation_id TEXT NOT NULL,
            signature TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(dependency_id, signature)
        )
    """)
    conn.commit()
    conn.close()


def table_exists(conn, table_name):
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    return cur.fetchone() is not None


def compute_slip_days(baseline_str, target_str):
    if not baseline_str or not target_str:
        return 0
    try:
        return (date.fromisoformat(target_str) - date.fromisoformat(baseline_str)).days
    except ValueError:
        return 0


def resolve_chain(cur, loop_id, from_event, correlation_id):
    """Derive (correlation_id, hop_count) for a new event.

    Root event (no --from_event): fresh/explicit correlation_id, hop 1.
    Chained event (--from_event N): inherits N's correlation_id and hop_count = N.hop_count + 1.
    """
    if from_event is None:
        return (correlation_id or f"CORR-{uuid.uuid4().hex[:8].upper()}"), 1

    cur.execute("SELECT * FROM escalation_events WHERE id = ?", (from_event,))
    ev = cur.fetchone()
    if not ev:
        print(f"Error: --from_event #{from_event} not found.")
        sys.exit(1)
    if ev["decision"] not in ("ESCALATE_PARENT", "CASCADE_CHILDREN"):
        print(f"Error: Event #{from_event} is '{ev['decision']}' and cannot start a chained cycle.")
        sys.exit(1)
    if ev["target_loop_id"] != loop_id:
        print(f"Error: Event #{from_event} targets loop '{ev['target_loop_id']}', not '{loop_id}'.")
        sys.exit(1)
    if ev["status"] != "CONSUMED":
        print(f"Error: Event #{from_event} is {ev['status']}; consume it first (--action consume_event) at Stage 0.")
        sys.exit(1)
    if correlation_id and correlation_id != ev["correlation_id"]:
        print(
            f"Error: --correlation_id '{correlation_id}' conflicts with Event #{from_event} "
            f"('{ev['correlation_id']}'). Chained events inherit it automatically."
        )
        sys.exit(1)

    hop = ev["hop_count"] + 1
    if hop > MAX_HOPS:
        print(f"Error: Hop cap exceeded ({hop} > {MAX_HOPS}). Chain halted to prevent oscillation.")
        sys.exit(1)
    return ev["correlation_id"], hop


def state_breaches(c2, ltv, child_loop, parent_loop):
    """State-based breaches (NODE_POINT, BPR_METRIC). Each carries a signature so it can be acknowledged."""
    cur = c2.cursor()
    cur.execute(
        """
        SELECT * FROM loop_dependencies
        WHERE child_loop_id = ? AND parent_loop_id = ? AND active = 1
          AND link_type IN ('NODE_POINT', 'BPR_METRIC')
        ORDER BY id
        """,
        (child_loop, parent_loop),
    )
    out = []
    for dep in cur.fetchall():
        rule = json.loads(dep["significance_rule"])
        if dep["link_type"] == "NODE_POINT" and ltv is not None and table_exists(ltv, "node_points"):
            lcur = ltv.cursor()
            lcur.execute("SELECT * FROM node_points WHERE loop_id = ? AND name = ?", (child_loop, dep["child_ref"]))
            np_row = lcur.fetchone()
            if not np_row:
                continue
            slip = compute_slip_days(np_row["baseline_date"], np_row["current_target_date"])
            max_slip = rule.get("max_slip_days")
            bad_statuses = [s.upper() for s in rule.get("on_status", [])]
            if (max_slip is not None and slip > max_slip) or (np_row["status"].upper() in bad_statuses):
                out.append({
                    "dep_id": dep["id"],
                    "signature": f"NP|{np_row['status']}|{np_row['baseline_date']}|{np_row['current_target_date']}",
                    "text": (
                        f"NODE_POINT '{dep['child_ref']}' -> '{dep['parent_ref']}': "
                        f"status={np_row['status']}, slip={slip:+d}d (limit: {max_slip}d)"
                    ),
                })
        elif dep["link_type"] == "BPR_METRIC" and table_exists(c2, "bpr_signals"):
            cur.execute(
                "SELECT id, metric_value, unit FROM bpr_signals WHERE bpr_code = ? ORDER BY id DESC LIMIT 1",
                (dep["child_ref"],),
            )
            sig = cur.fetchone()
            op_fn = OPS.get(rule.get("operator", ""))
            thresh = rule.get("threshold")
            if sig and op_fn and thresh is not None and op_fn(sig["metric_value"], thresh):
                out.append({
                    "dep_id": dep["id"],
                    "signature": f"BPR|{sig['id']}",
                    "text": (
                        f"BPR_METRIC '{dep['child_ref']}' -> '{dep['parent_ref']}': "
                        f"observed {sig['metric_value']}{sig['unit']} {rule['operator']} {thresh}"
                    ),
                })
    return out


def opord_breaches(c2, child_loop, parent_loop, opord):
    """OPORD-scoped breaches (DP_EVENT, CROSS_DOMAIN ME2). A new OPORD naturally starts clean."""
    cur = c2.cursor()
    out = []
    first_dep = None
    cur.execute(
        """
        SELECT * FROM loop_dependencies
        WHERE child_loop_id = ? AND parent_loop_id = ? AND active = 1
          AND link_type IN ('DP_EVENT', 'ME2_THREAT')
        ORDER BY id
        """,
        (child_loop, parent_loop),
    )
    deps = cur.fetchall()
    me2_seen = False
    for dep in deps:
        if dep["link_type"] == "DP_EVENT" and table_exists(c2, "decision_points"):
            cur.execute(
                "SELECT status, dp_name FROM decision_points WHERE opord_code = ? AND dp_code = ?",
                (opord, dep["child_ref"]),
            )
            dp_row = cur.fetchone()
            if dp_row and dp_row["status"] == "TRIGGERED":
                first_dep = first_dep or dep["id"]
                out.append(f"DP_EVENT '{dep['child_ref']}' ({dp_row['dp_name']}) TRIGGERED on {opord}")
        elif dep["link_type"] == "ME2_THREAT":
            me2_seen = True
    if table_exists(c2, "threats_me"):
        cur.execute(
            "SELECT title, severity FROM threats_me WHERE opord_code = ? AND threat_type = 'ME2' AND blast_radius = 'CROSS_DOMAIN'",
            (opord,),
        )
        me2 = cur.fetchone()
        if me2:
            # A CROSS_DOMAIN ME2 always escalates, whether or not an explicit ME2_THREAT link was configured
            if me2_seen:
                first_dep = first_dep or next(d["id"] for d in deps if d["link_type"] == "ME2_THREAT")
            out.append(f"ME2_THREAT [CROSS_DOMAIN] on {opord}: {me2['title']} ({me2['severity']})")
    return out, first_dep


def evaluate_loop(c2_db, ltv_db, args):
    c2 = get_conn(c2_db)
    cur = c2.cursor()

    cur.execute("SELECT * FROM loops WHERE loop_id = ?", (args.loop_id,))
    loop_row = cur.fetchone()
    if not loop_row:
        c2.close()
        print(f"Error: Loop '{args.loop_id}' not found in loops registry.")
        sys.exit(1)

    parent_id = loop_row["parent_loop_id"]
    if not parent_id:
        c2.close()
        print(f"Loop '{args.loop_id}' is a root loop (no parent). Decision: ABSORB_LOCAL.")
        return

    # Strict Stage 5 Guardrail: require local COMDIV sign-off on the OPORD before escalating
    if not table_exists(c2, "opords"):
        c2.close()
        print(f"Error: OPORD '{args.opord}' not found (opords table not initialized yet).")
        sys.exit(1)
    cur.execute("SELECT * FROM opords WHERE opord_code = ? AND loop_id = ?", (args.opord, args.loop_id))
    op = cur.fetchone()
    if not op:
        c2.close()
        print(f"Error: OPORD '{args.opord}' not found in loop '{args.loop_id}'.")
        sys.exit(1)
    if op["comdiv_decision"] not in ("APPROVED", "REJECTED"):
        c2.close()
        print(
            f"Error: Strict Stage 5 Guardrail — OPORD '{args.opord}' in loop '{args.loop_id}' "
            f"has COMDIV decision '{op['comdiv_decision']}' (must be APPROVED or REJECTED). "
            "Complete Stage 4 before running Stage 5."
        )
        sys.exit(1)

    corr_id, hop = resolve_chain(cur, args.loop_id, args.from_event, args.correlation_id)

    ltv = get_conn(ltv_db) if os.path.exists(ltv_db) else None
    breaches, acknowledged = [], []
    first_dep_id = None

    for b in state_breaches(c2, ltv, args.loop_id, parent_id):
        cur.execute("SELECT 1 FROM dependency_acks WHERE dependency_id = ? AND signature = ?", (b["dep_id"], b["signature"]))
        if cur.fetchone():
            acknowledged.append(b["text"])
        else:
            first_dep_id = first_dep_id or b["dep_id"]
            breaches.append(b["text"])
    if ltv:
        ltv.close()

    scoped, scoped_dep = opord_breaches(c2, args.loop_id, parent_id, args.opord)
    breaches.extend(scoped)
    first_dep_id = first_dep_id or scoped_dep

    if not breaches:
        cur.execute(
            """
            INSERT INTO escalation_events (
                correlation_id, direction, source_loop_id, target_loop_id, dependency_id,
                decision, summary, payload_json, status, hop_count
            ) VALUES (?, 'UPWARD_ESCALATION', ?, ?, NULL, 'ABSORB_LOCAL', ?, ?, 'CONSUMED', ?)
            """,
            (
                corr_id,
                args.loop_id,
                args.loop_id,
                f"OPORD {args.opord} stayed within all parent contracts.",
                json.dumps({"opord": args.opord, "breaches": [], "acknowledged": acknowledged}),
                hop,
            ),
        )
        c2.commit()
        c2.close()
        print(f"Stage 5 Gate [{args.loop_id}]: ABSORB_LOCAL (0 unacknowledged contract breaches; '{parent_id}' untouched).")
        for a in acknowledged:
            print(f"  - ACKNOWLEDGED by parent cascade (re-baseline pending): {a}")
        return

    # Anti-oscillation: a loop may escalate a given correlation chain only once
    cur.execute(
        """
        SELECT 1 FROM escalation_events
        WHERE correlation_id = ? AND source_loop_id = ? AND direction = 'UPWARD_ESCALATION' AND decision = 'ESCALATE_PARENT'
        """,
        (corr_id, args.loop_id),
    )
    if cur.fetchone():
        c2.close()
        print(f"Error: Loop '{args.loop_id}' already escalated correlation_id '{corr_id}'. Duplicate blocked.")
        sys.exit(1)

    summary = f"Escalation from {args.loop_id} ({args.opord}): " + "; ".join(breaches)
    payload = {
        "opord": args.opord,
        "breaches": breaches,
        "acknowledged": acknowledged,
        "comdiv_decision": op["comdiv_decision"],
    }
    cur.execute(
        """
        INSERT INTO escalation_events (
            correlation_id, direction, source_loop_id, target_loop_id, dependency_id,
            decision, summary, payload_json, status, hop_count
        ) VALUES (?, 'UPWARD_ESCALATION', ?, ?, ?, 'ESCALATE_PARENT', ?, ?, 'PENDING', ?)
        """,
        (corr_id, args.loop_id, parent_id, first_dep_id, summary, json.dumps(payload), hop),
    )
    eid = cur.lastrowid
    c2.commit()
    c2.close()
    print(f"Stage 5 Gate [{args.loop_id}]: ESCALATE_PARENT -> '{parent_id}' (Event #{eid}, Corr: {corr_id}, Hop: {hop}/{MAX_HOPS}).")
    for b in breaches:
        print(f"  - BREACH: {b}")
    if op["comdiv_decision"] == "REJECTED":
        print("  - NOTE: local COMDIV REJECTED this OPORD; the breach persists regardless of that verdict.")
    print(f"Auto-Chain Instruction: Run '{parent_id}' Stages 0->3 consuming Event #{eid}, then pause at '{parent_id}' Stage 4 COMDIV Gate.")


def emit_directive(c2_db, ltv_db, args):
    try:
        constraints_json = json.dumps(json.loads(args.constraints))
    except json.JSONDecodeError:
        print("Error: --constraints must be valid JSON.")
        sys.exit(1)

    c2 = get_conn(c2_db)
    cur = c2.cursor()

    # Guardrail: Parent OPORD must be APPROVED (ACTIVE) before cascading
    cur.execute("SELECT status, comdiv_decision FROM opords WHERE opord_code = ? AND loop_id = ?", (args.opord, args.loop_id))
    op = cur.fetchone()
    if not op:
        c2.close()
        print(f"Error: Parent OPORD '{args.opord}' not found in loop '{args.loop_id}'.")
        sys.exit(1)
    if op["comdiv_decision"] != "APPROVED" or op["status"] != "ACTIVE":
        c2.close()
        print(
            f"Error: Cannot cascade from '{args.opord}' — parent COMDIV must APPROVE it first "
            f"(Current: decision={op['comdiv_decision']}, status={op['status']})."
        )
        sys.exit(1)

    cur.execute("SELECT parent_loop_id FROM loops WHERE loop_id = ?", (args.child_loop_id,))
    child = cur.fetchone()
    if not child or child["parent_loop_id"] != args.loop_id:
        c2.close()
        print(f"Error: '{args.child_loop_id}' is not a direct child of '{args.loop_id}'.")
        sys.exit(1)

    corr_id, hop = resolve_chain(cur, args.loop_id, args.from_event, args.correlation_id)

    # 1. Update persistent loop_contracts
    cur.execute(
        """
        UPDATE loop_contracts SET status = 'SUPERSEDED', updated_at = CURRENT_TIMESTAMP
        WHERE parent_loop_id = ? AND child_loop_id = ? AND status = 'ACTIVE'
        """,
        (args.loop_id, args.child_loop_id),
    )
    cur.execute(
        """
        INSERT INTO loop_contracts (
            parent_loop_id, child_loop_id, source_opord_code, effet_majeur_mandate, constraints_json, status
        ) VALUES (?, ?, ?, ?, ?, 'ACTIVE')
        """,
        (args.loop_id, args.child_loop_id, args.opord, args.effet_majeur, constraints_json),
    )

    # 2. Acknowledge the child's current state-based breaches (parent has now arbitrated them).
    ltv = get_conn(ltv_db) if os.path.exists(ltv_db) else None
    acked = state_breaches(c2, ltv, args.child_loop_id, args.loop_id)
    if ltv:
        ltv.close()
    for b in acked:
        cur.execute(
            """
            INSERT OR IGNORE INTO dependency_acks (dependency_id, child_loop_id, correlation_id, signature)
            VALUES (?, ?, ?, ?)
            """,
            (b["dep_id"], args.child_loop_id, corr_id, b["signature"]),
        )

    # 3. Mark overridden child OPORDs SUPERSEDED (ACTIVE) or REWORK_REQUIRED (DRAFT)
    cur.execute(
        "UPDATE opords SET status = 'SUPERSEDED', updated_at = CURRENT_TIMESTAMP WHERE loop_id = ? AND status = 'ACTIVE'",
        (args.child_loop_id,),
    )
    superseded_cnt = cur.rowcount
    cur.execute(
        "UPDATE opords SET status = 'REWORK_REQUIRED', updated_at = CURRENT_TIMESTAMP WHERE loop_id = ? AND status = 'DRAFT'",
        (args.child_loop_id,),
    )
    rework_cnt = cur.rowcount

    # 4. Queue DOWNWARD_DIRECTIVE event
    payload = {
        "parent_opord": args.opord,
        "effet_majeur": args.effet_majeur,
        "constraints": json.loads(constraints_json),
        "superseded_child_opords": superseded_cnt,
        "rework_child_opords": rework_cnt,
        "acknowledged_breaches": [b["text"] for b in acked],
    }
    cur.execute(
        """
        INSERT INTO escalation_events (
            correlation_id, direction, source_loop_id, target_loop_id, dependency_id,
            decision, summary, payload_json, status, hop_count
        ) VALUES (?, 'DOWNWARD_DIRECTIVE', ?, ?, NULL, 'CASCADE_CHILDREN', ?, ?, 'PENDING', ?)
        """,
        (corr_id, args.loop_id, args.child_loop_id, args.summary, json.dumps(payload), hop),
    )
    eid = cur.lastrowid
    c2.commit()
    c2.close()
    print(
        f"Stage 5 Cascade [{args.loop_id} -> {args.child_loop_id}]: DOWNWARD_DIRECTIVE Event #{eid} queued "
        f"(Corr: {corr_id}, Hop: {hop}/{MAX_HOPS}; {superseded_cnt} child OPORD(s) SUPERSEDED, {rework_cnt} REWORK_REQUIRED)."
    )
    if acked:
        print(f"Acknowledged {len(acked)} existing child breach(es) for this cascade:")
        for b in acked:
            print(f"  - {b['text']}")
        print(
            f"Child Step 1: '{args.child_loop_id}' must re-baseline via add_node.py --action update_node "
            "(new baseline_date/status) before its Stage 5; unchanged state stays acknowledged, changed state is re-evaluated."
        )
    print(
        f"Auto-Chain Instruction: Run '{args.child_loop_id}' Stages 0->3 consuming Event #{eid}, "
        f"then pause at '{args.child_loop_id}' Stage 4 COMDIV Gate."
    )


def _rollup_values(c2, ltv, members, rule):
    source = rule["source"]
    values, details = [], []
    for m in members:
        kind, _, ref = m["child_ref"].partition(":")
        if source in ("node_slip_days", "node_status_count") and kind == "NODE_POINT" and ltv is not None:
            row = ltv.execute(
                "SELECT baseline_date, current_target_date, status FROM node_points WHERE loop_id = ? AND name = ?",
                (m["child_loop_id"], ref),
            ).fetchone()
            if not row:
                continue
            if source == "node_slip_days":
                v = max(0, compute_slip_days(row["baseline_date"], row["current_target_date"]))
            else:
                v = 1 if row["status"].upper() in [s.upper() for s in rule.get("status", [])] else 0
            values.append(v)
            details.append(f"{m['child_loop_id']}:{ref} ({row['status']}) = {v}")
        elif source == "bpr_value" and kind == "BPR":
            row = c2.execute(
                "SELECT metric_value, unit FROM bpr_signals WHERE bpr_code = ? ORDER BY id DESC LIMIT 1", (ref,)
            ).fetchone()
            if not row:
                continue
            values.append(row["metric_value"])
            details.append(f"{m['child_loop_id']}:{ref} = {row['metric_value']}{row['unit']}")
    return values, details


def evaluate_rollup(c2_db, ltv_db, parent_loop_id, max_combined_slip):
    c2 = get_conn(c2_db)
    ltv = get_conn(ltv_db) if os.path.exists(ltv_db) else None
    cur = c2.cursor()
    cur.execute(
        "SELECT * FROM loop_dependencies WHERE parent_loop_id = ? AND link_type = 'ROLLUP' AND active = 1 ORDER BY parent_ref, id",
        (parent_loop_id,),
    )
    rows = cur.fetchall()

    alerts = 0
    if rows:
        groups = {}
        for r in rows:
            groups.setdefault(r["parent_ref"], []).append(r)
        print(f"Roll-Up Check [{parent_loop_id}]: {len(groups)} configured rule group(s)")
        for name, members in groups.items():
            rule = json.loads(members[0]["significance_rule"])
            values, details = _rollup_values(c2, ltv, members, rule)
            agg = rule["aggregate"]
            if not values:
                agg_val = 0
            elif agg == "sum":
                agg_val = sum(values)
            elif agg == "max":
                agg_val = max(values)
            else:  # count of non-zero contributors
                agg_val = sum(1 for v in values if v > 0)
            hit = OPS[rule["operator"]](agg_val, rule["threshold"])
            alerts += 1 if hit else 0
            tag = "ROLLUP_DRIFT_ALERT" if hit else "OK"
            print(f"- [{tag}] {name}: {agg}({rule['source']}) = {agg_val} {rule['operator']} {rule['threshold']}")
            for d in details:
                print(f"    * {d}")
    else:
        # Legacy fallback: sum Node Point slip across all NODE_POINT dependencies of this parent
        cur.execute(
            "SELECT * FROM loop_dependencies WHERE parent_loop_id = ? AND link_type = 'NODE_POINT' AND active = 1",
            (parent_loop_id,),
        )
        deps = cur.fetchall()
        if not deps or ltv is None:
            print(f"Roll-Up Check [{parent_loop_id}]: No rollup rules or child NODE_POINT dependencies to aggregate.")
            c2.close()
            return
        total_slip, details = 0, []
        for d in deps:
            row = ltv.execute(
                "SELECT baseline_date, current_target_date, status FROM node_points WHERE loop_id = ? AND name = ?",
                (d["child_loop_id"], d["child_ref"]),
            ).fetchone()
            if row:
                slip = max(0, compute_slip_days(row["baseline_date"], row["current_target_date"]))
                total_slip += slip
                details.append(f"{d['child_loop_id']}:{d['child_ref']} (+{slip}d, {row['status']})")
        hit = total_slip > max_combined_slip
        alerts += 1 if hit else 0
        tag = "ROLLUP_DRIFT_ALERT" if hit else "OK"
        print(f"Roll-Up Check [{parent_loop_id}]: {tag} | Combined Child Slip = +{total_slip}d (Limit: {max_combined_slip}d)")
        for det in details:
            print(f"  - {det}")

    if alerts:
        print(f"Recommendation: open a Stage 0 INTELLIGENCE trigger on '{parent_loop_id}' to review cumulative sibling drift.")
    if ltv:
        ltv.close()
    c2.close()


def get_pending(c2_db, loop_id=None):
    c2 = get_conn(c2_db)
    cur = c2.cursor()
    if loop_id:
        cur.execute("SELECT * FROM escalation_events WHERE target_loop_id = ? AND status = 'PENDING' ORDER BY id ASC", (loop_id,))
    else:
        cur.execute("SELECT * FROM escalation_events WHERE status = 'PENDING' ORDER BY id ASC")
    rows = cur.fetchall()
    c2.close()

    if not rows:
        print("No pending escalation or directive events.")
        return
    for r in rows:
        print(
            f"- Event #{r['id']} [{r['direction']} / {r['decision']}] "
            f"{r['source_loop_id']} -> {r['target_loop_id']} (Corr: {r['correlation_id']}, Hop: {r['hop_count']})"
        )
        print(f"  Summary: {r['summary']}")


def consume_event(c2_db, event_id):
    c2 = get_conn(c2_db)
    cur = c2.cursor()
    cur.execute("UPDATE escalation_events SET status = 'CONSUMED' WHERE id = ? AND status = 'PENDING'", (event_id,))
    if cur.rowcount == 0:
        c2.close()
        print(f"Error: Pending Event #{event_id} not found.")
        sys.exit(1)
    c2.commit()
    c2.close()
    print(f"Event #{event_id} marked CONSUMED. Run the target loop's next cycle with --from_event {event_id}.")


def main():
    parser = argparse.ArgumentParser(description="Stage 5 Significance Gate & Multi-Loop Escalation Engine")
    parser.add_argument("--db", default=DEFAULT_C2_DB, help="Path to C2 SQLite database")
    parser.add_argument("--ltv_db", default=DEFAULT_LTV_DB, help="Path to LTV SQLite database")
    parser.add_argument(
        "--action",
        required=True,
        choices=["evaluate_loop", "emit_directive", "evaluate_rollup", "get_pending", "consume_event"],
    )
    parser.add_argument("--loop_id", help="Source loop ID (or target filter for get_pending)")
    parser.add_argument("--parent_loop_id", help="Parent loop ID for evaluate_rollup")
    parser.add_argument("--child_loop_id", help="Target child loop ID for emit_directive")
    parser.add_argument("--opord", help="Signed OPORD code")
    parser.add_argument("--effet_majeur", help="Updated Effet Majeur mandate for child loop")
    parser.add_argument("--constraints", help="Updated JSON constraints for child loop")
    parser.add_argument("--summary", help="Directive summary")
    parser.add_argument("--correlation_id", help="Correlation ID for a ROOT event (chained events inherit it)")
    parser.add_argument("--from_event", type=int, help="CONSUMED event that triggered this cycle; derives correlation_id and hop_count+1")
    parser.add_argument("--max_combined_slip_days", type=int, default=20, help="Legacy fallback threshold when no ROLLUP rules exist")
    parser.add_argument("--event_id", type=int, help="Event ID for consume_event")

    args = parser.parse_args()
    init_db(args.db)

    if args.action == "evaluate_loop":
        if not args.loop_id or not args.opord:
            print("Error: --loop_id and --opord are required for evaluate_loop.")
            sys.exit(1)
        evaluate_loop(args.db, args.ltv_db, args)
    elif args.action == "emit_directive":
        required = [args.loop_id, args.opord, args.child_loop_id, args.effet_majeur, args.constraints, args.summary]
        if any(v is None for v in required):
            print("Error: --loop_id, --opord, --child_loop_id, --effet_majeur, --constraints, and --summary are required.")
            sys.exit(1)
        emit_directive(args.db, args.ltv_db, args)
    elif args.action == "evaluate_rollup":
        if not args.parent_loop_id:
            print("Error: --parent_loop_id is required for evaluate_rollup.")
            sys.exit(1)
        evaluate_rollup(args.db, args.ltv_db, args.parent_loop_id, args.max_combined_slip_days)
    elif args.action == "get_pending":
        get_pending(args.db, args.loop_id)
    elif args.action == "consume_event":
        if args.event_id is None:
            print("Error: --event_id is required for consume_event.")
            sys.exit(1)
        consume_event(args.db, args.event_id)


if __name__ == "__main__":
    main()
