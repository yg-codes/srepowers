# Release Notes

## Unreleased

- Isolate operation task briefs at section boundaries and reject duplicate IDs.
- Add version 2 operation plans with explicit scope, prerequisites, approval
  gates and recovery types. Legacy scalar plans remain supported. Both execution
  skills recheck state on resume and support review evidence without Git commits.

## 5.42.0 — SREPowers public edition

An edition of SREPowers, shipping the
srepowers-core and srepowers-infra plugins by default, plus the
**opt-in** srepowers-swe plugin (installed by name).
The full distribution additionally ships srepowers-domain and
srepowers-private (site templates) as separate distributions.

This file is born-sanitized: edition notes are authored fresh here and
never derived from the private development history.
