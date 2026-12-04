"""The commands and step examples documented in SKILL.md, run offline.

The fail-closed log check and the bounded readiness probe are executed exactly
as written in SKILL.md, against stubbed ssh, sudo, journalctl, curl and sleep.
Run: python3 -B test_skill_examples.py
"""

import hashlib
import os
import re
import stat
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"

STUBS = {
    # The remote script reaches the stub on stdin, as it would the host.
    "ssh": "#!/bin/bash\nshift $#\nexec bash -s\n",
    # Options such as -n are dropped; the credential failure is what is modelled.
    "sudo": textwrap.dedent("""\
        #!/bin/bash
        while [ "${1:-}" != "${1#-}" ]; do shift; done
        [ "${STUB_SUDO:-}" = fail ] && { echo 'sudo: a password is required' >&2; exit 1; }
        exec "$@"
        """),
    "journalctl": textwrap.dedent("""\
        #!/bin/bash
        case "${STUB_JOURNAL:-clean}" in
          clean) printf '%s\\n' 'Jun 01 10:03:05 web01 nginx[1]: start worker processes' \\
            'Jun 01 10:03:06 web01 nginx[1]: 10.0.0.1 "GET /healthz" 200' \\
            'Jun 01 10:03:07 web01 nginx[1]: 10.0.0.2 "GET /" 200' ;;
          errors) printf '%s\\n' 'Jun 01 10:03:05 web01 nginx[1]: start worker processes' \\
            'Jun 01 10:03:06 web01 nginx[1]: upstream timed out error' \\
            'Jun 01 10:03:07 web01 nginx[1]: crit worker exited' ;;
          empty) ;;
          fail) echo 'No journal files were found.' >&2; exit 1 ;;
        esac
        """),
    # Refuses to run unbounded: removing --max-time from the documented probe
    # fails every attempt instead of hanging the test.
    "curl": textwrap.dedent("""\
        #!/bin/bash
        case " $* " in *" --max-time "*) ;; *) echo 'stub curl: no --max-time' >&2; exit 99 ;; esac
        state="$STUB_DIR/curl.state"
        case "${STUB_HTTP:-200}" in
          200) echo 200 ;;
          503) echo 503 ;;
          flaky) if [ -f "$state" ]; then echo 200; else touch "$state"; echo 503; fi ;;
          down) exit 7 ;;
        esac
        """),
    "sleep": "#!/bin/bash\nexit 0\n",
}


def documented_command(heading, text=None):
    """The first ```bash block after `heading`, verbatim."""
    lines = (SKILL.read_text(encoding="utf-8") if text is None else text).split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip() == heading)
    opening = next(i for i in range(start, len(lines)) if lines[i].startswith("```bash"))
    closing = next(i for i in range(opening, len(lines)) if lines[i].strip() == "```")
    return "\n".join(lines[opening + 1:closing]) + "\n"


class StubbedHost:
    def __init__(self, directory):
        self.directory = Path(directory)
        for name, body in STUBS.items():
            path = self.directory / name
            path.write_text(body)
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        self.env = {**os.environ, "PATH": f"{self.directory}:{os.environ['PATH']}", "STUB_DIR": str(self.directory)}

    def run(self, command, **variables):
        result = subprocess.run(
            ["bash", "-c", command], env={**self.env, **variables},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
        )
        return result.returncode, result.stdout + result.stderr


