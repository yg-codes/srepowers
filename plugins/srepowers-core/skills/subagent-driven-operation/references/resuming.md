# Resuming From an Existing Ledger

Part of `srepowers-core:subagent-driven-operation`. This plan's workspace
already has a ledger at `<workspace>/progress.md`.

Read the [execution contract](../../writing-operation-plans/execution-contract.md#progress-and-resume).
If the ledger belongs to this plan, reconcile each task ID across its status
row, ledger, recorded revision or live evidence, and actual state. A completion
line is a record to verify, not permission or a reason to replay the action.
Stop on contradictions or uncertain effects. A task last seen in a fix round
can resume that review loop only after reconciling its effects and current
scope (read [fix-loop.md](fix-loop.md) first). Reverify the next task's
prerequisites and obtain current approval at its gate.

A ledger whose first line names a different plan file, or a stray ledger at
`.srepowers/sdd/progress.md`, is not evidence for this plan. Leave it in place.
