#!/usr/bin/env python3
"""End-to-End Test for the IT C2 Decision-Making Loop (B2 LTV -> B5+B6 -> Wargaming -> COMDIV -> DP Trigger)."""

import os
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


def test_e2e_decision_loop():
    with tempfile.TemporaryDirectory(prefix="it_c2_e2e_") as tmpdir:
        c2_db = os.path.join(tmpdir, "c2_state.db")
        opord_md = os.path.join(tmpdir, "OPORD-2026-01.md")

        bpr_script = os.path.join(REPO_ROOT, "skills/bpr-tracker/scripts/manage_bpr.py")
        cr_script = os.path.join(REPO_ROOT, "skills/liaison-report-ingestor/scripts/ingest_cr.py")
        wargame_script = os.path.join(REPO_ROOT, "skills/threat-wargamer/scripts/wargame.py")
        opord_script = os.path.join(REPO_ROOT, "skills/medo-opord-builder/scripts/manage_opord.py")
        dp_script = os.path.join(REPO_ROOT, "skills/dp-gate-evaluator/scripts/evaluate_dp.py")

        cynefin_script = os.path.join(REPO_ROOT, "skills/cone-of-uncertainty/cynefin-domain-assessor/scripts/assess_domain.py")
        cone_script = os.path.join(REPO_ROOT, "skills/cone-of-uncertainty/ltv-cone-manager/scripts/manage_cone.py")
        node_script = os.path.join(REPO_ROOT, "skills/cone-of-uncertainty/node-point-adder/scripts/add_node.py")
        false_cone_script = os.path.join(REPO_ROOT, "skills/cone-of-uncertainty/false-cone-detector/scripts/log_false_cone.py")

        # 0. Sanity: evaluate_all on empty DB does not crash
        out = run([sys.executable, dp_script, "--db", c2_db, "--action", "evaluate_all"], cwd=tmpdir)
        assert "No armed Decision Points" in out

        # Stage 0: Trigger Intake — BPRs & 5-Line CR de Liaison (including Watermelon test)
        run([
            sys.executable, bpr_script, "--db", c2_db, "--action", "add_bpr",
            "--code", "BPR-1", "--domain", "Delivery Velocity",
            "--question", "Does automated CI failure triage achieve >= 75% accuracy?",
            "--sensor", "CI telemetry + OL reports",
            "--node_point", "Unified CI/CD Platform Gateway",
            "--metric", "triage_accuracy_pct", "--operator", ">=", "--threshold", "75.0",
            "--owner", "B5",
        ], cwd=tmpdir)

        run([
            sys.executable, bpr_script, "--db", c2_db, "--action", "log_signal",
            "--code", "BPR-1", "--value", "84.0", "--unit", "%",
            "--summary", "Baseline benchmark reached 84% diagnostic accuracy",
            "--source", "Internal-CI-Eval",
        ], cwd=tmpdir)

        # Clean AMBER CR
        run([
            sys.executable, cr_script, "--db", c2_db, "--action", "submit_cr",
            "--team", "Core-Platform", "--opord", "OPORD-2026-01",
            "--adoption", "45/100 active engineers (45%)", "--adoption_pct", "45",
            "--velocity", "MTTR reduced by 22% on integration failures",
            "--blocker", "SSO token refresh timeout on staging", "--blocker_severity", "MEDIUM",
            "--shadow_it", "None", "--rag", "AMBER",
            "--justification", "Solid velocity gain; staging auth fix pending",
        ], cwd=tmpdir)

        # Watermelon GREEN CR (low adoption + HIGH blocker)
        out = run([
            sys.executable, cr_script, "--db", c2_db, "--action", "submit_cr",
            "--team", "Legacy-Apps", "--opord", "OPORD-2026-01",
            "--adoption", "8/100 active engineers (8%)", "--adoption_pct", "8",
            "--velocity", "Tool bypassed during release crunch",
            "--blocker", "Build log parser crashes on large logs", "--blocker_severity", "HIGH",
            "--shadow_it", "Team using manual grep scripts", "--rag", "GREEN",
            "--justification", "Everything looks fine",
        ], cwd=tmpdir)
        assert "WATERMELON ANOMALY DETECTED" in out

        audit_out = run([sys.executable, cr_script, "--db", c2_db, "--action", "audit_watermelon"], cwd=tmpdir)
        assert "1 ANOMALY(IES) DETECTED" in audit_out

        # Stage 1: B2 Intelligence & Cone-of-Uncertainty LTV Update
        run([
            sys.executable, cynefin_script, "--action", "log_assessment",
            "--name", "CI Triage Modernization", "--domain", "Complicated",
            "--reason", "Cause-and-effect is analyzable via internal CI benchmarks",
        ], cwd=tmpdir)

        run([
            sys.executable, cone_script, "--action", "set_vision",
            "--as_is", "Manual CI failure triage consuming 40% senior engineering time",
            "--to_be", "Self-service, policy-compliant automated CI/CD platform",
        ], cwd=tmpdir)

        run([
            sys.executable, cone_script, "--action", "add_path",
            "--name", "Self-Hosted CI Triage Gateway",
            "--description", "Containerized internal diagnostic service on Kubernetes",
            "--status", "hypothetical",
        ], cwd=tmpdir)

        run([
            sys.executable, cone_script, "--action", "update_path_status",
            "--name", "Self-Hosted CI Triage Gateway", "--status", "aligned",
        ], cwd=tmpdir)

        run([
            sys.executable, node_script, "--action", "add_node",
            "--name", "Unified CI/CD Platform Gateway",
            "--description", "Centralized authenticated gateway for build telemetry and triage",
            "--timestamp", "Milestone-1",
        ], cwd=tmpdir)

        run([
            sys.executable, false_cone_script, "--action", "log_cone",
            "--name", "Opaque Unvetted SaaS Triage Bot",
            "--reason", "Violates internal data egress policy and creates vendor lock-in",
        ], cwd=tmpdir)

        # B2 Threat Modeling (ME1 & ME2)
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "define_threat",
            "--opord", "OPORD-2026-01", "--threat_type", "ME1",
            "--title", "Fragmented Squad Adoption",
            "--description", "Engineers bypass tooling if latency or false positives are high",
            "--bpr", "BPR-1", "--severity", "HIGH",
        ], cwd=tmpdir)

        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "define_threat",
            "--opord", "OPORD-2026-01", "--threat_type", "ME2",
            "--title", "Unauthorized Log Exfiltration or Silent Regression",
            "--description", "Sensitive build logs leak externally or critical failures misclassified",
            "--bpr", "BPR-1", "--severity", "CRITICAL",
        ], cwd=tmpdir)

        # Stage 2: B5 + B6 Course of Action Formulation
        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "add_coa",
            "--opord", "OPORD-2026-01", "--ma_code", "MA1",
            "--title", "Self-Hosted CI Triage Gateway",
            "--description", "Internal containerized triage engine integrated with native CI",
            "--impact", "High: Cuts triage latency by 35% with full auditability",
            "--cost", "Fits existing K8s cluster; low recurring OPEX",
            "--complexity", "Moderate (SSO + CI webhook integration)",
        ], cwd=tmpdir)

        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "add_coa",
            "--opord", "OPORD-2026-01", "--ma_code", "MA2",
            "--title", "Commercial External SaaS",
            "--description", "Third-party hosted log diagnostic SaaS via egress proxy",
            "--impact", "Medium: Throttled by log redaction and egress policy",
            "--cost", "High recurring OPEX + sanitization pipeline maintenance",
            "--complexity", "Low setup, high governance review overhead",
        ], cwd=tmpdir)

        run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "add_coa",
            "--opord", "OPORD-2026-01", "--ma_code", "MA0",
            "--title", "Status Quo (Manual Triage)",
            "--description", "Keep manual engineer triage of flaky CI builds",
            "--impact", "Null: Ongoing 40% senior engineer bandwidth loss",
            "--cost", "Zero direct spend; high hidden engineering OPEX",
            "--complexity", "None",
        ], cwd=tmpdir)

        # Create Draft OPORD + B6 Posture + Decision Points
        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "create_opord",
            "--opord", "OPORD-2026-01", "--title", "Automated CI Failure Triage",
            "--trigger_type", "EFFET_MAJEUR",
            "--trigger_summary", "Leadership mandate to cut CI release triage latency",
            "--comdiv_role", "VP Platform Engineering",
            "--node_points", "Unified CI/CD Platform Gateway",
            "--baseline", "40% senior engineering capacity spent on manual triage",
            "--cynefin", "Complicated", "--cone_index", "Moderate Variance (Converging)",
            "--mission", "Deploy automated failure triage in primary CI pipeline",
            "--effet_majeur", "Make automated root-cause attribution faster and more trusted than manual triage",
        ], cwd=tmpdir)

        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "update_b6_posture",
            "--opord", "OPORD-2026-01",
            "--b6_posture", "Hardened internal Kubernetes runners; P95 < 2.5s; RBAC on CI logs; zero external egress",
        ], cwd=tmpdir)

        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "attach_dp",
            "--opord", "OPORD-2026-01", "--dp_code", "DP1", "--dp_name", "Go / Pivot",
            "--bpr", "BPR-1", "--metric", "triage_accuracy_pct", "--operator", "<", "--threshold", "75.0",
            "--variante", "Activate Variante A: Switch to human-in-the-loop summaries and re-calibrate",
        ], cwd=tmpdir)

        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "attach_dp",
            "--opord", "OPORD-2026-01", "--dp_code", "DP2", "--dp_name", "Scale-Up",
            "--bpr", "BPR-1", "--metric", "triage_accuracy_pct", "--operator", ">=", "--threshold", "85.0",
            "--variante", "Trigger Scale-Up decision cycle across all engineering units",
        ], cwd=tmpdir)

        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "attach_dp",
            "--opord", "OPORD-2026-01", "--dp_code", "DP3", "--dp_name", "Stop / Kill",
            "--bpr", "BPR-1", "--metric", "triage_accuracy_pct", "--operator", "<", "--threshold", "50.0",
            "--variante", "Immediate freeze and trigger emergency MEDO review",
        ], cwd=tmpdir)

        # Negative Guardrail Test: Approving before B2 vs. B5 Wargaming MUST FAIL
        err = run([
            sys.executable, opord_script, "--db", c2_db, "--action", "set_decision",
            "--opord", "OPORD-2026-01", "--decision", "APPROVED", "--selected_ma", "MA1",
        ], cwd=tmpdir, expect_fail=True)
        assert "no B2 vs. B5 wargaming scores found" in err

        # Stage 3: Confrontation Wargaming (B2 vs. B5)
        wargame_entries = [
            ("MA1", "ME1", "MODERATE", "Initial onboarding friction", "Pair with OL onboarding guide"),
            ("MA1", "ME2", "STRONG", "Misconfigured RBAC on CI logs", "Enforce B6 least-privilege RBAC"),
            ("MA2", "ME1", "MODERATE", "Redaction delays slow feedback", "Tune redaction rules"),
            ("MA2", "ME2", "WEAK", "Third-party egress & TOS risk", "Cannot fully mitigate externally"),
            ("MA0", "ME1", "NONE", "Ongoing manual fatigue", "None"),
            ("MA0", "ME2", "WEAK", "Human triage error under crunch", "None"),
        ]
        for ma, threat, res, fail_mode, mit in wargame_entries:
            run([
                sys.executable, wargame_script, "--db", c2_db, "--action", "score_confrontation",
                "--opord", "OPORD-2026-01", "--ma_code", ma, "--threat_type", threat,
                "--resilience", res, "--failure_modes", fail_mode, "--mitigation", mit,
                "--scored_by", "b2-intelligence",
            ], cwd=tmpdir)

        matrix_out = run([
            sys.executable, wargame_script, "--db", c2_db, "--action", "get_matrix",
            "--opord", "OPORD-2026-01",
        ], cwd=tmpdir)
        assert "MA1" in matrix_out and "STRONG" in matrix_out

        # Stage 4: Decision Report & COMDIV Sign-Off
        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "set_decision",
            "--opord", "OPORD-2026-01", "--decision", "APPROVED", "--selected_ma", "MA1",
            "--directives", "Enforce strict RBAC on CI artifacts before broad rollout.",
        ], cwd=tmpdir)

        run([
            sys.executable, opord_script, "--db", c2_db, "--action", "render_opord",
            "--opord", "OPORD-2026-01", "--output", opord_md,
        ], cwd=tmpdir)

        with open(opord_md, "r", encoding="utf-8") as f:
            report = f.read()
        for expected in [
            "# DECISION REPORT / OPORD-2026-01: Automated CI Failure Triage",
            "Unified CI/CD Platform Gateway",
            "MA1: Self-Hosted CI Triage Gateway",
            "ME2: STRONG",
            "DP1 (Go / Pivot)",
            "COMDIV Verdict:** `APPROVED`",
        ]:
            assert expected in report, f"Missing expected section/text in report: {expected}"

        # Stage 5: Feedback Loop — New telemetry breaches DP1 -> Triggers next decision cycle
        run([
            sys.executable, bpr_script, "--db", c2_db, "--action", "log_signal",
            "--code", "BPR-1", "--value", "68.0", "--unit", "%",
            "--summary", "Live accuracy dropped to 68% on noisy legacy suites",
            "--source", "Live-CI-Telemetry",
        ], cwd=tmpdir)

        eval_out = run([
            sys.executable, dp_script, "--db", c2_db, "--action", "evaluate_all",
        ], cwd=tmpdir)
        assert "[TRIGGERED] OPORD-2026-01 DP1" in eval_out

        trig_out = run([
            sys.executable, dp_script, "--db", c2_db, "--action", "trigger_dp",
            "--opord", "OPORD-2026-01", "--dp_code", "DP1", "--observed", "68.0",
            "--notes", "Accuracy below 75% floor; starting pivot decision cycle",
        ], cwd=tmpdir)
        assert "DP Event #1 logged" in trig_out

        var_out = run([
            sys.executable, dp_script, "--db", c2_db, "--action", "record_variante_action",
            "--event_id", "1",
            "--variante_executed", "Variante A activated; pivot Decision Cycle initiated",
        ], cwd=tmpdir)
        assert "DP Event #1 updated" in var_out

        print("ALL E2E TESTS PASSED: Trigger -> B2 LTV -> B5+B6 -> Wargaming -> COMDIV Gate -> DP Trigger Loop.")


if __name__ == "__main__":
    test_e2e_decision_loop()
