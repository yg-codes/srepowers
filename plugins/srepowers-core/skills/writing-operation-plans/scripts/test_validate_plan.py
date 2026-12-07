"""Offline contract checks. Plans contain no executable operations."""

from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest


VALIDATOR = Path(__file__).with_name("validate-plan.py")
LEGACY = textwrap.dedent("""\
    ---
    environment: "sit"
    risk_level: low
    tasks_count: 2
    status: pending
    ---
    ## Tasks
    ### Task 1: Capture state
    **Goal:** Capture the baseline
    ### Task 2: Confirm state
    **Goal:** Confirm the baseline
    ## Execution Status
    - Task 1: [ ] pending
    - Task 2: [ ] pending
    """)
STAGED = textwrap.dedent("""\
    ---
    schema_version: 2
    environments: [uat, prod]
    risk_level: high
    tasks_count: 2
    status: in_progress
    ---
    ## Tasks
    ### Task A1: Verify UAT
    **Environment:** uat
    **Target:** UAT cluster / sample namespace
    **Phase:** Validate
    **Recovery Type:** read-only
    **Rollback:** N/A (read-only)

    ### Task B2.1: Retire old production resource
    **Environment:** prod
    **Target:** Production cluster / sample resource
    **Depends On:** A1
    **Approval Gate:** prod-retirement
    **Recovery Type:** irreversible
    **Rollback:** No full recovery; isolate and escalate

    STOP: prod-retirement — fresh UAT evidence and explicit approval required.

    ## Final Verification
    Confirm the intended state.
    ## Execution Status
    - Task A1: [x] completed (evidence: uat-check)
    - Task B2.1: [ ] pending
    """)


