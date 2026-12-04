---
name: executing-operation-plans
description: Use when you have a written infrastructure operation plan to execute in a separate session with review checkpoints - for long-running operations requiring human review between steps
license: MIT
---

# Executing Infrastructure Operation Plans

## Overview

Load infrastructure operation plan, review critically, execute tasks in batches with verification at each step, report for review between batches.

**Core principle:** Batch execution with checkpoints for safety verification and human review.

**Announce at start:** "I'm using the executing-operation-plans skill to execute this infrastructure operation plan."

## When to Use

| Use This When | vs. subagent-driven-operation |
|---------------|------------------------------|
| Separate session (can pause/resume) | Same session |
| Human checkpoints between batches and at gated actions | Controller checks each action's required approvals before dispatch |
| Best for tightly coupled or multi-environment operations | Best for mostly independent tasks |
| High-risk changes need approval checkpoints | Lower risk, faster iteration |

## The Process

### Step 0: Set Up Isolated Workspace

Before loading the plan:

```bash
git branch --show-current
kubectl config get-contexts -o name
```

**REQUIRED:** Use srepowers-core:using-git-worktrees-sre to create an isolated worktree for this operation. Do not execute on the main branch without explicit user consent.

### Step 1: Load and Review Plan

1. Read the plan and its referenced spec. Follow the shared [execution contract](../writing-operation-plans/execution-contract.md) for legacy and version 2 plans.
2. Validate scope, task IDs and prerequisites, required gates, recovery, and execution status before any action. A structural check is not permission to execute.
3. **Check resume state:** terminal plans do not dispatch tasks. Reconcile the task IDs, batch checkpoint decisions and evidence with actual state. Report the next candidate and STOP on a mismatch. If a batch was verified but its checkpoint decision is missing, reopen the checkpoint instead of replaying the batch or starting the next one.
4. Raise unresolved targets, unapproved work, missing recovery, or ambiguous verification before proceeding.

### Step 2: Pre-Execution Safety Check

Confirm the worktree, ref, resolved target, and action scope. Use only the
plan's scoped pre-checks for baseline and incident status. For Kubernetes, pin
`kubectl --context <context>` and namespace/resource selectors as applicable.
Do not run a generic cluster-wide probe or query a production target without
its required approval. If incidents are in progress, stop and report.

### Step 3: Execute Batch

**Default:** up to 3 tasks in one environment, ending before the next unmet
prerequisite or human gate. This applies to the initial batch too.

For each task, re-resolve its actual target, recheck prerequisites, and honor
the contract's [action gates](../writing-operation-plans/execution-contract.md#before-acting-or-dispatching).
Record `in_progress` before starting and capture a baseline before any
mutation. Read-only tasks verify and record observations without an apply or commit. Mutating tasks follow TDO:
verify RED or baseline, show the preview or obtain the required no-preview
approval, check recovery readiness, stop for any gated action, then execute,
verify GREEN and check side effects.

### Step 4: Batch Verification

After the batch, verify the target and affected adjacent services using the
plan's scoped checks and expected outputs. Do not widen query scope to get a
pass. Confirm the checks' authorization before running them.

**Update execution state in plan file:**
- Mark each verified task `[x] completed (evidence: reference)` promptly. Cite a commit only if there is one.
- Keep `status: in_progress` through final verification; a batch summary is not completion evidence.

### Step 5: Report and Checkpoint

```text
Batch X Complete

Tasks: Task N ✅, Task N+1 ✅, Task N+2 ✅

Infrastructure State:
- Environment: <env>
- Components: <status>
- No errors: <verification>

Ready for:
1. Review current state
2. Approve next batch
3. Decide recovery if issues

Say "continue" to review the next batch; it does not approve a gated action.
If recovery is needed, confirm the exact procedure and target.
```

Record the operator's batch decision next to the evidence (batch boundary,
reviewed results, and decision). On resume a missing decision leaves this
checkpoint pending. This decision is distinct from any action-specific gate.

### Step 6: Continue or Complete

**If more tasks:** Wait for the checkpoint decision. Before the next batch,
revalidate the target, relevant prerequisite evidence, and action approvals.

**If all tasks are verified:** Run the authorized final checks and update Execution
Status, Requirements Traceability and frontmatter. Use `finishing-operation-branch`
if there are branch artifacts; otherwise record the final infrastructure evidence.

## Deviation Handling

When unexpected situations arise during task execution:

| Rule | Type | Action | Max Retries |
|------|------|--------|-------------|
| **R1 - Minor bug** | Auto-fix | Fix, re-verify, continue | 3 |
| **R2 - Missing info** | Resolve from evidence | Read authoritative sources; stop if unresolved | 3 |
| **R3 - Output format drift** | Adjust parsing only | Keep the approved pass condition; stop if that condition changes or fails | 3 |
| **R4 - Scope, state or gate change** | **STOP** | Reconcile live state and present the decision to the operator | N/A |

Retries apply only to non-mutating checks or local edits within the approved
scope. Do not retry a failed or interrupted mutation until its actual effects
are reconciled and continuing is approved.

**Scope boundary:** Do not auto-fix pre-existing issues unrelated to the current task.

## Environment Promotion

Follow the promotion and exact-target approval rules in the execution
contract. Before UAT → PROD, confirm fresh UAT results for the exact revision
and ask the operator to approve the specific production action. Apply this
at the boundary, not merely after a batch report.

## Stop and Rollback

**STOP immediately when:**
- Verification fails after operation
- Unexpected side effects detected
- Infrastructure becomes unhealthy
- Active incident detected
- Instruction unclear

An unavailable service, rising errors, or data integrity issue requires immediate
containment or recovery assessment, not unconditional rollback. Reconcile actual
state and follow the contract's approved undo, restore/rebuild, containment, or
escalation path. Verify the result and record it before resuming.

## Integration

**Required workflow skills:**
- **using-git-worktrees-sre** - Set up isolated workspace
- **writing-operation-plans** - Creates the plan this skill executes
- **test-driven-operation** - Execute each operation with verification
- **finishing-operation-branch** - Close out after final verification if there are branch artifacts
