#!/usr/bin/env bash
# Content wiring and safety invariants for sre-runbook. Behavior is covered by
# the skill's offline suites (validate-runbook, skill examples) and by the eval
# fixtures, whose goldens the contract checker validates.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CORE="$ROOT/plugins/srepowers-core/skills"
SKILL="$CORE/sre-runbook/SKILL.md"
README="$CORE/sre-runbook/README.md"
FIXTURES="$ROOT/evals/fixtures/sre-runbook"

require() {
  [ "${1:-}" = "--" ] && shift
  if ! rg -q -- "$1" "$2"; then
    printf '[FAIL] %s: %s\n' "$(basename "$2")" "$1" >&2
    return 1
  fi
}

refuse() {
  [ "${1:-}" = "--" ] && shift
  if rg -q -- "$1" "$2"; then
    printf '[FAIL] %s must not contain: %s\n' "$(basename "$2")" "$1" >&2
    return 1
  fi
}

errors=0
# Shared safety semantics come from the operation-plan contract; the checker is wired in.
require 'execution-contract\.md' "$SKILL" || errors=$((errors + 1))
require 'validate-runbook\.py' "$SKILL" || errors=$((errors + 1))
require 'validate-runbook\.py' "$README" || errors=$((errors + 1))

# Fail-closed, bounded, non-interactive commands and the two-document separation.
for term in 'sudo -n' 'BatchMode=yes' '--max-time' 'STOP:' 'Pending — not yet executed' 'execution record' 'Recovery Type'; do
  require -- "$term" "$SKILL" || errors=$((errors + 1))
done
for status in pending passed failed blocked skipped unknown; do
  require -- "\`$status\`" "$SKILL" || errors=$((errors + 1))
done
for outcome in in_progress succeeded recovered aborted failed; do
  require -- "\`$outcome\`" "$SKILL" || errors=$((errors + 1))
done
require -- 'HTML comments are invisible structure' "$SKILL" || errors=$((errors + 1))
require -- 'audit history, not current authorization' "$SKILL" || errors=$((errors + 1))
require -- 'at most one unambiguous entry' "$SKILL" || errors=$((errors + 1))
require -- 'Success Check' "$SKILL" || errors=$((errors + 1))
refuse -- 'Approved By' "$SKILL" || errors=$((errors + 1))
refuse -- 'Approved By' "$README" || errors=$((errors + 1))
for fixture in "$FIXTURES"/*.yaml; do
  refuse -- 'Approved By' "$fixture" || errors=$((errors + 1))
done
require -- "closed as" "$SKILL" || errors=$((errors + 1))
require -- '--output json' "$SKILL" || errors=$((errors + 1))
for type in read-only reversible recoverable irreversible; do
  require -- "\`$type\`" "$SKILL" || errors=$((errors + 1))
done

# `--no-block` is documented only as asynchronous submission, never as a no-prompt flag.
rg -q -U -- '`--no-block` only\n  queues the job' "$SKILL" || {
  echo "[FAIL] SKILL.md does not describe --no-block as job submission" >&2
  errors=$((errors + 1))
}

# The superseded guidance must not survive in the skill or its README.
refuse 'Use `--yes`, `--force`, `--batch` flags' "$SKILL" || errors=$((errors + 1))
refuse -- '--force' "$README" || errors=$((errors + 1))
refuse 'Skip host key prompt' "$SKILL" || errors=$((errors + 1))
refuse 'StrictHostKeyChecking=no' "$README" || errors=$((errors + 1))
refuse 'for graceful failure handling' "$SKILL" || errors=$((errors + 1))
refuse 'Part 0: Dry-Run Validation' "$SKILL" || errors=$((errors + 1))

# Every fixture enforces the per-step contract mechanically; the runner and the linter know the key.
count=0
for fixture in "$FIXTURES"/*.yaml; do
  count=$((count + 1))
  require '^structure_check: python3 plugins/srepowers-core/skills/sre-runbook/scripts/validate-runbook\.py --strict$' "$fixture" || errors=$((errors + 1))
done
if [ "$count" -lt 5 ]; then
  echo "[FAIL] expected at least 5 sre-runbook fixtures, found $count" >&2
  errors=$((errors + 1))
fi
require 'structure_check' "$CORE/skill-test-runner/SKILL.md" || errors=$((errors + 1))
require 'structure-check-script-missing' "$CORE/fixture-lint/SKILL.md" || errors=$((errors + 1))

[ "$errors" -eq 0 ]
printf '[PASS] sre-runbook wiring and safety invariants hold (%s fixtures)\n' "$count"