class PlanContractTests(unittest.TestCase):
    def check(self, plan, *args):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "plan.md"
            path.write_text(plan, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(VALIDATOR), str(path), *args],
                text=True, capture_output=True, timeout=10,
            )

    def assert_invalid(self, plan, message):
        result = self.check(plan)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def test_legacy_scalar_plan_still_has_a_next_candidate(self):
        result = self.check(LEGACY, "--next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Next candidate: Task 1 (sit)", result.stdout)

    def test_legacy_resume_without_a_completed_prefix(self):
        plan = LEGACY.replace("status: pending", "status: in_progress").replace(
            "- Task 2: [ ] pending", "- Task 2: [x] completed (commit abc1234)"
        )
        result = self.check(plan, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("Next candidate: Task 1 (sit)", result.stdout)
        self.assertIn("reconcile interrupted state", result.stdout)

    def test_resume_needs_fresh_prerequisite_and_prod_approval(self):
        result = self.check(STAGED)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.check(STAGED, "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("Next candidate: Task B2.1 (prod)", result.stdout)
        self.assertIn("reverify Task A1", result.stdout)
        self.assertIn("current operator approval: prod-retirement", result.stdout)

    def test_production_gate_cannot_be_omitted_from_extended_plan(self):
        self.assert_invalid(STAGED.replace("**Approval Gate:** prod-retirement\n", ""),
                            "Task B2.1 requires an Approval Gate")

    def test_gate_marker_must_be_outside_examples_and_before_other_sections(self):
        marker = 'STOP: prod-retirement — fresh UAT evidence and explicit approval required.'
        self.assert_invalid(STAGED.replace(marker, f'```text\n{marker}\n```'),
                            'Task B2.1 is missing STOP: prod-retirement')
        self.assert_invalid(STAGED.replace(marker, '').replace('Confirm the intended state.', marker),
                            'Task B2.1 is missing STOP: prod-retirement')

    def test_legacy_production_still_stops_for_approval(self):
        result = self.check(LEGACY.replace('"sit"', '"prod"'), "--next")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("current operator approval", result.stdout)

    def test_existing_stop_labels_are_flagged_even_without_gate_field(self):
        plan = LEGACY.replace('**Goal:** Capture the baseline',
                              '**Goal:** Capture the baseline\n\nSTOP: ask-operator')
        result = self.check(plan, '--next')
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn('current operator approval: ask-operator', result.stdout)

    def test_rejects_targets_outside_scope_and_missing_target(self):
        self.assert_invalid(STAGED.replace("**Environment:** prod", "**Environment:** mgmt"),
                            "Task B2.1 environment is outside declared scope")
        self.assert_invalid(STAGED.replace("**Target:** Production cluster / sample resource\n", ""),
                            "Task B2.1 requires a Target")

    def test_recovery_types_do_not_make_up_undo(self):
        recovery = STAGED.replace('environments: [uat, prod]', 'environment: uat').replace(
            '**Environment:** prod', '**Environment:** uat').replace(
            'irreversible', 'recoverable').replace('**Approval Gate:** prod-retirement\n', '')
        self.assert_invalid(recovery, 'Task B2.1 requires an Approval Gate')
        self.assert_invalid(STAGED.replace('No full recovery; isolate and escalate', 'N/A (read-only)'),
                            'Task B2.1 cannot declare read-only rollback')
        self.assert_invalid(STAGED.replace('**Rollback:** N/A (read-only)', '**Rollback:** restart'),
                            'Task A1: read-only requires Rollback: N/A (read-only)')

    def test_runbook_reference_is_pinned_and_complete(self):
        reference = ('**Target:** UAT cluster / sample namespace\n'
                     '**Runbook:** runbooks/pve-node-upgrade.md\n'
                     '**Runbook Revision:** 3f2c9e1\n'
                     '**Runbook Scope:** Phases 1-4\n')
        plan = STAGED.replace('**Target:** UAT cluster / sample namespace\n', reference)
        result = self.check(plan)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_invalid(plan.replace('**Runbook Revision:** 3f2c9e1\n', ''),
                            'Task A1 runbook reference needs Runbook Revision')
        self.assert_invalid(plan.replace('3f2c9e1', 'latest'), 'Task A1 Runbook Revision must be a commit SHA')

    def test_conflicting_scope_is_invalid(self):
        self.assert_invalid(STAGED.replace("environments: [uat, prod]", "environment: uat\nenvironments: [uat, prod]"),
                            "declare exactly one of environment or environments")
        self.assert_invalid(LEGACY.replace('environment: "sit"', 'environment: "sit"\nenvironment: "prod"'),
                            "duplicate frontmatter key: environment")

    def test_rejects_unknown_dependencies_and_cycles(self):
        self.assert_invalid(STAGED.replace("**Depends On:** A1", "**Depends On:** Z9"),
                            "Task B2.1 references unknown Task Z9")
        self.assert_invalid(STAGED.replace("**Recovery Type:** read-only", "**Depends On:** B2.1\n**Recovery Type:** read-only"),
                            "Task A1 depends on a task that does not precede it: B2.1")
        bad = STAGED.replace('**Depends On:** A1\n', '').replace(
            'STOP: prod-retirement', 'Task notes.\n**Depends On:** Z9\n\nSTOP: prod-retirement')
        self.assert_invalid(bad, 'Task B2.1 has Depends On outside its header')

    def test_rejects_inconsistent_count_or_progress(self):
        self.assert_invalid(LEGACY.replace("tasks_count: 2", "tasks_count: 3"), "tasks_count must equal 2")
        self.assert_invalid(LEGACY.replace("status: pending", "status: completed"), "completed plan has pending tasks")
        self.assert_invalid(LEGACY.replace("- Task 2:", "- Task 1:"), "duplicate status for Task 1")
        self.assert_invalid(STAGED.replace("- Task A1: [x] completed (evidence: uat-check)", "- Task A1: [ ] pending")
                            .replace("- Task B2.1: [ ] pending", "- Task B2.1: [x] completed (evidence: prod-check)"),
                            "completed Task B2.1 has pending prerequisite Task A1")
        self.assert_invalid(STAGED.replace(' (evidence: uat-check)', ''),
                            'completed Task A1 needs an evidence reference')
        self.assert_invalid(STAGED.replace('- Task A1:', '    - Task A1:'),
                            'Execution Status requires')

    def test_nested_legacy_subtask_is_part_of_parent_not_an_extra_task(self):
        plan = LEGACY.replace("### Task 2:", "#### Task 1.1: Check inside Task 1\n### Task 2:")
        result = self.check(plan)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_version_two_task_headings_must_be_flat_under_tasks(self):
        self.assert_invalid(STAGED.replace('### Task B2.1:', '#### Task B2.1:'),
                            'Task B2.1 must use ### Task under ## Tasks')
        self.assert_invalid(STAGED.replace('## Tasks', '## Other'),
                            'Task A1 must use ### Task under ## Tasks')

    def test_legacy_nested_task_requires_manual_gate_review(self):
        plan = LEGACY.replace('### Task 2:', '#### Task 1.1: Check\n**Approval Gate:** manual-check\n### Task 2:')
        result = self.check(plan, '--next')
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn('check target and gates of nested legacy Task 1.1', result.stdout)

    def test_resume_completed_rows_still_requires_closeout(self):
        plan = STAGED.replace('- Task B2.1: [ ] pending', '- Task B2.1: [x] completed (evidence: prod-check)')
        result = self.check(plan, '--next')
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn('final verification and closeout', result.stdout)
        self.assertNotIn('Next candidate:', result.stdout)

    def test_no_resume_on_rolled_back_plan(self):
        result = self.check(STAGED.replace("status: in_progress", "status: rolled_back"), "--next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No next task: plan is rolled_back", result.stdout)
        self.assertNotIn("Next candidate:", result.stdout)


if __name__ == "__main__":
    unittest.main()
