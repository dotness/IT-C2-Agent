#!/usr/bin/env python3
"""Zero-Downtime Migration Script: IT C2 Agent v1.0.0 -> v2.0.0 (Option A Multi-Loop Shared DB)."""

import argparse
import os
import sqlite3

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ensure_column(cur, table, col_name, col_def):
    cur.execute(f"PRAGMA table_info({table})")
    cols = {r[1] for r in cur.fetchall()}
    if cols and col_name not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")


def migrate_c2_db(c2_db_path):
    os.makedirs(os.path.dirname(os.path.abspath(c2_db_path)), exist_ok=True)
    conn = sqlite3.connect(c2_db_path)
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

    # Seed default root 'top' loop if missing
    cur.execute("""
        INSERT OR IGNORE INTO loops (loop_id, name, parent_loop_id, domain, comdiv_role, status)
        VALUES ('top', 'Enterprise IT', NULL, 'ENTERPRISE', 'IT Executive Lead', 'ACTIVE')
    """)

    # Backfill v1 tables with loop_id = 'top'
    ensure_column(cur, "bprs", "loop_id", "TEXT NOT NULL DEFAULT 'top'")
    ensure_column(cur, "bpr_signals", "loop_id", "TEXT NOT NULL DEFAULT 'top'")
    ensure_column(cur, "liaison_crs", "loop_id", "TEXT NOT NULL DEFAULT 'top'")
    ensure_column(cur, "opords", "loop_id", "TEXT NOT NULL DEFAULT 'top'")
    ensure_column(cur, "opords", "parent_opord_code", "TEXT DEFAULT ''")
    ensure_column(cur, "opords", "parent_contract_impact", "TEXT DEFAULT 'Within contracted envelope'")
    ensure_column(cur, "threats_me", "blast_radius", "TEXT DEFAULT 'LOCAL'")

    conn.commit()
    conn.close()
    print(f"Migrated C2 database: {c2_db_path}")


