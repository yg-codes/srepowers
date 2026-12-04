# Final Review and Finish

Part of `srepowers-core:subagent-driven-operation`. Every task in the plan
is complete. Read this once, here — do not carry it from memory.

## The final whole-operation review

- **Tracked changes:** Fill `srepowers-core:requesting-review-sre`'s
  `code-reviewer.md`. From the execution working tree, run
  `bash /absolute/skill/scripts/review-package PLAN_FILE MERGE_BASE HEAD`
  with the commit the branch started from. Include the printed package path
  and verified live evidence for mixed operations.
- **Evidence-only:** Do not use the Git-only template. Give a read-only reviewer
  the approved scope, verified task and final outputs, prerequisites, recovery
  and side-effect evidence. Ask for a closeout verdict and blockers, not a
  merge/apply verdict. No dummy commit or empty diff.

Use the most capable available reviewer. Include deferred and parked findings
from the ledger in either path.

If the final whole-operation review returns findings, dispatch **ONE** fix
subagent with the complete findings list — not one fixer per finding
(per-finding fixers each rebuild context and re-run checks). Then run
exactly one scoped re-review of the fix wave using
[../re-review-prompt.md](../re-review-prompt.md): a fix-range package for
tracked changes or refreshed, independently verified evidence otherwise.
Revalidate approval before any additional live effect.

**An unresolved Critical or Important finding after that re-review is a
stop, not a parking decision.** This is authorization to merge or close out,
not execution: the six running-plan stop classes govern rulings *inside* the
approved envelope, and a known production-readiness defect sitting in the
branch at merge time is outside it (stop class 3 already names a merge).
Present it to the operator yourself — the finding, its impact, its failure
mode, and what fixing it would take — and record their call in the ledger:
`Final: <finding> — operator accepted for merge: <their reason>` or
`Final: <finding> — fix dispatched (second wave, operator-approved)`. A
controller ruling never accepts a Critical/Important defect into a merge;
only the operator's explicit word does. Minor findings park with rulings as
in the fix loop's breaker ([fix-loop.md](fix-loop.md)).

## Finish

**Before you delete anything, surface every ruling.** Collect every ledger
line containing `Ruling:` — preflight rulings, parked findings, breaker
adjudications, all of them — into your final message under "Rulings I
made", in the order you made them, each with what it costs if wrong. The
list is exhaustive: if the ledger holds a ruling, the list holds it. That
list is the only place the decisions you took on the operator's behalf
reach them — they read it and rework whatever you got wrong. A ruling that
dies with the workspace was a decision made in secret, and in an ops
context it is also an audit-trail gap: the plan file and the ticket are
where the record belongs, not a deleted scratch directory. Append the
ruling list to the plan file's evidence section before the workspace goes.

For tracked changes, use `srepowers-core:finishing-operation-branch`.
For evidence-only plans, persist the final evidence in the plan's durable
record. Only clean up this plan's workspace after review and durable closeout;
leave sibling directories alone.
