#!/usr/bin/env python3
"""End-to-End Test for IT C2 Agent v2.0.0 (Option A: Hierarchical Multi-Loop Architecture)."""

import os
import sqlite3
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd, cwd, expect_fail=False):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if expect_fail:
        assert result.returncode != 0, f"Expected failure, but succeeded: {' '.join(cmd)}\nSTDOUT:\n{result.stdout}"
    else:
        assert result.returncode == 0, (
            f"Command failed ({result.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
    return result.stdout + result.stderr


def test_v2_multiloop_e2e():
    with tempfile.TemporaryDirectory(prefix="it_c2_v2_e2e_") as tmpdir:
        c2_db = os.path.join(tmpdir, "state", "c2_state.db")
        ltv_db = os.path.join(tmpdir, "state", "ltv_database.db")

        loops_script = os.path.join(REPO_ROOT, "skills/loop-registry/scripts/manage_loops.py")
        esc_script = os.path.join(REPO_ROOT, "skills/loop-escalator/scripts/evaluate_escalation.py")
        cone_script = os.path.join(REPO_ROOT, "skills/cone-of-uncertainty/ltv-cone-manager/scripts/manage_cone.py")
        node_script = os.path.join(REPO_ROOT, "skills/cone-of-uncertainty/node-point-adder/scripts/add_node.py")
        fc_script = os.path.join(REPO_ROOT, "skills/cone-of-uncertainty/false-cone-detector/scripts/log_false_cone.py")
        bpr_script = os.path.join(REPO_ROOT, "skills/bpr-tracker/scripts/manage_bpr.py")
        wargame_script = os.path.join(REPO_ROOT, "skills/threat-wargamer/scripts/wargame.py")
        opord_script = os.path.join(REPO_ROOT, "skills/medo-opord-builder/scripts/manage_opord.py")
        migrate_script = os.path.join(REPO_ROOT, "scripts/migrate_v1_to_v2.py")

        # 1. Register 3-loop hierarchy: top -> sec-compliance, data-apps
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "add_loop",
            "--loop_id", "top", "--name", "Enterprise Digital Platform 2027",
            "--domain", "ENTERPRISE", "--comdiv_role", "CIO",
        ], cwd=tmpdir)
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "add_loop",
            "--loop_id", "sec-compliance", "--name", "Security & Regulatory Compliance",
            "--parent", "top", "--domain", "SECURITY", "--comdiv_role", "CISO",
        ], cwd=tmpdir)
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "add_loop",
            "--loop_id", "data-apps", "--name", "Data & Customer Applications",
            "--parent", "top", "--domain", "DATA_APPS", "--comdiv_role", "Head of Data",
        ], cwd=tmpdir)


        # --- Hardening guardrails (hierarchy integrity & referential validation) ---
        err = run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "add_loop",
            "--loop_id", "sec-compliance", "--name", "x", "--parent", "sec-compliance",
            "--domain", "SECURITY", "--comdiv_role", "CISO",
        ], cwd=tmpdir, expect_fail=True)
        assert "cannot be its own parent" in err
        err = run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "add_loop",
            "--loop_id", "top", "--name", "x", "--parent", "data-apps",
            "--domain", "ENTERPRISE", "--comdiv_role", "CIO",
        ], cwd=tmpdir, expect_fail=True)
        assert "would create a cycle" in err
        err = run([
            sys.executable, loops_script, "--db", c2_db, "--action", "set_contract",
            "--parent_loop_id", "data-apps", "--child_loop_id", "sec-compliance",
            "--source_opord", "X", "--effet_majeur", "e", "--constraints", "{}",
        ], cwd=tmpdir, expect_fail=True)
        assert "not a direct child" in err
        err = run([
            sys.executable, cone_script, "--db", ltv_db, "--loop_id", "ghost-loop",
            "--action", "set_vision", "--as_is", "a", "--to_be", "b",
        ], cwd=tmpdir, expect_fail=True)
        assert "Unknown loop_id 'ghost-loop'" in err
        err = run([
            sys.executable, node_script, "--db", ltv_db, "--loop_id", "top", "--action", "add_node",
            "--name", "NP-BAD-DATE", "--description", "d", "--timestamp", "t", "--baseline_date", "2027-13-45",
        ], cwd=tmpdir, expect_fail=True)
        assert "valid ISO date" in err

        # 2. Seed scoped LTV Visions & Node Points with baseline_date + current_target_date
        for lid, as_is, to_be in [
            ("top", "Centralized EU/Global Lake", "Compliant EU Digital Platform Q3 2027"),
            ("sec-compliance", "Central IAM & Audit", "EU Regional KMS & Audit Certified"),
            ("data-apps", "Central PII Warehouse", "Compliant Customer Analytics v2"),
        ]:
            run([
                sys.executable, cone_script, "--db", ltv_db, "--loop_id", lid,
                "--action", "set_vision", "--as_is", as_is, "--to_be", to_be,
            ], cwd=tmpdir)

        run([
            sys.executable, node_script, "--db", ltv_db, "--loop_id", "top", "--action", "add_node",
            "--name", "NP-TOP-EU-Launch-Q3", "--description", "EU Platform Launch",
            "--timestamp", "Q3-2027", "--baseline_date", "2027-07-01",
        ], cwd=tmpdir)
        run([
            sys.executable, node_script, "--db", ltv_db, "--loop_id", "sec-compliance", "--action", "add_node",
            "--name", "NP-SEC-Audit-Cert", "--description", "EU Audit Certification",
            "--timestamp", "Q2-2027", "--baseline_date", "2027-06-01",
        ], cwd=tmpdir)
        run([
            sys.executable, node_script, "--db", ltv_db, "--loop_id", "data-apps", "--action", "add_node",
            "--name", "NP-DATA-Analytics-v2", "--description", "Analytics v2 Pipeline",
            "--timestamp", "Q2-2027", "--baseline_date", "2027-06-01",
        ], cwd=tmpdir)

        # Negative Validation Test: linking nonexistent Node Point MUST FAIL
        err = run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "link_dependency",
            "--child_loop_id", "sec-compliance", "--parent_loop_id", "top",
            "--link_type", "NODE_POINT", "--child_ref", "NP-DOES-NOT-EXIST", "--parent_ref", "NP-TOP-EU-Launch-Q3",
            "--rule", '{"max_slip_days": 14}',
        ], cwd=tmpdir, expect_fail=True)
        assert "Validation failed" in err

        # Valid dependency links & BPRs
        run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "sec-compliance", "--action", "add_bpr",
            "--code", "BPR-SEC-CRITICAL-GAPS", "--domain", "Security",
            "--question", "Open critical regulatory audit gaps",
            "--node_point", "NP-SEC-Audit-Cert", "--metric", "critical_gaps", "--operator", ">", "--threshold", "2",
        ], cwd=tmpdir)
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "link_dependency",
            "--child_loop_id", "sec-compliance", "--parent_loop_id", "top",
            "--link_type", "NODE_POINT", "--child_ref", "NP-SEC-Audit-Cert", "--parent_ref", "NP-TOP-EU-Launch-Q3",
            "--rule", '{"max_slip_days": 14, "on_status": ["SLIPPED", "RETIRED"]}',
        ], cwd=tmpdir)
        # Parent BPR must exist (referential validation)
        err = run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "link_dependency",
            "--child_loop_id", "sec-compliance", "--parent_loop_id", "top",
            "--link_type", "BPR_METRIC", "--child_ref", "BPR-SEC-CRITICAL-GAPS", "--parent_ref", "BPR-TOP-AUDIT-READINESS",
            "--rule", '{"operator": ">", "threshold": 2}',
        ], cwd=tmpdir, expect_fail=True)
        assert "parent BPR 'BPR-TOP-AUDIT-READINESS' not found" in err
        run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "top", "--action", "add_bpr",
            "--code", "BPR-TOP-AUDIT-READINESS", "--domain", "Enterprise",
            "--question", "Is the enterprise audit-ready for EU launch?",
        ], cwd=tmpdir)
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "link_dependency",
            "--child_loop_id", "sec-compliance", "--parent_loop_id", "top",
            "--link_type", "BPR_METRIC", "--child_ref", "BPR-SEC-CRITICAL-GAPS", "--parent_ref", "BPR-TOP-AUDIT-READINESS",
            "--rule", '{"operator": ">", "threshold": 2}',
        ], cwd=tmpdir)
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "link_dependency",
            "--child_loop_id", "data-apps", "--parent_loop_id", "top",
            "--link_type", "NODE_POINT", "--child_ref", "NP-DATA-Analytics-v2", "--parent_ref", "NP-TOP-EU-Launch-Q3",
            "--rule", '{"max_slip_days": 14, "on_status": ["SLIPPED", "RETIRED"]}',
        ], cwd=tmpdir)

        # Persistent Top-Down Contracts
        run([
            sys.executable, loops_script, "--db", c2_db, "--action", "set_contract",
            "--parent_loop_id", "top", "--child_loop_id", "data-apps",
            "--source_opord", "OPORD-TOP-01",
            "--effet_majeur", "Deliver Analytics v2 within 4h batch SLA",
            "--constraints", '{"max_slip_days": 14, "sla_hours": 4}',
        ], cwd=tmpdir)

        # =========================================================================
        # EXAMPLE 1: Data & Apps ETL Swap -> ABSORB_LOCAL
        # =========================================================================
        run([
            sys.executable, opord_script, "--db", c2_db, "--loop_id", "data-apps", "--action", "create_opord",
            "--opord", "OPORD-DATA-04", "--parent_opord", "OPORD-TOP-01",
            "--title", "Open-Source ETL Connector Swap", "--trigger_type", "INTELLIGENCE",
            "--trigger_summary", "Legacy connector deprecated; OSS replacement adds 15m batch time",
            "--comdiv_role", "Head of Data", "--node_points", "NP-DATA-Analytics-v2",
            "--baseline", "2h batch runtime", "--cynefin", "Clear", "--cone_index", "Low Variance",
            "--mission", "Swap nightly ETL connector", "--effet_majeur", "Zero reporting disruption under 4h SLA",
        ], cwd=tmpdir)
        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "set_decision",
            "--opord", "OPORD-DATA-04", "--decision", "APPROVED", "--selected_ma", "MA1",
        ], cwd=tmpdir)
        out = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "evaluate_loop",
            "--loop_id", "data-apps", "--opord", "OPORD-DATA-04", "--correlation_id", "CORR-EX1",
        ], cwd=tmpdir)
        assert "ABSORB_LOCAL" in out

        # =========================================================================
        # EXAMPLE 2: Security Data-Residency Mandate -> ESCALATE_PARENT -> CASCADE
        # =========================================================================
        run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "sec-compliance", "--action", "log_signal",
            "--code", "BPR-SEC-CRITICAL-GAPS", "--value", "5", "--unit", " gaps",
            "--summary", "EU residency & KMS mandate opened 5 critical gaps", "--source", "Legal-Audit",
        ], cwd=tmpdir)
        run([
            sys.executable, node_script, "--db", ltv_db, "--loop_id", "sec-compliance", "--action", "update_node",
            "--name", "NP-SEC-Audit-Cert", "--current_target_date", "2027-08-15", "--status", "SLIPPED",
        ], cwd=tmpdir)
        run([
            sys.executable, opord_script, "--db", c2_db, "--loop_id", "sec-compliance", "--action", "create_opord",
            "--opord", "OPORD-SEC-01", "--parent_opord", "OPORD-TOP-01",
            "--title", "EU Residency Mandate Impact", "--trigger_type", "INTELLIGENCE",
            "--trigger_summary", "Strict regional KMS mandate slips audit by +75d",
            "--comdiv_role", "CISO", "--node_points", "NP-SEC-Audit-Cert",
            "--baseline", "5 critical gaps", "--cynefin", "Complicated", "--cone_index", "High Variance",
            "--mission", "Assess local security mitigations", "--effet_majeur", "Close audit gaps or escalate",
            "--parent_impact", "Breaches NP-TOP-EU-Launch-Q3 by +75d",
        ], cwd=tmpdir)
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "define_threat",
            "--opord", "OPORD-SEC-01", "--threat_type", "ME2", "--blast_radius", "CROSS_DOMAIN",
            "--title", "Regulatory Launch Block", "--description", "Cross-border PII replication illegal",
            "--severity", "CRITICAL",
        ], cwd=tmpdir)
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "add_coa",
            "--opord", "OPORD-SEC-01", "--ma_code", "MA1", "--title", "Escalate Architectural Pivot",
            "--description", "No security-only patch; escalate to Top for sovereign tenant pivot",
            "--impact", "Protects compliance", "--cost", "Pending Top", "--complexity", "High",
        ], cwd=tmpdir)
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "score_confrontation",
            "--opord", "OPORD-SEC-01", "--ma_code", "MA1", "--threat_type", "ME2",
            "--resilience", "MODERATE", "--failure_modes", "Requires Data & Apps topology change",
        ], cwd=tmpdir)

        # Negative Guardrail: Strict Stage 5 MUST FAIL before CISO signs Stage 4
        err = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "evaluate_loop",
            "--loop_id", "sec-compliance", "--opord", "OPORD-SEC-01", "--correlation_id", "CORR-2027-042",
        ], cwd=tmpdir, expect_fail=True)
        assert "Strict Stage 5 Guardrail" in err

        # CISO signs Stage 4 -> Stage 5 fires ESCALATE_PARENT
        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "set_decision",
            "--opord", "OPORD-SEC-01", "--decision", "APPROVED", "--selected_ma", "MA1",
            "--directives", "No local mitigation; escalate to CIO.",
        ], cwd=tmpdir)
        esc_out = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "evaluate_loop",
            "--loop_id", "sec-compliance", "--opord", "OPORD-SEC-01", "--correlation_id", "CORR-2027-042",
        ], cwd=tmpdir)
        assert "ESCALATE_PARENT -> 'top'" in esc_out
        assert "slip=+75d" in esc_out
        assert "CROSS_DOMAIN" in esc_out

        # Negative Guardrail: Duplicate escalation with same correlation_id MUST FAIL
        err = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "evaluate_loop",
            "--loop_id", "sec-compliance", "--opord", "OPORD-SEC-01", "--correlation_id", "CORR-2027-042",
        ], cwd=tmpdir, expect_fail=True)
        assert "Duplicate blocked" in err

        # Top loop consumes escalation, wargames & approves MA2
        pend = run([sys.executable, esc_script, "--db", c2_db, "--action", "get_pending", "--loop_id", "top"], cwd=tmpdir)
        assert "CORR-2027-042" in pend
        run([sys.executable, esc_script, "--db", c2_db, "--action", "consume_event", "--event_id", "2"], cwd=tmpdir)

        run([
            sys.executable, opord_script, "--db", c2_db, "--loop_id", "top", "--action", "create_opord",
            "--opord", "OPORD-TOP-09", "--title", "Sovereign Tenants + Federated Queries Pivot",
            "--trigger_type", "CHILD_ESCALATION", "--trigger_summary", "sec-compliance +75d residency breach",
            "--comdiv_role", "CIO", "--node_points", "NP-TOP-EU-Launch-Q3",
            "--baseline", "Centralized Lake blocked in EU", "--cynefin", "Complicated", "--cone_index", "Converging",
            "--mission", "Pivot EU platform to Sovereign Tenants + Federated Queries",
            "--effet_majeur", "Launch EU platform in Q3 with zero cross-border PII replication",
        ], cwd=tmpdir)
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "define_threat",
            "--opord", "OPORD-TOP-09", "--threat_type", "ME2", "--title", "EU Regulatory Block",
            "--description", "Fines or launch halt", "--severity", "CRITICAL",
        ], cwd=tmpdir)
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "add_coa",
            "--opord", "OPORD-TOP-09", "--ma_code", "MA2", "--title", "Regional Sovereign Tenants + Federated Queries",
            "--description", "Regional KMS + federated analytics", "--impact", "Meets Q3 EU launch",
            "--cost", "+12% infra OPEX", "--complexity", "Moderate",
        ], cwd=tmpdir)
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "score_confrontation",
            "--opord", "OPORD-TOP-09", "--ma_code", "MA2", "--threat_type", "ME2",
            "--resilience", "STRONG", "--failure_modes", "Query latency on cross-region joins",
        ], cwd=tmpdir)

        # Negative Guardrail: emit_directive before CIO signs OPORD-TOP-09 MUST FAIL
        err = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "emit_directive",
            "--loop_id", "top", "--opord", "OPORD-TOP-09", "--child_loop_id", "data-apps",
            "--effet_majeur", "Federated Queries", "--constraints", '{"residency": "EU-REGIONAL"}',
            "--summary", "Pivot data-apps", "--from_event", "2",
        ], cwd=tmpdir, expect_fail=True)
        assert "parent COMDIV must APPROVE" in err

        # CIO signs OPORD-TOP-09 -> emit_directive auto-derives correlation_id & hop_count=2 from Event #2
        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "set_decision",
            "--opord", "OPORD-TOP-09", "--decision", "APPROVED", "--selected_ma", "MA2",
        ], cwd=tmpdir)
        casc_out = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "emit_directive",
            "--loop_id", "top", "--opord", "OPORD-TOP-09", "--child_loop_id", "data-apps",
            "--effet_majeur", "Eliminate cross-region PII replication; align on Federated Queries",
            "--constraints", '{"residency": "EU-REGIONAL", "max_slip_days": 14}',
            "--summary", "Top MA2 approved: pivot Data & Apps to Federated Regional Queries",
            "--from_event", "2",
        ], cwd=tmpdir)
        assert "1 child OPORD(s) SUPERSEDED" in casc_out
        assert "Corr: CORR-2027-042, Hop: 2/4" in casc_out

        # Cascade to sec-compliance too: acknowledges its current breached state so unchanged node won't re-escalate
        casc_sec = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "emit_directive",
            "--loop_id", "top", "--opord", "OPORD-TOP-09", "--child_loop_id", "sec-compliance",
            "--effet_majeur", "Re-baseline audit to Regional KMS",
            "--constraints", '{"residency": "EU-REGIONAL"}',
            "--summary", "Top MA2 approved: re-baseline Security to Regional KMS",
            "--from_event", "2",
        ], cwd=tmpdir)
        assert "Acknowledged 2 existing child breach(es)" in casc_sec
        assert "Corr: CORR-2027-042, Hop: 2/4" in casc_sec

        # Consume sec-compliance directive (Event #4) -> new OPORD without changing node stays ABSORB_LOCAL (acknowledged!)
        run([sys.executable, esc_script, "--db", c2_db, "--action", "consume_event", "--event_id", "4"], cwd=tmpdir)
        run([
            sys.executable, opord_script, "--db", c2_db, "--loop_id", "sec-compliance", "--action", "create_opord",
            "--opord", "OPORD-SEC-02", "--parent_opord", "OPORD-TOP-09",
            "--title", "Regional KMS Audit Plan", "--trigger_type", "PARENT_DIRECTIVE",
            "--trigger_summary", "Top MA2 regional KMS directive", "--comdiv_role", "CISO",
            "--node_points", "NP-SEC-Audit-Cert", "--baseline", "Regional KMS scope",
            "--cynefin", "Clear", "--cone_index", "Converging",
            "--mission", "Certify Regional KMS", "--effet_majeur", "Pass EU audit under Regional KMS",
        ], cwd=tmpdir)
        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "set_decision",
            "--opord", "OPORD-SEC-02", "--decision", "APPROVED", "--selected_ma", "MA1",
        ], cwd=tmpdir)
        ack_out = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "evaluate_loop",
            "--loop_id", "sec-compliance", "--opord", "OPORD-SEC-02", "--from_event", "4",
        ], cwd=tmpdir)
        assert "ABSORB_LOCAL" in ack_out
        assert "ACKNOWLEDGED by parent cascade" in ack_out

        # Negative Guardrail: auto-derived hop_count > 4 MUST FAIL (simulate hop=4 consumed event)
        hconn = sqlite3.connect(c2_db)
        hconn.execute(
            """
            INSERT INTO escalation_events (
                correlation_id, direction, source_loop_id, target_loop_id, decision, summary, status, hop_count
            ) VALUES ('CORR-HOPCAP', 'UPWARD_ESCALATION', 'data-apps', 'top', 'ESCALATE_PARENT', 'Hop 4 test', 'CONSUMED', 4)
            """
        )
        hop4_id = hconn.execute("SELECT last_insert_rowid()").fetchone()[0]
        hconn.commit()
        hconn.close()
        err = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "emit_directive",
            "--loop_id", "top", "--opord", "OPORD-TOP-09", "--child_loop_id", "data-apps",
            "--effet_majeur", "Hop cap test", "--constraints", "{}",
            "--summary", "Hop cap test", "--from_event", str(hop4_id),
        ], cwd=tmpdir, expect_fail=True)
        assert "Hop cap exceeded" in err

        # BPR naming convention warning check (child loop without loop prefix warns, still succeeds)
        warn_out = run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "data-apps", "--action", "add_bpr",
            "--code", "BPR-MISC-99", "--domain", "Budget", "--question", "Budget overrun %",
        ], cwd=tmpdir)
        assert "Warning: BPR code 'BPR-MISC-99'" in warn_out

        # =========================================================================
        # EXAMPLE 3: Governed Global False Cone (PROPOSED by child, CONFIRMED by top)
        # =========================================================================
        run([
            sys.executable, fc_script, "--db", ltv_db, "--loop_id", "data-apps", "--action", "log_cone",
            "--name", "Zero-Governance Data Mesh", "--propose_global",
            "--reason", "Zero audit trail and failed enterprise PoCs",
        ], cwd=tmpdir)

        # Negative Guardrail: child cannot confirm global
        err = run([
            sys.executable, fc_script, "--db", ltv_db, "--loop_id", "data-apps", "--action", "confirm_global",
            "--name", "Zero-Governance Data Mesh",
        ], cwd=tmpdir, expect_fail=True)
        assert "Only loop_id='top' B2" in err

        # Top B2 confirms global -> visible to sec-compliance
        run([
            sys.executable, fc_script, "--db", ltv_db, "--loop_id", "top", "--action", "confirm_global",
            "--name", "Zero-Governance Data Mesh",
        ], cwd=tmpdir)
        sec_cones = run([
            sys.executable, fc_script, "--db", ltv_db, "--loop_id", "sec-compliance", "--action", "get_cones",
        ], cwd=tmpdir)
        assert "Zero-Governance Data Mesh" in sec_cones and "Global: CONFIRMED" in sec_cones

        # =========================================================================
        # CONFIGURED ROLL-UP RULES (Node Slips + BPR Metrics) & MIGRATION CHECK
        # =========================================================================
        # Legacy fallback rollup (no ROLLUP rows yet)
        rollup_out = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "evaluate_rollup",
            "--parent_loop_id", "top", "--max_combined_slip_days", "20",
        ], cwd=tmpdir)
        assert "ROLLUP_DRIFT_ALERT" in rollup_out

        # Configured ROLLUP rules: summed budget overrun across siblings (6% + 7% = 13% > 10%)
        run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "sec-compliance", "--action", "add_bpr",
            "--code", "BPR-SEC-BUDGET", "--domain", "Budget", "--question", "Security budget overrun %",
        ], cwd=tmpdir)
        run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "data-apps", "--action", "add_bpr",
            "--code", "BPR-DATA-BUDGET", "--domain", "Budget", "--question", "Data budget overrun %",
        ], cwd=tmpdir)
        run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "sec-compliance", "--action", "log_signal",
            "--code", "BPR-SEC-BUDGET", "--value", "6.0", "--unit", "%", "--summary", "+6% KMS spend",
        ], cwd=tmpdir)
        run([
            sys.executable, bpr_script, "--db", c2_db, "--loop_id", "data-apps", "--action", "log_signal",
            "--code", "BPR-DATA-BUDGET", "--value", "7.0", "--unit", "%", "--summary", "+7% federated query spend",
        ], cwd=tmpdir)
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "link_dependency",
            "--child_loop_id", "sec-compliance", "--parent_loop_id", "top",
            "--link_type", "ROLLUP", "--child_ref", "BPR:BPR-SEC-BUDGET", "--parent_ref", "ROLLUP-BUDGET-OVERRUN",
            "--rule", '{"source": "bpr_value", "aggregate": "sum", "operator": ">", "threshold": 10.0}',
        ], cwd=tmpdir)
        run([
            sys.executable, loops_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "link_dependency",
            "--child_loop_id", "data-apps", "--parent_loop_id", "top",
            "--link_type", "ROLLUP", "--child_ref", "BPR:BPR-DATA-BUDGET", "--parent_ref", "ROLLUP-BUDGET-OVERRUN",
            "--rule", '{"source": "bpr_value", "aggregate": "sum", "operator": ">", "threshold": 10.0}',
        ], cwd=tmpdir)
        rollup_cfg = run([
            sys.executable, esc_script, "--db", c2_db, "--ltv_db", ltv_db, "--action", "evaluate_rollup",
            "--parent_loop_id", "top",
        ], cwd=tmpdir)
        assert "[ROLLUP_DRIFT_ALERT] ROLLUP-BUDGET-OVERRUN: sum(bpr_value) = 13.0 > 10.0" in rollup_cfg

        # Test migration script on a fresh legacy v1 DB (LTV + Cynefin + OODA)
        mig_c2 = os.path.join(tmpdir, "mig_c2.db")
        mig_ltv = os.path.join(tmpdir, "mig_ltv.db")
        legacy_ltv = os.path.join(tmpdir, "legacy_ltv.db")
        legacy_cyn = os.path.join(tmpdir, "legacy_cynefin.db")
        legacy_ooda = os.path.join(tmpdir, "legacy_ooda.db")

        lconn = sqlite3.connect(legacy_ltv)
        lconn.execute("CREATE TABLE ltv_vision (id INTEGER PRIMARY KEY, as_is TEXT, to_be TEXT)")
        lconn.execute("INSERT INTO ltv_vision VALUES (1, 'Old AS-IS', 'Old TO-BE')")
        lconn.commit()
        lconn.close()

        cconn = sqlite3.connect(legacy_cyn)
        cconn.execute("CREATE TABLE assessments (id INTEGER PRIMARY KEY, name TEXT, domain TEXT, reason TEXT, metadata TEXT, timestamp TEXT)")
        cconn.execute("INSERT INTO assessments VALUES (1, 'Legacy Signal', 'Complicated', 'Testable', NULL, '2026-12-19')")
        cconn.commit()
        cconn.close()

        oconn = sqlite3.connect(legacy_ooda)
        oconn.execute("""CREATE TABLE ooda_loops (
            id INTEGER PRIMARY KEY, target_node TEXT, observation TEXT, orientation_analysis TEXT,
            anomaly_detected BOOLEAN, decision_hypothesis TEXT, action_plan TEXT, action_outcome TEXT,
            status TEXT, created_at TEXT, updated_at TEXT
        )""")
        oconn.execute("INSERT INTO ooda_loops VALUES (1, 'Legacy-Node', 'Obs', NULL, 0, NULL, NULL, NULL, 'Observing', '2026-12-19', '2026-12-19')")
        oconn.commit()
        oconn.close()

        mig_out = run([
            sys.executable, migrate_script, "--c2_db", mig_c2, "--ltv_db", mig_ltv,
            "--legacy_ltv_db", legacy_ltv, "--legacy_cynefin_db", legacy_cyn, "--legacy_ooda_db", legacy_ooda,
        ], cwd=tmpdir)
        assert "Migration v1 -> v2 complete." in mig_out
        assert "Imported 1 legacy Cynefin assessment(s)" in mig_out
        assert "Imported 1 legacy OODA loop(s)" in mig_out
        # Idempotency check: second run must import 0 duplicates
        mig_out2 = run([
            sys.executable, migrate_script, "--c2_db", mig_c2, "--ltv_db", mig_ltv,
            "--legacy_ltv_db", legacy_ltv, "--legacy_cynefin_db", legacy_cyn, "--legacy_ooda_db", legacy_ooda,
        ], cwd=tmpdir)
        assert "Imported 0 legacy Cynefin assessment(s)" in mig_out2
        assert "Imported 0 legacy OODA loop(s)" in mig_out2
        vis_out = run([sys.executable, cone_script, "--db", mig_ltv, "--loop_id", "top", "--action", "get_vision"], cwd=tmpdir)
        assert "Old AS-IS" in vis_out and "Old TO-BE" in vis_out

        print("ALL V2 MULTI-LOOP E2E TESTS PASSED!")


if __name__ == "__main__":
    test_v2_multiloop_e2e()
