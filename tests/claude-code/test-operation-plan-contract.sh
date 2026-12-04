#!/usr/bin/env bash
# Content wiring only; deterministic behavior lives in the plan/helper tests.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SKILLS="$ROOT/plugins/srepowers-core/skills"
require() {
  if ! rg -q -- "$1" "$2"; then
    printf '[FAIL] %s: %s\n' "$2" "$1" >&2
    return 1
  fi
}

errors=0
for skill in writing-operation-plans executing-operation-plans subagent-driven-operation; do
  require 'execution-contract\.md' "$SKILLS/$skill/SKILL.md" || errors=$((errors + 1))
done
require 'schema_version: 2' "$SKILLS/writing-operation-plans/SKILL.md" || errors=$((errors + 1))
require 'execution-contract\.md' "$SKILLS/writing-operation-plans/plan-checker-prompt.md" || errors=$((errors + 1))
require 'evidence-only' "$SKILLS/subagent-driven-operation/task-reviewer-prompt.md" || errors=$((errors + 1))
require 'evidence-only' "$SKILLS/subagent-driven-operation/re-review-prompt.md" || errors=$((errors + 1))
require 'evidence-only' "$SKILLS/subagent-driven-operation/references/final-review.md" || errors=$((errors + 1))
require '### [0-9]+\. Recovery' "$SKILLS/writing-operation-plans/plan-checker-prompt.md" || errors=$((errors + 1))
# Runbooks share the safety semantics without the plan schema; a task may pin one.
require 'execution-contract\.md' "$SKILLS/sre-runbook/SKILL.md" || errors=$((errors + 1))
require '\*\*Runbook:\*\*' "$SKILLS/writing-operation-plans/execution-contract.md" || errors=$((errors + 1))
require 'Runbook Revision' "$SKILLS/writing-operation-plans/SKILL.md" || errors=$((errors + 1))
[ "$errors" -eq 0 ]
printf '[PASS] shared operation-plan contract and evidence-only review are wired\n'
