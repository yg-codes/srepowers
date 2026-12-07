# Release Notes

## Unreleased

- `sre-runbook` aligns with the operation execution contract without adding a task
  hierarchy: Runbook → optional Phase → Step, an authoritative template, STOP
  gates for production access and for the action, the four recovery types, and a
  separation between the reusable runbook and per-execution records with explicit
  passed, failed, blocked, skipped and unknown states and a reconcile-before-retry
  resume rule. Non-interactive flags no longer stand in for approval, `--force`
  is never recommended for prompts, and the log-check and readiness-probe examples
  fail closed.
- Ships `validate-runbook.py`, a read-only structure check with `--next` and
  `--strict`, whose unit tests also validate every `sre-runbook` fixture golden.
- `skill-test-runner` fixtures may declare `structure_check` to run a checker on
  the captured output; `fixture-lint` verifies the command names an existing script.
- Operation-plan tasks may reference a pinned runbook (`Runbook`, `Runbook Revision`,
  `Runbook Scope`); `validate-plan.py` requires all three and a commit SHA.

## 5.43.0 — operation-plan execution contract

Core and infra plugins harden the operation-plan workflow.
`writing-operation-plans` gains a shared execution contract: version 2 plans
declare explicit scope, prerequisites, approval gates and recovery types, and
legacy scalar `environment` plans keep working unchanged. Task briefs now stop
at section boundaries and reject duplicate task IDs. Both execution skills
recheck prerequisites and approvals on resume, and read-only or live-only
tasks review from recorded evidence instead of requiring a Git commit.

## 5.42.0 — SREPowers public edition

An edition of SREPowers, shipping the
srepowers-core and srepowers-infra plugins by default, plus the
**opt-in** srepowers-swe plugin (installed by name).
The full distribution additionally ships srepowers-domain and
srepowers-private (site templates) as separate distributions.

This file is born-sanitized: edition notes are authored fresh here and
never derived from the private development history.
