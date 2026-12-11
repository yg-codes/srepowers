# Release Notes

## 5.44.1 — puppet-fact-query fail-closed fetch

`puppet-fact-query` Method 2 no longer trusts pipeline exit codes: every
PuppetDB fetch runs `curl -sS -f` and the output is asserted (`jq -e
'type=="array"'`, then `rows: N`) before use — HTTP error bodies can no longer
read as a successful pull. Zero rows warns instead of crashing; the
environment-map fetch keeps a hard fail on 0 nodes, stated explicitly.
Execution now pipes the staged script over stdin (`ssh 'bash -s' < script`),
so nothing is written on the master. Adds PuppetDB v4 query-syntax notes from
the upstream docs (no `fields` parameter; explicit subqueries; `from` requires
an extract inside) labelled as not exercised by the tested flow, and a
plain-fetch recipe (unfiltered `/nodes`, `kernelrelease`/`os` facts, local
`certname` join) validated live 2026-12-11. Workflow, accuracy checklist and
guardrails updated to match.

## 5.44.0 — sre-runbook safety contract

`sre-runbook` adopts the operation-plan execution safety principles without a
task hierarchy: Runbook → optional Phase → Step, an authoritative template,
STOP gates for production access and for the action, and the four recovery
types. The reusable runbook stays pending; each execution is a separate record
with passed, failed, blocked, skipped and unknown rows, a required `Outcome`
(`in_progress`, `succeeded`, `recovered`, `aborted`, `failed`), structured
`Approval Evidence` and a reconcile-before-retry resume rule. Recorded evidence
is audit history — every gated step still needs a current decision — and
non-interactive flags never stand in for approval.

Ships `validate-runbook.py`, a read-only structure check (`--next`, `--strict`)
whose tests validate every fixture golden and run the documented commands
against stubs. `skill-test-runner` fixtures may declare `structure_check` to
run a checker on the captured output, and `fixture-lint` verifies that command.
Operation-plan tasks may pin a runbook (`Runbook`, `Runbook Revision`,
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