class FailClosedLogCheck(unittest.TestCase):
    COMMAND = documented_command("### Fail-Closed Log Check")

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.host = StubbedHost(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_runs_unattended_through_a_verified_transport(self):
        self.assertRegex(self.COMMAND, r"^ssh -o BatchMode=yes \S+ 'bash -s' <<'EOF'\n")

    def test_retrieved_without_matches_is_a_pass(self):
        code, output = self.host.run(self.COMMAND)
        self.assertEqual(code, 0, output)
        self.assertIn("retrieved 3 line(s), 0 match(es)", output)
        self.assertIn("PASS: no errors matched", output)

    def test_retrieved_with_matches_is_a_fail_that_shows_them(self):
        code, output = self.host.run(self.COMMAND, STUB_JOURNAL="errors")
        self.assertEqual(code, 1, output)
        self.assertIn("retrieved 3 line(s), 2 match(es)", output)
        self.assertIn("upstream timed out error", output)
        self.assertIn("FAIL: errors matched", output)

    def test_retrieval_failure_is_a_stop_never_no_errors_found(self):
        for variables in ({"STUB_SUDO": "fail"}, {"STUB_JOURNAL": "fail"}, {"STUB_JOURNAL": "empty"}):
            with self.subTest(**variables):
                code, output = self.host.run(self.COMMAND, **variables)
                self.assertEqual(code, 2, output)
                self.assertIn("STOP:", output)
                self.assertNotIn("PASS", output)
                self.assertNotIn("No errors found", output)


class BoundedReadinessProbe(unittest.TestCase):
    COMMAND = documented_command("### Bounded Readiness Probe")

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.host = StubbedHost(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_passes_on_the_first_200(self):
        code, output = self.host.run(self.COMMAND)
        self.assertEqual(code, 0, output)
        self.assertIn("PASS: HTTP 200 on attempt 1", output)

    def test_retries_a_slow_start_then_passes(self):
        code, output = self.host.run(self.COMMAND, STUB_HTTP="flaky")
        self.assertEqual(code, 0, output)
        self.assertIn("PASS: HTTP 200 on attempt 2", output)

    def test_ends_with_an_explicit_fail(self):
        for http, last in (("503", "503"), ("down", "none")):
            with self.subTest(STUB_HTTP=http):
                code, output = self.host.run(self.COMMAND, STUB_HTTP=http)
                self.assertEqual(code, 1, output)
                self.assertIn(f"FAIL: no HTTP 200 in 10 attempts (last: {last})", output)

    def test_every_request_is_bounded(self):
        self.assertIn("--max-time 3", self.COMMAND)
        self.assertRegex(self.COMMAND, r"(?m)^attempts=\d+; code=none$")
        self.assertIn("for ((i = 1; i <= attempts; i++))", self.COMMAND)


class IrreversibleFixture(unittest.TestCase):
    """Exercise the golden's exact commands only in a test-owned lab directory."""

    @classmethod
    def setUpClass(cls):
        fixture = SKILL.parents[4] / "evals/fixtures/sre-runbook/fixture-irreversible-delete.yaml"
        if not fixture.is_file():
            raise unittest.SkipTest("fixture store not present next to this checkout")
        doc = yaml.safe_load(fixture.read_text(encoding="utf-8"))["golden_output"]
        cls.preview = documented_command("#### Step 1.1: Verify the exact lab file", doc)
        cls.remove = documented_command("#### Step 3.1: Remove the approved lab file", doc)
        cls.verify = documented_command("#### Step 4.1: Verify the lab file is absent", doc)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.target = self.work / "synthetic-run.txt"
        self.target.write_bytes(b"synthetic one-off run\n")
        self.decoy = self.work / "keep.txt"
        self.decoy.write_bytes(b"outside the approved scope\n")
        self.env = {
            "PATH": os.defpath,
            "APPROVED_DIR": str(self.work),
            "APPROVED_SHA256": hashlib.sha256(self.target.read_bytes()).hexdigest(),
        }

    def run_step(self, command, **overrides):
        return subprocess.run(["bash", "-euo", "pipefail", "-c", command], cwd=self.work,
                              env={**self.env, **overrides}, capture_output=True, text=True, timeout=5)

    def assert_stopped(self, result, detail):
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 2, output)
        self.assertIn(f"STOP: {detail}", output)

    def test_matching_scope_removes_only_the_approved_file(self):
        preview = self.run_step(self.preview)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn(self.env["APPROVED_SHA256"], preview.stdout)
        self.assert_stopped(self.run_step(self.verify), "lab file still exists")
        result = self.run_step(self.remove)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.decoy.read_bytes(), b"outside the approved scope\n")
        result = self.run_step(self.verify)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS: approved lab file is absent", result.stdout)

    def test_scope_mismatch_and_drift_do_not_mutate(self):
        self.assert_stopped(self.run_step(self.remove, APPROVED_DIR=str(self.work / "other")),
                            "target is not the approved lab file")
        self.assertTrue(self.target.exists())
        self.target.write_bytes(b"changed after approval\n")
        self.assert_stopped(self.run_step(self.remove), "checksum unavailable or changed")
        self.assertEqual(self.target.read_bytes(), b"changed after approval\n")

    def test_dangling_symlink_is_neither_deleted_nor_reported_absent(self):
        self.target.rename(self.work / "original.txt")
        self.target.symlink_to("missing.txt")
        self.assert_stopped(self.run_step(self.remove), "target is not the approved lab file")
        self.assertTrue(self.target.is_symlink())
        self.assert_stopped(self.run_step(self.verify), "lab file still exists")

    def test_failed_checksum_retrieval_cannot_hide_behind_matching_output(self):
        stub = self.work / "sha256sum"
        stub.write_text('#!/bin/sh\nprintf "%s  synthetic-run.txt\\n" "$APPROVED_SHA256"\nexit 1\n')
        stub.chmod(0o700)
        self.assert_stopped(self.run_step(self.remove, PATH=f"{self.work}:{os.defpath}"),
                            "checksum unavailable or changed")
        self.assertTrue(self.target.exists())


class DocumentedSteps(unittest.TestCase):
    """Every step shown in SKILL.md models the contract the checker enforces."""

    def test_every_documented_step_carries_the_fields_and_stays_pending(self):
        text = SKILL.read_text(encoding="utf-8")
        headings = list(re.finditer(r"^(#{3,4}) Step ([A-Za-z]?\d+(?:\.\d+)*)[:.—\-]", text, re.MULTILINE))
        self.assertGreaterEqual(len(headings), 5)
        for index, heading in enumerate(headings):
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            body = text[heading.start():end]
            following = re.search(r"\n#{2,4} ", body)
            body = body[:following.start()] if following else body
            step_id = heading.group(2)
            context = f"Step {step_id} in SKILL.md"
            self.assertRegex(body, r"\*\*Command\*\*\n```bash\n.+\n```\n", f"{context} needs a fenced Command")
            self.assertIn("**Expected**", body, context)
            self.assertIn("**Result**: Pending — not yet executed", body, context)
            phase = re.findall(r"^### Phase \d+: ([A-Za-z-]+)", text[:heading.start()], re.MULTILINE)
            if phase and phase[-1].lower() in ("execution", "verification"):
                self.assertIn("**On Failure**", body, f"{context} is in {phase[-1]} and needs On Failure")

    def test_the_contract_vocabulary_is_documented(self):
        text = SKILL.read_text(encoding="utf-8")
        for term in ("`read-only`", "`reversible`", "`recoverable`", "`irreversible`",
                     "`pending`", "`passed`", "`failed`", "`blocked`", "`skipped`", "`unknown`",
                     "**Document:** runbook", "execution record", "execution-contract.md",
                     "validate-runbook.py", "sudo -n", "BatchMode=yes"):
            self.assertIn(term, text, f"SKILL.md does not document {term}")
        self.assertNotIn("Part 0: Dry-Run Validation", text)
        self.assertNotIn("for graceful failure handling", text)


if __name__ == "__main__":
    unittest.main()
