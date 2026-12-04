# Operation Plan Execution Contract

- [Plan and task metadata](#plan-and-task-metadata)
- [Before acting or dispatching](#before-acting-or-dispatching)
- [Recovery and failure](#recovery-and-failure)
- [Progress and resume](#progress-and-resume)

Both execution skills and the plan checker use this contract. Plan review,
structural validation and a gate label do **not** authorize any action.

## Plan and task metadata

- Keep **Plan → Task → Step**. A task has one verifiable objective; a step has
  one unambiguous action. Keep `### Task ID: Title` headings flat under `## Tasks`.
  Group with an optional `**Phase:**` label; put any required phase-exit check
  in a task and reference it as a prerequisite. Do not introduce Stage headings.
- Unversioned plans (or `schema_version: 1`) keep the scalar `environment`
  and existing task format. Inherit that environment when no task field exists.
  Resolve the exact target from the task's commands and resource scope. Keep all
  explicit legacy gates and apply the same live checks below; do not migrate a
  plan in flight just to use this workflow.
- For new plans use `schema_version: 2`. Declare either one `environment` or
  an `environments` list, not both. Allowed labels: `local` (no infrastructure
  target), `sit`, `uat`, `prod`, `mgmt`. A control-repo action that triggers a
  live change targets the **destination** environment, not `local`.
- In each version 2 task header, before prose, lists, or steps, declare
  `**Environment:**`, `**Target:**` (exact host/account/cluster and resource or
  repo/ref as applicable), and `**Recovery Type:**`. Keep targets within one
  environment per task, and declare every touched environment in plan scope.
- Use globally unique, stable IDs (alphanumeric or dot-separated alphanumeric,
  with a digit). `tasks_count` counts runnable tasks, not steps, phase labels,
  or legacy deeper prefix subtasks that belong to their parent.
- `**Depends On:**` lists comma-separated IDs of earlier runnable tasks. IDs
  are literal; reject unknown, repeated, self, and forward references (which
  also excludes cycles). A dependency requires verified completion and a
  still-valid result. `Interfaces` still describes the values that cross the
  boundary. File order is the default; dependencies are not a scheduler or
  permission to parallelize work.
- `**Approval Gate:**` names a checkpoint, e.g. `prod-apply`; use one label
  with letters, digits, hyphens or underscores, starting with a letter. Required
  on version 2 `prod`/`mgmt`, recoverable and irreversible tasks, and wherever
  policy or the plan requires a checkpoint. Add `STOP: <label>` immediately
  before the gated step and state the checks and precise action to approve.
  A diagram, when needed, depicts these controls; it cannot replace them.
- A task may reference a reusable runbook instead of restating it. Declare
  `**Runbook:** <repo path>`, `**Runbook Revision:** <commit SHA>` and
  `**Runbook Scope:** <phases or steps this task covers>` together, in the task
  header. The controller resolves the runbook at that revision, keeps the
  task's target and approved action scope, and still applies the task's own
  gate before dispatching — the reference widens nothing. The runbook's own
  document contract is `srepowers-core:sre-runbook`.

**Structure check:** With Python, PyYAML and Bash already available, run
`python3 /absolute/path/to/writing-operation-plans/scripts/validate-plan.py PLAN_FILE`.
The helper is read-only. It checks metadata, task and status rows, dependency
order and the presence of declared STOP markers. Review the actual placement,
expected evidence and authorization manually. With `--next`, exit `3` lists
resume, dependency or approval checks the controller still has to satisfy;
exit `0` also grants no permission. Exit `1`
means the check failed; resolve the problem before executing, not by switching
validation paths. If the tooling is unavailable, perform the same structural
checks by reading the plan. If you cannot resolve the structure, STOP.

## Before acting or dispatching

1. Identify the next eligible task from the plan and actual progress. Recheck
   its prerequisite results and any required promotion evidence on the exact
   artifact/revision being promoted. A SIT or UAT checkbox is not that evidence.
2. Resolve the actual target and environment from current state. Match it to
   the approved plan and the exact command; do not trust an ambient context,
   mutable alias, branch name, or a plan label alone. A mismatch or unknown
   target is a STOP, including on legacy plans.
3. Confirm current, explicit approval for the named target and action wherever
   required, before even dispatching a worker that could take it. Check each
   boundary separately: promotion, production access (including live reads),
   and irreversible steps. For a SIT → UAT → PROD promotion, verify the prior
   environment before crossing each boundary and ask explicitly before PROD.
   Apply approval is not reboot, restart, or sibling-target approval. A general "continue", a parsed
   plan, a passed prerequisite, or a prior ledger entry is not approval.
4. Before any mutation, show the applicable preview and expected blast radius,
   and check the recovery requirements for the task's type below. If no preview
   exists, state what will happen, capture the applicable state independently,
   and get the separate approval required by policy. Irreversible work still
   needs a preview when supported. Do not include an unapproved action in a
   worker's brief; the controller handles same-task prep and preview up to the gate.

## Recovery and failure

| Recovery Type | What the task documents in `Rollback` |
|---|---|
| `read-only` | `N/A (read-only)`; verify the observation or collected evidence, without manufacturing a change or undo. |
| `reversible` | Exact reachable undo and an independent post-undo check. |
| `recoverable` | Tested restore/rebuild procedure with verified backup or source, reachable access, expected downtime and potential data loss, and an explicit approval gate. |
| `irreversible` | What cannot be recovered, any remaining containment or partial recovery, loss/downtime bounds, and an explicit informed risk decision. If policy requires an undo and none exists, stop. |

On failure, stop the affected batch and inspect live state. Use the approved
undo or recovery procedure only when its preconditions and authorization still
hold, and verify the result. Otherwise contain within scope and escalate. Never
retry uncertain mutations, change a verification threshold to match the result,
or mark an irreversible effect rolled back just because a backup exists.

## Progress and resume

- Before starting the task, set `status: in_progress` and record its ID and
  target. Capture a baseline before mutation; record evidence as work proceeds.
  Give each runnable task
  one `## Execution Status` row: `- Task ID: [ ] pending` or
  `- Task ID: [x] completed (evidence: ...)`. Use a commit SHA when applicable;
  a live-only or read-only task cites reviewable observations instead.
- Mark a task complete only after verification and its required review. A
  `pending` plan has no completed tasks. A `completed` plan has all tasks done
  and final checks verified; `rolled_back` records verified recovery. Neither
  terminal state dispatches more work. Preserve history on rollback.
- On resume, reconcile each task ID and its evidence with actual state and
  any ledger before continuing. Do not assume a numbered completed prefix or
  re-run an interrupted task blindly. Revalidate the next task's prerequisites,
  target, and current approvals. Unreconciled state or a missing gate means STOP.
  If no tasks are pending but the plan is still `in_progress`, run the remaining
  final checks, not the tasks again.
