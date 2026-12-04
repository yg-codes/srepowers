# Release Notes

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
