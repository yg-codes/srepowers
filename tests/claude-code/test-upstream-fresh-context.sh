#!/usr/bin/env bash
# Structural regression for mattpocock 7739eae/a496f55, not a runtime-isolation test.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
python3 - "$ROOT" <<'PY'
from pathlib import Path
import sys
import unittest

ROOT = Path(sys.argv[1])
SWE = ROOT / 'plugins/srepowers-swe/skills'
CORE = ROOT / 'plugins/srepowers-core/skills'


class DispatchInstructions(unittest.TestCase):
    def test_each_dispatch_owner_names_fresh_context(self):
        paths = [SWE / 'implement-spec/SKILL.md', SWE / 'codebase-design/DESIGN-IT-TWICE.md',
                 SWE / 'improve-codebase-architecture/SKILL.md', SWE / 'wayfinder/SKILL.md',
                 CORE / 'code-reviewer/SKILL.md']
        for path in paths:
            with self.subTest(path=path):
                self.assertIn('fresh context window', path.read_text())

    def test_implementer_lifecycle(self):
        text = (SWE / 'implement-spec/SKILL.md').read_text()
        self.assertIn('fresh **implementer subagent** for each ticket', text)
        self.assertIn('single fresh **implementer subagent**', text)
        self.assertIn('srepowers-swe:tdd', text)
        self.assertIn('srepowers-core:code-reviewer', text)
        self.assertIn('srepowers-swe:project-onboarding', text)

    def test_review_order_preserved(self):
        text = (CORE / 'code-reviewer/references/spec-compliance-review.md').read_text()
        self.assertIn('Complete Stage 1 (spec compliance) BEFORE Stage 2 (code quality)', text)

    def test_grilling_not_recast_as_parallel_rounds(self):
        text = (SWE / 'grilling/SKILL.md').read_text()
        self.assertIn('one at a time', text)


unittest.main(argv=[sys.argv[0]], verbosity=2)
PY