def migrate_ltv_db(ltv_db_path, legacy_ltv_db=None, legacy_cynefin_db=None, legacy_ooda_db=None):
    os.makedirs(os.path.dirname(os.path.abspath(ltv_db_path)), exist_ok=True)
    conn = sqlite3.connect(ltv_db_path)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ltv_vision (
            loop_id TEXT PRIMARY KEY,
            as_is TEXT,
            to_be TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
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
    cur.execute("""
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
    cur.execute("""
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
    cur.execute("""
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
    cur.execute("""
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

    # Copy legacy root ltv_database.db rows into loop_id='top' if provided and distinct
    if legacy_ltv_db and os.path.exists(legacy_ltv_db) and os.path.abspath(legacy_ltv_db) != os.path.abspath(ltv_db_path):
        old = sqlite3.connect(legacy_ltv_db)
        ocur = old.cursor()
        ocur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        old_tables = {r[0] for r in ocur.fetchall()}
        if "ltv_vision" in old_tables:
            for row in ocur.execute("SELECT as_is, to_be FROM ltv_vision LIMIT 1"):
                cur.execute("INSERT OR IGNORE INTO ltv_vision (loop_id, as_is, to_be) VALUES ('top', ?, ?)", row)
        if "cone_paths" in old_tables:
            for row in ocur.execute("SELECT name, description, status, metadata FROM cone_paths"):
                cur.execute(
                    "INSERT OR IGNORE INTO cone_paths (loop_id, name, description, status, metadata) VALUES ('top', ?, ?, ?, ?)",
                    row,
                )
        if "node_points" in old_tables:
            for row in ocur.execute("SELECT name, description, timestamp, metadata FROM node_points"):
                cur.execute(
                    "INSERT OR IGNORE INTO node_points (loop_id, name, description, timestamp, metadata) VALUES ('top', ?, ?, ?, ?)",
                    row,
                )
        if "false_cones" in old_tables:
            for row in ocur.execute("SELECT name, reason, metadata FROM false_cones"):
                cur.execute(
                    "INSERT OR IGNORE INTO false_cones (loop_id, name, reason, metadata) VALUES ('top', ?, ?, ?)",
                    row,
                )
        old.close()
        print(f"Imported legacy v1 LTV data from {legacy_ltv_db} into loop_id='top'.")

    if legacy_cynefin_db and os.path.exists(legacy_cynefin_db):
        c_old = sqlite3.connect(legacy_cynefin_db)
        ccur = c_old.cursor()
        ccur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='assessments'")
        if ccur.fetchone():
            imported_cyn = 0
            for row in ccur.execute("SELECT name, domain, reason, metadata, timestamp FROM assessments"):
                cur.execute(
                    "SELECT 1 FROM cynefin_assessments WHERE loop_id = 'top' AND name = ? AND domain = ? AND timestamp = ?",
                    (row[0], row[1], row[4]),
                )
                if not cur.fetchone():
                    cur.execute(
                        """
                        INSERT INTO cynefin_assessments (loop_id, name, domain, reason, metadata, timestamp)
                        VALUES ('top', ?, ?, ?, ?, ?)
                        """,
                        row,
                    )
                    imported_cyn += 1
            print(f"Imported {imported_cyn} legacy Cynefin assessment(s) from {legacy_cynefin_db} into loop_id='top'.")
        c_old.close()

    if legacy_ooda_db and os.path.exists(legacy_ooda_db):
        o_old = sqlite3.connect(legacy_ooda_db)
        ocur = o_old.cursor()
        ocur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='ooda_loops'")
        if ocur.fetchone():
            imported_ooda = 0
            for row in ocur.execute(
                """
                SELECT target_node, observation, orientation_analysis, anomaly_detected,
                       decision_hypothesis, action_plan, action_outcome, status, created_at, updated_at
                FROM ooda_loops
                """
            ):
                cur.execute(
                    "SELECT 1 FROM ooda_loops WHERE loop_id = 'top' AND target_node = ? AND observation = ? AND created_at = ?",
                    (row[0], row[1], row[8]),
                )
                if not cur.fetchone():
                    cur.execute(
                        """
                        INSERT INTO ooda_loops (
                            loop_id, target_node, observation, orientation_analysis, anomaly_detected,
                            decision_hypothesis, action_plan, action_outcome, status, created_at, updated_at
                        ) VALUES ('top', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        row,
                    )
                    imported_ooda += 1
            print(f"Imported {imported_ooda} legacy OODA loop(s) from {legacy_ooda_db} into loop_id='top'.")
        o_old.close()

    conn.commit()
    conn.close()
    print(f"Migrated LTV database: {ltv_db_path}")


def main():
    parser = argparse.ArgumentParser(description="Migrate IT C2 Agent SQLite DBs from v1.0.0 to v2.0.0 (Option A)")
    parser.add_argument("--c2_db", default=os.path.join(REPO_ROOT, "state", "c2_state.db"))
    parser.add_argument("--ltv_db", default=os.path.join(REPO_ROOT, "state", "ltv_database.db"))
    parser.add_argument("--legacy_ltv_db", default=os.path.join(REPO_ROOT, "ltv_database.db"))
    parser.add_argument(
        "--legacy_cynefin_db",
        default=os.path.join(REPO_ROOT, "skills", "cone-of-uncertainty", "cynefin-domain-assessor", "scripts", "cynefin.db"),
    )
    parser.add_argument(
        "--legacy_ooda_db",
        default=os.path.join(REPO_ROOT, "skills", "cone-of-uncertainty", "ooda-loop-navigator", "scripts", "ooda.db"),
    )
    args = parser.parse_args()

    migrate_c2_db(args.c2_db)
    migrate_ltv_db(args.ltv_db, args.legacy_ltv_db, args.legacy_cynefin_db, args.legacy_ooda_db)
    print("Migration v1 -> v2 complete.")


if __name__ == "__main__":
    main()
