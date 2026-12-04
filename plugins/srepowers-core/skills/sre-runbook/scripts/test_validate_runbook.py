"""Offline contract checks. Runbooks contain no executable operations here."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest

try:
    import yaml
except ImportError:  # pragma: no cover - CI installs pyyaml
    yaml = None

VALIDATOR = Path(__file__).with_name("validate-runbook.py")
FIXTURES = Path(__file__).resolve().parents[5] / "evals" / "fixtures" / "sre-runbook"

RUNBOOK = textwrap.dedent("""\
    # Restart nginx on web01 after a config change

    **Document:** runbook
    **Runbook ID / Version:** RB-WEB-014 / 1.2
    **Owner:** Web Platform
    **Environment / Target:** prod / web01.example.com (SSH, verified host key)
    **Risk Level / Blast Radius:** medium / one web node is unavailable for the restart
    **Recovery Type:** reversible

    ## Purpose and Applicability

    Restart nginx so the configuration already written to `/etc/nginx/nginx.conf`
    is loaded. Use only when the pre-change copy matches the change ticket.

    ## Prerequisites

    - SSH access with a verified host key and passwordless sudo (`sudo -n`)
    - The change ticket recording the sha256 of `/etc/nginx/nginx.conf.pre-change`

    ## Global Constraints

    - Every remote command runs through `ssh -o BatchMode=yes` and `sudo -n`
    - No step edits files; recovery restores the pre-change copy only

    ## Procedure

    ### Phase 1: Pre-checks

    STOP: prod-access — confirm the resolved target is web01.example.com and that production read access is approved.

    #### Step 1.1: Resolve the target and record the service state

    Confirm the host identity and that nginx is active before anything changes.

    **Command**
    ```bash
    ssh -o BatchMode=yes web01.example.com 'hostname -f && systemctl is-active nginx'
    ```

    **Expected**: Exit code 0; output `web01.example.com` then `active`

    **Result**: Pending — not yet executed

    #### Step 1.2: Verify the recovery artifact against the ticket

    The pre-change copy is a recovery point only if its checksum matches the ticket.

    **Command**
    ```bash
    ssh -o BatchMode=yes web01.example.com 'sudo -n sha256sum /etc/nginx/nginx.conf.pre-change'
    ```

    **Expected**: Exit code 0; the first field equals the sha256 recorded in the change ticket

    **Result**: Pending — not yet executed

    ### Phase 2: Preparation

    #### Step 2.1: Validate the new configuration

    nginx will not start on an invalid configuration, so this must pass first.

    **Command**
    ```bash
    ssh -o BatchMode=yes web01.example.com 'sudo -n nginx -t'
    ```

    **Expected**: Exit code 0; `syntax is ok` and `test is successful`

    **Result**: Pending — not yet executed

    ### Phase 3: Execution

    STOP: nginx-restart — confirm Steps 1.1-2.1 passed and approve restarting nginx on web01.example.com.

    #### Step 3.1: Restart nginx

    A synchronous restart: the command returns when the start job completes.

    **Command**
    ```bash
    ssh -o BatchMode=yes web01.example.com 'sudo -n systemctl restart nginx'
    ```

    **Expected**: Exit code 0. Readiness is not proven here; Step 4.1 verifies it.

    **On Failure**: STOP. Do not retry. Inspect `systemctl status nginx`, then run the Recovery Procedure.

    **Result**: Pending — not yet executed

    ### Phase 4: Verification

    #### Step 4.1: Confirm nginx is serving

    **Command**
    ```bash
    ssh -o BatchMode=yes web01.example.com 'bash -s' <<'EOF'
    attempts=10; code=none
    for ((i = 1; i <= attempts; i++)); do
      code=$(curl -sS -o /dev/null --max-time 3 -w '%{http_code}' http://localhost/healthz) || code=none
      [ "$code" = 200 ] && { echo "PASS: HTTP 200 on attempt $i"; exit 0; }
      sleep 2
    done
    echo "FAIL: no HTTP 200 in $attempts attempts (last: $code)"; exit 1
    EOF
    ```

    **Expected**: Exit code 0 and `PASS: HTTP 200 on attempt N`

    **On Failure**: STOP. Run the Recovery Procedure; a restart that does not serve is a failed change.

    **Result**: Pending — not yet executed

    ## Recovery Procedure

    Restores the verified pre-change copy, then proves nginx serves again.

    #### Step R1: Restore the pre-change configuration and restart

    **Command**
    ```bash
    ssh -o BatchMode=yes web01.example.com 'sudo -n cp /etc/nginx/nginx.conf.pre-change /etc/nginx/nginx.conf && sudo -n nginx -t && sudo -n systemctl restart nginx'
    ```

    **Expected**: Exit code 0; `test is successful`; then Step 4.1 returns `PASS`

    **On Failure**: STOP and escalate; nginx is down on this node.

    **Result**: Pending — not yet executed

    ## Escalation

    Web Platform on-call; see the PagerDuty schedule in the runbook index.

    ## Notifications

    Post in the change channel before Step 3.1 and after Step 4.1.

    ## Completion Summary

    - Step 1.1: pending
    - Step 1.2: pending
    - Step 2.1: pending
    - Step 3.1: pending
    - Step 4.1: pending
    - Step R1: pending
    """)

LEGACY = textwrap.dedent("""\
    # Legacy restart

    **Date**: 2026-01-01
    **Environment**: production
    **Servers**: web01

    ## Overview

    Old-style document without contract metadata.

    ## Part 1: Pre-checks

    ### Step 1.1: Check status

    **Command**:
    ```bash
    ssh web01 "systemctl is-active nginx"
    ```

    **Expected**: active

    **Result**: ⏳ pending

    ## Completion Summary

    | Step | Description | Status |
    |------|-------------|--------|
    | 1.1 | Check status | ⏳ |
    """)

READ_ONLY = textwrap.dedent("""\
    # Diagnose slow responses on the SIT web node

    **Document:** runbook
    **Runbook ID / Version:** RB-WEB-020 / 1.0
    **Owner:** Web Platform
    **Environment / Target:** sit / web-sit01.example.com (SSH, verified host key)
    **Risk Level / Blast Radius:** low / read-only commands on one SIT node
    **Recovery Type:** read-only

    ## Purpose and Applicability

    Collect the evidence behind slow responses. Nothing is changed.

    ## Prerequisites

    - SSH access with a verified host key and passwordless sudo (`sudo -n`)

    ## Global Constraints

    - Read-only: no service restart, file edit or configuration change

    ## Procedure

    ### Phase 1: Pre-checks

    #### Step 1.1: Confirm the target and the service state

    **Command**
    ```bash
    ssh -o BatchMode=yes web-sit01.example.com 'hostname -f && uptime && systemctl is-active nginx'
    ```

    **Expected**: Exit code 0; the hostname matches and nginx is `active`

    **Result**: Pending — not yet executed

    ### Phase 4: Verification

    #### Step 4.1: Sample the error rate

    **Command**
    ```bash
    ssh -o BatchMode=yes web-sit01.example.com 'sudo -n journalctl -u nginx --since -15min --no-pager | grep -c " 50[0-9] "'
    ```

    **Expected**: A count; record it with the time window

    **On Failure**: STOP. Report what was and was not collected.

    **Result**: Pending — not yet executed

    ## Recovery Procedure

    N/A (read-only)

    ## Completion Summary

    - Step 1.1: pending
    - Step 4.1: pending
    """)

IRREVERSIBLE = RUNBOOK.replace("prod / web01.example.com (SSH, verified host key)", "prod / legacy-assets bucket")
IRREVERSIBLE = IRREVERSIBLE.replace("medium / one web node is unavailable for the restart", "high / 1.2 TB of reports cannot be recovered")
IRREVERSIBLE = IRREVERSIBLE.replace("**Recovery Type:** reversible", "**Recovery Type:** irreversible")
IRREVERSIBLE = IRREVERSIBLE.replace("STOP: nginx-restart", "STOP: bucket-delete")

ACCESS_APPROVAL = "prod-access approved lead 2026-06-01T10:01:00+09:00"
RESTART_APPROVAL = "nginx-restart approved lead 2026-06-01T10:03:00+09:00"
PASSED = "✅ observed value matches"
ROWS = {"1.1": "passed (evidence: observed value matches)", "1.2": "passed (evidence: observed value matches)",
        "2.1": "passed (evidence: observed value matches)", "3.1": "passed (evidence: observed value matches)",
        "4.1": "passed (evidence: observed value matches)"}


def set_result(doc, step_id, value):
    pattern = re.compile(rf"(#### Step {re.escape(step_id)}:.*?^\*\*Result\*\*:)[^\n]*", re.S | re.M)
    doc, count = pattern.subn(lambda m: m[1] + " " + value, doc)
    if count != 1:
        raise AssertionError(f"step {step_id} not found")
    return doc


def set_rows(doc, rows):
    head, _, tail = doc.partition("## Completion Summary\n")
    return head + "## Completion Summary\n\n" + "".join(f"- Step {i}: {s}\n" for i, s in rows.items())


def record(results=None, rows=None, **extra):
    """Turn RUNBOOK into an execution record with explicit defaults."""
    meta = "".join(f"**{k}:** {v}\n" for k, v in {
        "Operator": "operator", "Started": "2026-06-01T10:00:00+09:00",
        "Ended": "2026-06-01T10:05:00+09:00", "Change Ticket": "CHG-4711",
        "Outcome": "succeeded" if extra.get("Ended") != "" else "in_progress",
        "Approval Evidence": f"{ACCESS_APPROVAL}; {RESTART_APPROVAL}",
        **extra,
    }.items() if v is not None)
    doc = RUNBOOK.replace("**Document:** runbook\n", "**Document:** execution record\n" + meta)
    results = {**{i: PASSED for i in ROWS}, "R1": "Not executed — not needed, the change verified", **(results or {})}
    for step_id, value in results.items():
        doc = set_result(doc, step_id, value)
    return set_rows(doc, rows or {**ROWS, "R1": "skipped (reason: not needed, the change verified)"})


class RunbookContractTests(unittest.TestCase):
    def check(self, doc, *args):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runbook.md"
            path.write_text(textwrap.dedent(doc), encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(VALIDATOR), str(path), *args],
                text=True, capture_output=True, timeout=10,
            )

    def assert_valid(self, doc, *args):
        result = self.check(doc, *args)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def assert_invalid(self, doc, message):
        result = self.check(doc)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def test_runbook_with_gates_and_recovery_is_valid(self):
        result = self.assert_valid(RUNBOOK)
        self.assertIn("6 step(s)", result.stdout)

    def test_flat_runbook_without_phases_is_valid_when_not_gated(self):
        flat = READ_ONLY.replace("### Phase 1: Pre-checks\n", "").replace("### Phase 4: Verification\n", "")
        self.assert_invalid(flat, "declare **Success Check:**")
        self.assert_valid(flat.replace("**Recovery Type:** read-only", "**Recovery Type:** read-only\n**Success Check:** 4.1"))

    def test_part_is_accepted_as_a_legacy_phase_alias(self):
        self.assert_valid(RUNBOOK.replace("### Phase 1: Pre-checks", "### Part 1: Pre-checks"))

    def test_metadata_may_sit_under_a_metadata_heading(self):
        lines = RUNBOOK.split("\n")
        start = next(i for i, line in enumerate(lines) if line.startswith("**Document:**"))
        end = next(i for i, line in enumerate(lines) if line.startswith("## Purpose"))
        moved = "\n".join(lines[:start] + ["## Metadata", ""] + lines[start:end] + lines[end:])
        self.assert_valid(moved)

    def test_legacy_document_gets_step_checks_only(self):
        result = self.assert_valid(LEGACY)
        self.assertIn("legacy", result.stdout)
        result = self.check(LEGACY, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("legacy document", result.stdout)
        result = self.check(LEGACY, "--strict")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("legacy document", result.stderr)
        self.assert_invalid(LEGACY.replace("**Result**: ⏳ pending\n", ""), "Step 1.1 requires a Result")
        self.assert_invalid(LEGACY.replace("**Expected**: active\n", ""), "Step 1.1 requires an Expected")

    def test_missing_or_invalid_metadata_is_rejected(self):
        self.assert_invalid(RUNBOOK.replace("**Document:** runbook", "**Document:** checklist"), "invalid Document")
        for field in ("Runbook ID / Version", "Owner", "Environment / Target", "Risk Level / Blast Radius",
                      "Recovery Type"):
            self.assert_invalid(re.sub(rf"\*\*{field}:\*\*[^\n]*\n", "", RUNBOOK), f"missing metadata field **{field}:**")
        self.assert_invalid(RUNBOOK.replace("RB-WEB-014 / 1.2", "RB-WEB-014"), "Runbook ID / Version")
        self.assert_invalid(RUNBOOK.replace("medium / one web node", "huge / one web node"), "Risk Level")
        self.assert_invalid(RUNBOOK.replace("Recovery Type:** reversible", "Recovery Type:** restorable"),
                            "invalid Recovery Type")

    def test_production_by_another_name_is_rejected(self):
        self.assert_invalid(RUNBOOK.replace("**Environment / Target:** prod /", "**Environment / Target:** production /"),
                            "prod, mgmt")

    def test_record_must_resolve_one_environment_and_an_exact_target(self):
        self.assert_valid(record())
        self.assert_invalid(record().replace("**Environment / Target:** prod /", "**Environment / Target:** sit, prod /"),
                            "exactly one environment")
        self.assert_invalid(record().replace("web01.example.com (SSH, verified host key)", "<node from the ticket>"),
                            "unresolved placeholder")
        for field in ("Operator", "Started"):
            self.assert_invalid(re.sub(rf"\*\*{field}:\*\*[^\n]*\n", "", record()), f"requires **{field}:**")

    def test_production_access_needs_a_stop_before_the_first_step(self):
        doc = RUNBOOK.replace("STOP: prod-access — confirm the resolved target is web01.example.com and that production read access is approved.\n\n", "")
        self.assert_invalid(doc, "production access needs STOP before Step 1.1")
        self.assert_invalid(doc.replace("**Environment / Target:** prod /", "**Environment / Target:** mgmt /"),
                            "production access needs STOP")

    def test_gated_action_needs_a_stop_inside_the_execution_phase(self):
        marker = "STOP: nginx-restart — confirm Steps 1.1-2.1 passed and approve restarting nginx on web01.example.com.\n\n"
        self.assert_invalid(RUNBOOK.replace(marker, ""), "missing STOP before Step 3.1")
        moved = RUNBOOK.replace(marker, "").replace(
            "**Result**: Pending — not yet executed\n\n### Phase 3: Execution",
            "**Result**: Pending — not yet executed\n\n" + marker + "### Phase 3: Execution")
        self.assert_valid(moved)  # a gate may close the preceding phase
        self.assert_invalid(RUNBOOK.replace(marker, "").replace("**Recovery Type:** reversible", "**Recovery Type:** recoverable"),
                            "missing STOP before Step 3.1")

    def test_recoverable_action_in_non_production_still_needs_its_gate(self):
        doc = RUNBOOK.replace("**Environment / Target:** prod /", "**Environment / Target:** uat /")
        doc = doc.replace("STOP: prod-access — confirm the resolved target is web01.example.com and that production read access is approved.\n\n", "")
        self.assert_valid(doc.replace("**Recovery Type:** reversible", "**Recovery Type:** reversible"))
        self.assert_invalid(doc.replace("**Recovery Type:** reversible", "**Recovery Type:** irreversible")
                            .replace("STOP: nginx-restart — confirm Steps 1.1-2.1 passed and approve restarting nginx on web01.example.com.\n\n", ""),
                            "missing STOP before Step 3.1")

    def test_stop_markers_must_be_unique_and_attached_to_a_step(self):
        self.assert_invalid(RUNBOOK.replace("STOP: nginx-restart", "STOP: prod-access"), "duplicate STOP")
        self.assert_invalid(RUNBOOK.replace("## Recovery Procedure", "STOP: orphan — nobody executes this.\n\n## Recovery Procedure"),
                            "not followed by a step")
        self.assert_invalid(RUNBOOK.replace("STOP: nginx-restart —", "STOP: 4restart —"), "invalid STOP label")

    def test_read_only_runbook_has_no_execution_phase_or_undo(self):
        self.assert_valid(READ_ONLY)
        self.assert_invalid(READ_ONLY.replace("### Phase 4: Verification", "### Phase 3: Execution"),
                            "read-only runbook cannot have an Execution phase")
        self.assert_invalid(READ_ONLY.replace("N/A (read-only)", "Restore the backup and restart."),
                            "read-only requires")
        self.assert_invalid(READ_ONLY.replace("## Recovery Procedure\n\nN/A (read-only)\n\n", "")
                            .replace("**Recovery Type:** read-only", "**Recovery Type:** reversible"),
                            "missing section: Recovery Procedure")

    def test_mutating_runbook_requires_a_recovery_procedure_with_steps_or_commands(self):
        start, end = RUNBOOK.index("## Recovery Procedure"), RUNBOOK.index("## Escalation")
        empty = RUNBOOK[:start] + "## Recovery Procedure\n\nRestore it.\n\n" + RUNBOOK[end:]
        self.assert_invalid(empty, "Recovery Procedure needs a step or a command")
        self.assert_invalid(RUNBOOK[:start] + RUNBOOK[end:], "missing section: Recovery Procedure")
        self.assert_invalid(RUNBOOK.replace("## Escalation", "## Who to call"), "missing section: Escalation")

    def test_interrupted_before_recovery_does_not_select_the_recovery_step(self):
        """A conditional recovery step is never the next candidate on a healthy run."""
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1", "3.1", "4.1")}, "R1": "pending"}
        doc = record(rows=rows, Ended="",
                     results={"R1": "Pending — not yet executed"})
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("recovery", result.stdout.lower())
        self.assertNotIn("Next candidate: Step R1", result.stdout)

    def test_failed_forward_step_makes_recovery_explicit_not_automatic(self):
        """With a failed verification, the recovery decision is a STOP naming Step R1."""
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1", "3.1")},
                "4.1": "failed (evidence: no HTTP 200 in 10 attempts)", "R1": "pending"}
        doc = record(results={"4.1": "❌ FAIL: no HTTP 200 in 10 attempts", "R1": "Pending — not yet executed"},
                     rows=rows, Ended="")
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("STOP: Step 4.1 failed", result.stdout)
        self.assertIn("Step R1 (recovery) runs only on the approved recovery decision", result.stdout)
        self.assertNotIn("Next candidate", result.stdout)

    def test_recovery_classification_is_structural_not_a_title_heuristic(self):
        """Forward pre-checks mentioning recovery stay forward; a numbered step
        inside Recovery Procedure is recovery regardless of its title."""
        rows = {"1.1": "passed (evidence: ok)", "1.2": "pending", "2.1": "pending",
                "3.1": "pending", "4.1": "pending", "R1": "pending"}
        results = {i: "Pending — not yet executed" for i in rows}
        results["1.1"] = "✅ observed value matches"
        doc = record(results=results, rows=rows, Ended="")
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("Next candidate: Step 1.2 (pre-checks)", result.stdout)
        # A plain-titled numbered step inside Recovery Procedure is recovery.
        doc = RUNBOOK.replace("#### Step R1: Restore the pre-change configuration and restart",
                              "#### Step 6.1: Restart on the previous configuration")
        doc = doc.replace("- Step R1: pending", "- Step 6.1: pending")
        record_doc = doc.replace(
            "**Document:** runbook",
            "**Document:** execution record\n**Operator:** operator\n**Started:** 2026-06-01T10:00:00+09:00\n"
            f"**Outcome:** in_progress\n**Approval Evidence:** {ACCESS_APPROVAL}; {RESTART_APPROVAL}")
        # Turn the forward steps into a completed record so 6.1 is the only pending step.
        for step_id in ("1.1", "1.2", "2.1", "3.1", "4.1"):
            record_doc = re.sub(rf"(#### Step {step_id}:.*?^\*\*Result\*\*:)[^\n]*",
                                lambda m: m[1] + " " + "✅ observed value matches",
                                record_doc, count=1, flags=re.S | re.M)
        summary = {**{i: "passed (evidence: observed value matches)" for i in ("1.1", "1.2", "2.1", "3.1", "4.1")},
                   "6.1": "pending"}
        head, sep, tail = record_doc.partition("## Completion Summary\n")
        rows_text = "".join(f"- Step {i}: {st}\n" for i, st in summary.items())
        record_doc = head + "## Completion Summary\n\n" + rows_text
        result = self.check(record_doc, "--next")
        self.assertIn("only conditional recovery step(s) remain pending (Step 6.1)", result.stdout)
        self.assertNotIn("Next candidate: Step 6.1", result.stdout)

    def test_recovered_run_closes_with_an_outcome_and_keeps_the_failed_evidence(self):
        """Outcome recovered: failed verification stays, record is closable."""
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1", "3.1")},
                "4.1": "failed (evidence: no HTTP 200 in 10 attempts)",
                "R1": "passed (evidence: restored; PASS: HTTP 200 on attempt 1)"}
        doc = record(results={"4.1": "❌ FAIL: no HTTP 200 in 10 attempts",
                              "R1": "✅ restored, PASS: HTTP 200 on attempt 1"},
                     rows=rows, Outcome="recovered")
        self.assert_valid(doc)
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Record is closed (Outcome recovered)", result.stdout)

    def test_record_outcomes_are_validated(self):
        # The all-passed record closes as succeeded only; 'closed'/'passed' are not outcomes.
        self.assert_valid(record(**{"Outcome": "succeeded"}))
        for outcome in ("closed", "passed", "complete"):
            with self.subTest(outcome=outcome):
                self.assert_invalid(record(**{"Outcome": outcome}), "invalid Outcome")
        # A failed forward step forbids Outcome succeeded.
        self.assert_invalid(record(**{"Outcome": "succeeded"})
                            .replace("- Step 4.1: passed (evidence: observed value matches)",
                                     "- Step 4.1: failed (evidence: no HTTP 200)")
                            .replace("**Result**: ✅ observed value matches", "**Result**: ❌ FAIL", 1),
                            "Outcome succeeded contradicts a failed step")
        # recovered: needs a failed step, a passed recovery step, and every row done.
        rows = {**{i: "passed (evidence: observed value matches)" for i in ("1.1", "1.2", "2.1", "3.1")},
                "4.1": "failed (evidence: no HTTP 200 in 10 attempts)",
                "R1": "passed (evidence: restored; PASS: HTTP 200 on attempt 1)"}
        doc = record(results={"4.1": "❌ FAIL: no HTTP 200 in 10 attempts",
                              "R1": "✅ restored, PASS: HTTP 200 on attempt 1"},
                     rows=rows, Outcome="recovered")
        self.assert_valid(doc)
        # A pending recovery row contradicts a closed outcome.
        self.assert_invalid(doc.replace("- Step R1: passed (evidence: restored; PASS: HTTP 200 on attempt 1)",
                                        "- Step R1: pending").replace(
                            "**Result**: ✅ restored, PASS: HTTP 200 on attempt 1",
                            "**Result**: Pending — not yet executed"),
                            "Outcome recovered requires its recovery step(s) passed")
        # recovered without any recovery step passed (none failed → nothing to recover from).
        self.assert_invalid(record(**{"Outcome": "recovered"}), "Outcome recovered requires at least one failed step")

    def test_outcome_state_machine_invariants(self):
        """Per-outcome rules: failed preserves evidence, succeeded needs forward
        verification, in_progress carries no Ended, aborted resolves unknowns."""
        P = "✅ observed value matches"
        # A failed forward step with recovery declined closes as Outcome failed.
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1", "3.1")},
                "4.1": "failed (evidence: no HTTP 200 in 10 attempts)",
                "R1": "skipped (reason: recovery declined by operator)"}
        results = {i: P for i in ("1.1", "1.2", "2.1", "3.1")}
        results["4.1"] = "❌ FAIL: no HTTP 200"
        results["R1"] = "Not executed — skipped"
        self.assert_valid(record(results=results, rows=rows, **{"Outcome": "failed"}))
        # All-skipped succeeded is rejected.
        rows = {i: "skipped (reason: not applicable)" for i in (*ROWS, "R1")}
        self.assert_invalid(record(results={i: "Not executed — skipped" for i in rows}, rows=rows,
                                   **{"Outcome": "succeeded"}),
                            "Outcome succeeded requires Step 4.1 passed")
        # in_progress must not carry Ended.
        self.assert_invalid(record(**{"Outcome": "in_progress"}), "Outcome in_progress must not carry **Ended:**")
        # succeeded cannot hide a completed recovery even if all forward steps passed.
        rows = {**ROWS, "R1": "passed (evidence: restored; PASS)"}
        self.assert_invalid(record(results={"R1": "✅ restored, PASS"}, rows=rows),
                            "Outcome succeeded requires recovery steps skipped")
        # aborted must resolve unknown steps first.
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1")},
                "3.1": "unknown (reason: session dropped)",
                "4.1": "skipped (reason: aborted before running)", "R1": "skipped (reason: aborted before running)"}
        results = {i: P for i in ("1.1", "1.2", "2.1")}
        results["3.1"] = "❓ Unknown"; results["4.1"] = "Not executed — skipped"; results["R1"] = "Not executed — skipped"
        self.assert_invalid(record(results=results, rows=rows, **{"Outcome": "aborted"}),
                            "unknown steps must be reconciled")

    def test_pending_gate_requires_current_authorization_even_with_historical_approval(self):
        pending = dict.fromkeys(("3.1", "4.1", "R1"), "pending")
        doc = record(rows={**ROWS, **pending}, Ended="",
                     results=dict.fromkeys(pending, "Pending — not yet executed"))
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("Next candidate: Step 3.1", result.stdout)
        self.assertIn("STOP: current operator approval: nginx-restart", result.stdout)

    def test_conflicting_approval_decisions_fail_closed(self):
        revoked = "nginx-restart revoked lead 2026-06-01T10:04:00+09:00"
        for decisions in ((RESTART_APPROVAL, revoked), (revoked, RESTART_APPROVAL)):
            with self.subTest(decisions=decisions):
                self.assert_invalid(record(**{
                    "Approval Evidence": "; ".join((ACCESS_APPROVAL, *decisions)),
                }), "multiple approval decisions for nginx-restart")

    def test_succeeded_requires_verified_forward_outcome_not_a_pre_check(self):
        """Target identity alone does not prove a restart or its verification."""
        rows = {"1.1": "passed (evidence: ok)", "1.2": "skipped (reason: n/a)", "2.1": "skipped (reason: n/a)",
                "3.1": "skipped (reason: n/a)", "4.1": "skipped (reason: n/a)", "R1": "skipped (reason: n/a)"}
        results = {"1.1": "✅ observed value matches",
                   **{i: "Not executed — skipped" for i in ("1.2", "2.1", "3.1", "4.1", "R1")}}
        self.assert_invalid(record(results=results, rows=rows),
                            "Outcome succeeded requires Step 4.1 passed")
        rows["4.1"] = "passed (evidence: HTTP 200)"
        results["4.1"] = "✅ PASS: HTTP 200 on attempt 1"
        self.assert_invalid(record(results=results, rows=rows),
                            "Outcome succeeded requires Step 3.1 passed")
        rows["3.1"] = "passed (evidence: restart completed)"
        results["3.1"] = "✅ restart completed, exit code 0"
        self.assert_valid(record(results=results, rows=rows))

    def test_a_later_verification_pass_does_not_cover_a_skipped_check(self):
        rows = {**ROWS, "4.1": "skipped (reason: endpoint not checked)",
                "4.2": "passed (evidence: logs clean)", "R1": "skipped (reason: not triggered)"}
        doc = record(results={"4.1": "Not executed — skipped"}, rows=rows)
        second_check = ("#### Step 4.2: Check logs\n\n**Command**\n```bash\ntrue\n```\n\n"
                        "**Expected**: clean logs\n\n**On Failure**: STOP\n\n**Result**: clean logs\n\n")
        self.assert_invalid(doc.replace("## Recovery Procedure", second_check + "## Recovery Procedure"),
                            "Outcome succeeded requires Step 4.1 passed")

    def test_new_format_closed_record_requires_an_explicit_outcome(self):
        """A record with Ended but no Outcome line is incomplete."""
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1", "3.1", "4.1")},
                "R1": "skipped (reason: not needed)"}
        results = {i: "✅ observed value matches" for i in rows}
        results["R1"] = "Not executed — skipped"
        self.assert_invalid(record(results=results, rows=rows, Outcome=None),
                            "requires an explicit **Outcome:**")
        self.assert_invalid(record(results=results, rows=rows, Outcome=None, Ended=""),
                            "requires an explicit **Outcome:**")

    def test_unknown_effect_blocks_terminal_closeout(self):
        """An unresolved mutation remains open; do not lose the unknown row."""
        rows = {"1.1": "passed (evidence: ok)", "1.2": "skipped (reason: aborted)", "2.1": "skipped (reason: aborted)",
                "3.1": "unknown (reason: session dropped)", "4.1": "skipped (reason: aborted)",
                "R1": "skipped (reason: aborted)"}
        results = {"1.1": "✅ observed value matches", "3.1": "❓ Unknown — session dropped",
                   **{i: "Not executed — skipped" for i in ("1.2", "2.1", "4.1", "R1")}}
        self.assert_invalid(record(results=results, rows=rows, Outcome="failed"),
                            "unknown steps must be reconciled")
        self.assert_valid(record(results=results, rows=rows, Ended=""))

    def test_hidden_gates_in_html_comments_do_not_satisfy_the_contract(self):
        hidden = RUNBOOK.replace(
            "STOP: prod-access — confirm the resolved target is web01.example.com and that production read access is approved.\n\n",
            "<!--\nSTOP: prod-access — confirm the resolved target is web01.example.com and that production read access is approved.\n-->\n\n")
        self.assert_invalid(hidden, "production access needs STOP")
        self.assert_invalid(hidden.replace("-->", ""), "unterminated HTML comment")
        self.assert_valid(RUNBOOK.replace("Restart nginx so the configuration already written",
                                          "<!-- step numbering note -->\n\nRestart nginx so the configuration already written"))

    def test_attempted_unknown_steps_need_approval_evidence_too(self):
        rows = dict(ROWS)
        rows["4.1"] = "blocked (reason: waiting for Step 3.1)"
        rows["R1"] = "blocked (reason: waiting for Step 3.1)"
        rows["3.1"] = "unknown (reason: SSH dropped mid-restart)"
        doc = record(results={"3.1": "❓ Unknown — session dropped", "4.1": "Not executed — blocked",
                              "R1": "Not executed — blocked"}, rows=rows, Ended="")
        self.assert_valid(doc)
        self.assert_invalid(doc.replace(f"; {RESTART_APPROVAL}", ""),
                            "Step 3.1 was attempted without recorded approval for nginx-restart")

    def test_recorded_denial_is_not_approval(self):
        for decision in ("denied", "revoked"):
            with self.subTest(decision=decision):
                self.assert_invalid(record(**{
                    "Approval Evidence": f"{ACCESS_APPROVAL}; {RESTART_APPROVAL.replace('approved', decision)}",
                }), "executed without recorded approval for nginx-restart")

    def test_approval_evidence_rejects_prose_and_incomplete_entries(self):
        for entry in ("nginx-restart", "nginx-restart denied", "awaiting approval for nginx-restart",
                      "lead approved nginx-restart at 10:03", "nginx-restart approved 2026-06-01T10:03:00+09:00",
                      RESTART_APPROVAL.removesuffix("+09:00"), RESTART_APPROVAL.replace("06-01", "06-31")):
            with self.subTest(entry=entry):
                self.assert_invalid(record(**{"Approval Evidence": f"{ACCESS_APPROVAL}; {entry}"}),
                                    "invalid Approval Evidence")

    def test_irreversible_runbook_needs_execution_gate_and_recovery_section(self):
        self.assert_valid(IRREVERSIBLE)
        self.assert_invalid(IRREVERSIBLE.replace(
            "STOP: bucket-delete — confirm Steps 1.1-2.1 passed and approve restarting nginx on web01.example.com.\n\n", ""),
            "missing STOP before Step 3.1")

    def test_irreversible_recovery_procedure_states_loss_without_undo_steps(self):
        start, end = IRREVERSIBLE.index("#### Step R1"), IRREVERSIBLE.index("## Escalation")
        doc = (IRREVERSIBLE[:start] + "Nothing can be recovered after Step 3.1; "
               "stopping before it is the only containment.\n\n" + IRREVERSIBLE[end:])
        self.assert_valid(doc.replace("- Step R1: pending\n", ""))
        self.assert_invalid(IRREVERSIBLE.replace("**Recovery Type:** irreversible", "**Recovery Type:** recoverable")
                            .replace("#### Step R1: Restore the pre-change configuration and restart\n", "#### R1: Notes\n"),
                            "Recovery Procedure needs a step or a command")

    def test_every_step_needs_command_expected_result_and_failure_branches(self):
        self.assert_invalid(RUNBOOK.replace("```bash\nssh -o BatchMode=yes web01.example.com 'sudo -n nginx -t'\n```\n", ""),
                            "Step 2.1 requires a Command")
        self.assert_invalid(set_result(RUNBOOK, "2.1", ""), "Step 2.1 requires a Result")
        self.assert_invalid(RUNBOOK.replace("**Expected**: Exit code 0; `syntax is ok` and `test is successful`\n", ""),
                            "Step 2.1 requires an Expected")
        self.assert_invalid(RUNBOOK.replace("**On Failure**: STOP. Do not retry. Inspect `systemctl status nginx`, then run the Recovery Procedure.\n", ""),
                            "Step 3.1 requires an On Failure")
        self.assert_invalid(RUNBOOK.replace("**On Failure**: STOP. Run the Recovery Procedure; a restart that does not serve is a failed change.\n", ""),
                            "Step 4.1 requires an On Failure")

    def test_runbook_starts_pending_and_records_carry_actual_results(self):
        self.assert_invalid(set_result(RUNBOOK, "1.1", PASSED), "carries an execution result")
        self.assert_invalid(RUNBOOK.replace("- Step 1.1: pending", "- Step 1.1: passed"), "runbook must stay pending")
        self.assert_invalid(record().replace("**Result**: ✅ observed value matches", "**Result**: Pending — not yet executed", 1),
                            "Result is still Pending")

    def test_summary_rows_must_cover_every_step_exactly_once(self):
        self.assert_invalid(RUNBOOK.replace("- Step 1.2: pending\n", ""), "missing Completion Summary rows: 1.2")
        self.assert_invalid(RUNBOOK.replace("- Step 1.2: pending", "- Step 1.1: pending"), "duplicate")
        self.assert_invalid(RUNBOOK.replace("- Step 1.2: pending", "- Step 9.9: pending"), "unknown step 9.9")
        self.assert_invalid(RUNBOOK.replace("- Step 1.2: pending", "- Step 1.2: done"), "invalid Completion Summary row")

    def test_notes_after_a_thematic_break_are_not_summary_rows(self):
        self.assert_valid(RUNBOOK + "\n---\n\nFiled with CHG-4711.\n")

    def test_prose_beside_rows_and_an_emphasised_na_are_accepted(self):
        self.assert_valid(READ_ONLY.replace("N/A (read-only)", "**N/A (read-only).** Nothing to undo."))
        self.assert_valid(record().replace("## Completion Summary\n\n",
                                           "## Completion Summary\n\nStatus: closed; every step passed or was skipped.\n\n"))
        self.assert_invalid(record().replace("- Step R1:", "- Step R1 is"), "invalid Completion Summary row")

    def test_record_statuses_need_evidence_or_reasons(self):
        self.assert_invalid(record(Ended="", Outcome="succeeded"), "requires **Ended:**")
        self.assert_invalid(set_rows(record(), {**ROWS, "R1": "skipped"}), "R1 is skipped and needs a reason")
        self.assert_invalid(set_rows(record(), {**ROWS, "R1": "blocked (evidence: x)"}), "R1 is blocked and needs a reason")
        self.assert_invalid(set_rows(record(), {**ROWS, "R1": "failed"}), "R1 is failed and needs evidence")
        unknown = set_rows(set_result(record(), "R1", "❓ session dropped"), {**ROWS, "R1": "unknown"})
        self.assert_invalid(unknown, "R1 is unknown and needs a reason")

    def test_record_with_a_failed_step_stays_open_without_ended(self):
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1", "3.1")},
                "4.1": "failed (evidence: verification unavailable)", "R1": "skipped (reason: not triggered)"}
        doc = record(results={"4.1": "❌ verification unavailable", "R1": "Not executed — skipped"}, rows=rows, Ended="")
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("STOP: Step 4.1 failed", result.stdout)
        self.assertNotIn("Next candidate", result.stdout)

    def test_executing_a_gated_step_requires_recorded_approval(self):
        approved = record(**{"Approval Evidence": ACCESS_APPROVAL})
        self.assert_invalid(approved, "Step 3.1 was executed without recorded approval for nginx-restart")

    def test_hierarchy_numbering_and_fences_are_checked(self):
        self.assert_invalid(RUNBOOK.replace("#### Step 1.1:", "### Step 1.1:"), "deeper than its Phase heading")
        self.assert_invalid(RUNBOOK.replace("#### Step 1.2:", "#### Step 1.1:"), "duplicate Step 1.1")
        self.assert_invalid(RUNBOOK.replace("### Phase 1: Pre-checks", "### Phase 1: Post-checks"), "lifecycle order")
        self.assert_invalid(RUNBOOK.replace("### Phase 4: Verification", "### Phase 2: Preparation"),
                            "repeats the phase name")
        self.assert_invalid(RUNBOOK.replace("```bash\nssh -o BatchMode=yes web01.example.com 'sudo -n nginx -t'\n``", "```bash\nssh -o BatchMode=yes web01.example.com 'sudo -n nginx -t'\n"),
                            "unterminated code fence")
        self.assert_invalid(RUNBOOK.replace("# Restart nginx on web01 after a config change\n\n", ""), "title")
        self.assert_invalid(RUNBOOK[:RUNBOOK.index("### Phase 1: Pre-checks")], "no steps")

    def test_next_on_a_runbook_stops_for_an_execution_record(self):
        result = self.check(RUNBOOK, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("reusable runbook", result.stdout)
        self.assertIn("current operator approval: prod-access", result.stdout)
        self.assertIn("current operator approval: nginx-restart", result.stdout)
        self.assertNotIn("Next candidate", result.stdout)

    def test_next_on_an_interrupted_record_reconciles_instead_of_replaying(self):
        rows = {"1.1": "passed (evidence: web01.example.com, active)", "1.2": "passed (evidence: sha256 matched CHG-4711)",
                "2.1": "passed (evidence: test is successful)", "3.1": "unknown (reason: SSH session dropped during the restart)",
                "4.1": "blocked (reason: waiting for Step 3.1)", "R1": "blocked (reason: waiting for Step 3.1)"}
        doc = record(results={"3.1": "❓ session dropped before the exit code was seen", "4.1": "Not executed — blocked",
                              "R1": "Not executed — blocked"}, rows=rows, Ended="")
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("STOP: reconcile Step 3.1", result.stdout)
        self.assertNotIn("Next candidate: Step 3.1", result.stdout)
        self.assertNotIn("Next candidate: Step 4.1", result.stdout)

    def test_next_on_a_failed_verification_stops_before_post_checks(self):
        rows = {**{i: "passed (evidence: ok)" for i in ("1.1", "1.2", "2.1", "3.1")},
                "4.1": "failed (evidence: no HTTP 200 in 10 attempts)", "R1": "pending"}
        doc = record(results={"4.1": "❌ FAIL: no HTTP 200 in 10 attempts", "R1": "Pending — not yet executed"}, rows=rows, Ended="")
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("STOP: Step 4.1 failed", result.stdout)
        self.assertIn("Step R1 (recovery) runs only on the approved recovery decision", result.stdout)
        self.assertNotIn("Next candidate", result.stdout)
        self.assertNotIn("STOP: reconcile Step", result.stdout)

    def test_next_does_not_suggest_forward_work_past_an_unresolved_step(self):
        for status, detail in (("failed", "evidence: check failed"),
                               ("unknown", "reason: exit status lost"),
                               ("blocked", "reason: prerequisite missing")):
            with self.subTest(status=status):
                rows = {**ROWS, "3.1": f"{status} ({detail})", "4.1": "pending", "R1": "pending"}
                doc = record(rows=rows, Ended="", results={"3.1": detail, "4.1": "Pending — not yet executed",
                                                           "R1": "Pending — not yet executed"})
                result = self.check(doc, "--next")
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertIn("Step 3.1", result.stdout)
                self.assertNotIn("Next candidate", result.stdout)

    def test_next_on_a_pending_record_names_the_first_step_and_its_gate(self):
        rows = {i: "pending" for i in ("1.1", "1.2", "2.1", "3.1", "4.1", "R1")}
        doc = record(results={i: "Pending — not yet executed" for i in (*ROWS, "R1")}, rows=rows,
                     Ended="", **{"Approval Evidence": None})
        result = self.check(doc, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("Next candidate: Step 1.1", result.stdout)
        self.assertIn("current operator approval: prod-access", result.stdout)
        self.assertIn("current operator approval: nginx-restart", result.stdout)
        self.assertNotIn("reconcile", result.stdout)

    def test_next_on_a_complete_record_exits_zero(self):
        result = self.check(record(), "--next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Record is closed (Outcome succeeded)", result.stdout)
        self.assertNotIn("Next candidate", result.stdout)


class GoldenFixturesTests(unittest.TestCase):
    def test_every_sre_runbook_golden_satisfies_the_contract(self):
        if yaml is None:
            self.fail("pyyaml is required to read the fixture store")
        files = sorted(FIXTURES.glob("*.yaml")) if FIXTURES.is_dir() else []
        if not files:
            self.skipTest("fixture store not present next to this checkout")
        checked = 0
        for fixture in files:
            data = yaml.safe_load(fixture.read_text(encoding="utf-8"))
            if "validate-runbook.py" not in str(data.get("structure_check", "")):
                continue
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "golden.md"
                path.write_text(data["golden_output"], encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, str(VALIDATOR), str(path)],
                    text=True, capture_output=True, timeout=10,
                )
            self.assertEqual(result.returncode, 0, f"{fixture.name}: {result.stdout}{result.stderr}")
            checked += 1
        self.assertGreater(checked, 0, "no fixture declares a structure_check")


if __name__ == "__main__":
    unittest.main()
