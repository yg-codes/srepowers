---
name: subagent-driven-operation
description: Use when executing infrastructure operation plans with independent tasks in the current session. For raw fan-out of independent parallel tasks use dispatching-parallel-agents-sre
license: MIT
---

# Subagent-Driven Operation

## Overview

Execute an infrastructure operation plan using isolated task briefs. The task
reviewer returns two verdicts: spec compliance and artifact quality.

**Core principle:** Isolate the task and its review. One reviewer returns both
verdicts from the task's diff or evidence.

**Why subagents:** You delegate tasks to specialized agents with isolated context. By precisely crafting their instructions and context, you ensure they stay focused and succeed at their task. They should never inherit your session's context or history — you construct exactly what they need. This also preserves your own context for coordination work. The same applies to the reviewer subagents: give each one precisely crafted review context, never your session history.

**Announce at start:** "I'm using the subagent-driven-operation skill to execute this infrastructure operation plan."

**Narration:** between tool calls, narrate at most one short line — the ledger and the tool results carry the record.

**Continuous execution inside the approved scope:** Skip generic check-ins, not
prerequisites or STOP gates. At every action boundary follow the shared
[execution contract](../writing-operation-plans/execution-contract.md). Check its
target, current approvals and evidence before executing or dispatching it.
If a task has an unapproved action after prep or preview, the controller
handles those checks itself and withholds the full brief until approval.

**Rulings, not stalls — inside the approved envelope.** A running plan does not wait on a human for questions the plan and the spec can settle. Reviewer findings that contest plan text, a plan that argues with itself, an ambiguity in a task's wording, a fix-round cap you would have asked to exceed — decide them. The spec is the binding authority, the plan is its argument, and your judgment settles what neither answers. Record every decision in the ledger as `Ruling: <what you decided> — <why> — <what it costs if wrong>`, and keep going. A wrong ruling on a reversible question costs rework the operator can see and undo; a session parked on it costs their whole day.

**Six stop classes.** A missing prerequisite, unreconciled state, or unsatisfied
contract or plan gate also blocks the affected action; do not rule past it.

1. An irreversible or destructive operation.
2. A security-sensitive action.
3. A side effect outside this worktree that norms say you ask about first — a merge, a push to a shared branch, a publish, a change to a live system beyond the plan's declared target.
4. A plan so broken that every path forward is a guess.
5. **Any mutating infrastructure step whose approval you do not already hold.** A subagent cannot ask for approval mid-flight, so an unapproved mutating step is either pre-approved in the dispatch prompt or stays with you. An apply approval never carries to a reboot, a restart, or a second host.
6. **Any ruling that would change blast radius, the rollback path, or a verification gate.** Widening scope, dropping a rollback, relaxing a gate, or re-authoring a runbook step is not inside the envelope the operator approved — no matter how confident the reasoning. Rule freely on *how* to satisfy the plan; never on *how much* it may touch or *whether* the undo survives.

For those six, stop and ask. Everything else gets a ruling.

## When to Use

```dot
digraph when_to_use {
    "Have operation plan?" [shape=diamond];
    "Tasks mostly independent?" [shape=diamond];
    "Stay in this session?" [shape=diamond];
    "subagent-driven-operation" [shape=box];
    "executing-operation-plans" [shape=box];
    "Manual execution or brainstorm first" [shape=box];

    "Have operation plan?" -> "Tasks mostly independent?" [label="yes"];
    "Have operation plan?" -> "Manual execution or brainstorm first" [label="no"];
    "Tasks mostly independent?" -> "Stay in this session?" [label="yes"];
    "Tasks mostly independent?" -> "Manual execution or brainstorm first" [label="no - tightly coupled"];
    "Stay in this session?" -> "subagent-driven-operation" [label="yes"];
    "Stay in this session?" -> "executing-operation-plans" [label="no - parallel session"];
}
```

**vs. Executing Plans (parallel session):**
- Same session (no context switch)
- Fresh subagent per task (no context pollution)
- One task reviewer after each task, returning spec-compliance and quality verdicts together
- Faster iteration (no human-in-loop between tasks)

## Pre-Flight Plan Review

Read the plan once, note its context and Global Constraints, and create a todo per task. **If the plan names a Spec, read that too:** the spec is the authority the plan argues from, and conflicts inside the plan resolve against it. A plan with no reachable spec gets a ledger note saying so — rulings made without one are provisional.

Before dispatching Task 1, read [references/preflight.md](references/preflight.md)
and run the conflict scan it describes. Its table and rulings go in the
ledger. A finding that trips a stop class is not yours to rule on — the
reference says what to do with those.

## Plan Parsing

1. Validate the plan against the execution contract before choosing a pattern. Resolve scope, runnable IDs and prerequisites, required gates, recovery, and execution status. Keep the legacy scalar format where applicable.
2. **Check resume state:** Do not dispatch from a terminal plan. Reconcile progress by ID from the status rows, ledger, and current state. Do not interpret a checked box as a completed prefix or current approval. STOP if the state cannot be reconciled.
3. **Select execution pattern** (below). Before each isolated dispatch, confirm the candidate's ready prerequisites, live target, and current approvals. A dependency within the same proposed segment still needs verified evidence before the next task starts.

## Execution Pattern Selection

The system selects a pattern based on plan characteristics. Announce the selected pattern at start.

| Pattern | When | How | Token Savings |
|---------|------|-----|---------------|
| **Inline** | <= 2 tasks AND risk_level != high | Execute in main context, no subagent spawn | ~14K per task avoided |
| **Segmented** | 3-6 tasks, no dependency between tasks in a segment and no decision checkpoint crossed | Batch 2-3 task briefs in one environment; verify in main context | ~30-50% vs full |
| **Full Subagent** | 7+ tasks, high risk, or checkpoints/dependencies requiring per-task supervision | Fresh subagent per authorized task; the controller owns decisions | Baseline |

**Inline pattern:** Follow the same action gates in the main context and
self-review. Commit only if the task changes tracked artifacts.

**Segmented pattern:** Send only the individual briefs for tasks inside the
segment, each with its approved target and action. Do not delegate a segment
that crosses environments, a prerequisite within the segment, an approval gate,
or an unverified recovery boundary. Review and record evidence per task.

## Subagent Contract

Every subagent invocation must declare five things before work starts:

| Contract Field | Requirement |
|----------------|-------------|
| **Exact scope** | One task, one segment, or one review role only |
| **Input artifacts** | Paste the relevant task text, context, diffs, and verification commands directly |
| **Allowed tools/commands** | Limit the subagent to the commands needed for its role |
| **Expected output schema** | Force structured status, evidence, and issues |
| **Scope boundary** | Subagent must not make final conclusions outside its assigned role |

Role boundaries:

| Role | Exact scope | Must not conclude |
|------|-------------|-------------------|
| **Operator** | Execute assigned task or segment, verify, self-review | Overall operation is complete |
| **Task reviewer** | One diff read, two verdicts: does the work match the spec, and are the artifacts well-built and safe | That the whole operation is production-ready — that is the final whole-operation review's job |
| **Final reviewer** | Broad whole-operation review of the entire branch on the most capable model | — |

## The Process

```dot
digraph process {
    rankdir=TB;

    subgraph cluster_per_task {
        label="Per Task";
        "Dispatch operator subagent (./operator-prompt.md)" [shape=box];
        "Operator subagent asks questions?" [shape=diamond];
        "Answer questions, provide context" [shape=box];
        "Operator executes, verifies and records evidence" [shape=box];
        "Prepare diff or evidence-only review input" [shape=box];
        "Dispatch task reviewer subagent (./task-reviewer-prompt.md)" [shape=box];
        "Task reviewer reports spec ✅ and quality approved?" [shape=diamond];
        "Resolve any ⚠️ cannot-verify items yourself" [shape=box];
        "Fix loop: read references/fix-loop.md before every round" [shape=box];
        "Mark task complete in TodoWrite" [shape=box];
    }

    "Read plan once, note context and global constraints, create TodoWrite + ledger" [shape=box];
    "Check Execution Status for resume point" [shape=box];
    "Select execution pattern (inline/segmented/full)" [shape=box];
    "More tasks remain?" [shape=diamond];
    "Final review and finish: read references/final-review.md" [shape=box];
    "Decide: merge to control repo or create MR" [shape=box style=filled fillcolor=lightgreen];

    "Read plan once, note context and global constraints, create TodoWrite + ledger" -> "Check Execution Status for resume point";
    "Check Execution Status for resume point" -> "Select execution pattern (inline/segmented/full)";
    "Select execution pattern (inline/segmented/full)" -> "Dispatch operator subagent (./operator-prompt.md)";
    "Dispatch operator subagent (./operator-prompt.md)" -> "Operator subagent asks questions?";
    "Operator subagent asks questions?" -> "Answer questions, provide context" [label="yes"];
    "Answer questions, provide context" -> "Dispatch operator subagent (./operator-prompt.md)";
    "Operator subagent asks questions?" -> "Operator executes, verifies and records evidence" [label="no"];
    "Operator executes, verifies and records evidence" -> "Prepare diff or evidence-only review input";
    "Prepare diff or evidence-only review input" -> "Dispatch task reviewer subagent (./task-reviewer-prompt.md)";
    "Dispatch task reviewer subagent (./task-reviewer-prompt.md)" -> "Task reviewer reports spec ✅ and quality approved?";
    "Task reviewer reports spec ✅ and quality approved?" -> "Fix loop: read references/fix-loop.md before every round" [label="no"];
    "Fix loop: read references/fix-loop.md before every round" -> "Dispatch task reviewer subagent (./task-reviewer-prompt.md)" [label="re-review; addressed, or parked at the cap"];
    "Task reviewer reports spec ✅ and quality approved?" -> "Resolve any ⚠️ cannot-verify items yourself" [label="yes"];
    "Resolve any ⚠️ cannot-verify items yourself" -> "Fix loop: read references/fix-loop.md before every round" [label="real gap found"];
    "Resolve any ⚠️ cannot-verify items yourself" -> "Mark task complete in TodoWrite" [label="clear"];
    "Mark task complete in TodoWrite" -> "Update Execution Status in plan file";
    "Update Execution Status in plan file" -> "More tasks remain?";
    "More tasks remain?" -> "Dispatch operator subagent (./operator-prompt.md)" [label="yes"];
    "More tasks remain?" -> "Final review and finish: read references/final-review.md" [label="no"];
    "Final review and finish: read references/final-review.md" -> "Decide: merge to control repo or create MR";
}
```

## Model Selection

Use the least powerful model that can handle each role to conserve cost and increase speed.

| Task Complexity | Model | Examples |
|----------------|-------|----------|
| **Mechanical** (1-2 files, clear spec) | haiku | Simple kubectl queries, config validation, log parsing, manifest generation |
| **Standard** (multi-file, integration) | sonnet | Most operations, troubleshooting, plan execution, Helm chart creation |
| **Complex** (architecture, judgment) | opus | Incident response, security reviews, complex architectural decisions |

**Signals:** Touches 1-2 manifests with complete spec → haiku. Multi-resource coordination → sonnet. Cross-cluster design or security review → opus.

**Always specify the model explicitly when dispatching a subagent.** An omitted model inherits your session's model — often the most capable and most expensive — which silently defeats this table.

**Turn count beats token price.** Wall-clock and context cost scale with how many turns a subagent takes, and the cheapest models routinely take 2-3× the turns on multi-step work — costing more overall. Use a mid-tier model as the floor for reviewers and for operators working from prose. When the task's plan text contains the complete commands/manifests to apply, execution is transcription plus verification — use the cheapest tier. The final whole-operation review gets the most capable tier, not the session default.

## Handling Operator Status

Operator subagents report one of four statuses. Handle each appropriately:

**DONE:** Choose the review input based on the task's planned effect, then dispatch the task reviewer:

- **Tracked artifact change:** Run `bash scripts/review-package PLAN_FILE BASE HEAD`
  through the absolute helper path. Use the BASE recorded before dispatch, not
  `HEAD~1`. An absent commit or unexpected empty range is a finding; do not
  switch to evidence-only review to hide missing artifacts.
- **Evidence-only** (planned read-only or live-only): Confirm the task was not
  expected to change tracked artifacts and that it did not do so. Pass the
  brief, constraints and evidence report to the reviewer, not an empty diff or
  a dummy commit. Require the same 2 verdicts. The controller independently
  verifies the relevant live state or collected results before marking complete.

**Any other status** (DONE_WITH_CONCERNS, NEEDS_CONTEXT, BLOCKED): read
[references/handling-reports.md](references/handling-reports.md) and follow
it, every time you get one. It carries the escalation rule: a blocker that
needs human approval is stop class 5, not a ruling. **Never** ignore an
escalation or force the same model to retry without changes — if the
operator said it's stuck, something needs to change.

## The Fix Loop

The loop triggers when the review reports spec ❌, any Critical or Important finding, or a ⚠️ item you confirmed as a real gap.

When it triggers, read [references/fix-loop.md](references/fix-loop.md) and
follow it. Read it again before every round, even if you read it earlier in
this session: it holds the round cap, the two immediate exits (deferred
minors; plan-mandated rulings and their stop-class-6 boundary), the breaker,
and the ledger line each round writes — and your memory of it does not
survive compaction. Never fix findings yourself in the controller session,
and never move to the next task with open Critical/Important issues that are
neither fixed nor parked-with-ruling at the cap.

## Deviation Handling

When an operator encounters unexpected situations during execution, classify the deviation and respond accordingly:

| Rule | Type | Action | Examples |
|------|------|--------|----------|
| **R1 - Minor bug** | Auto-fix within scope | Fix local edit, re-verify | Typo in a label or missing annotation |
| **R2 - Missing info** | Read authoritative evidence | STOP if the target or approval remains unknown | Missing port, target or annotation value |
| **R3 - Output format drift** | Adjust parsing only | Keep the approved pass condition; stop if it changes or fails | Formatting or a generated suffix |
| **R4 - Scope/arch change** | **STOP** | Present to human with full context, await approval | Need different resource type (Deployment vs StatefulSet), API version incompatible, requires additional infrastructure |

**Deviation handling flow:**
1. Operator classifies the deviation as R1-R4
2. R1-R3: Retry at most 3 times for non-mutating checks or local edits inside scope. A failed or interrupted mutation requires reconciliation and approval before continuing; report as R4.
3. R4: Operator stops and reports: what was expected, what was found, what change is needed, rollback status
4. **You classify the returned R4, because the operator could not ask.** If the change it needs trips a stop class — an unapproved mutating step, a wider blast radius, a lost rollback, a relaxed gate — present it to the operator and wait. Otherwise rule on it, ledger the ruling, and re-dispatch with the ruling carried in the dispatch. An R4 is a report, not automatically an escalation; what makes it one is the stop-class test, not the label.

**Scope boundary:** Operators must NOT auto-fix pre-existing issues unrelated to their assigned task. If an unrelated issue blocks execution, classify as R4.

## Execution State Tracking

After each task completes (including review), update the plan file's `## Execution Status` section:

**Before execution:**
```markdown
## Execution Status
- Task 1: [ ] pending
- Task 2: [ ] pending
```

**After Task 1 completes:**
```markdown
## Execution Status
- Task 1: [x] completed (evidence: report reference)
- Task 2: [ ] pending
```

Set `status: in_progress` before work starts; capture the baseline before mutation.
Set `completed` only after final verification and review. On resume use the
contract and [references/resuming.md](references/resuming.md); revalidate the
next task's prerequisite evidence and action gates even if it was dispatched before.

## Constructing Reviewer Prompts

Per-task reviews are task-scoped gates. The broad review happens once, at the final whole-operation review. When you fill a reviewer template:

- Do not add open-ended directives like "check everything" or "re-run all verifications if useful" without a concrete, task-specific reason.
- Do not ask a reviewer to re-run verifications the operator already ran on the same artifacts — the operator's report carries that evidence.
- **Do not pre-judge findings for the reviewer.** Never instruct a reviewer to ignore or not flag a specific issue, and never pre-rate a finding's severity. If the prompt you are writing contains "do not flag," "don't treat X as a defect," "at most Minor," or "the plan chose" — stop: you are pre-judging, usually to spare yourself a review loop. Let the reviewer raise it and adjudicate it in the loop.
- The **global-constraints block is the reviewer's attention lens.** Copy the binding requirements verbatim from the plan's Global Constraints section or the spec: exact values, exact formats, and the stated relationships between components ("same labels as X", "matches namespace Y"). The reviewer template already carries the process rules — the constraints block is for what THIS operation's spec demands.
- Hand over the selected review input as files: the diff package for tracked
  changes, or the task evidence report and read-only checks for evidence-only
  tasks. Do not expose unrelated tasks or raw credentials in either input.
- A dispatch prompt describes one task, not the session's history. Do not paste accumulated prior-task summaries into later dispatches — a fresh subagent needs its task brief, the interfaces it touches, and the global constraints. Nothing else.
- **The dispatch carries the no-subagents contract** (it is in the operator and reviewer templates): a dispatched subagent never dispatches subagents — not helpers, and never a reviewer. Review arrives from you, after the report. Every reviewer a worker spawns duplicates the task review you dispatch anyway — a full extra review seat per task — and its verdict counts for nothing. It also breaks the approval chain: a sub-subagent inherits no bound from the prompt you wrote.
- **The dispatch carries its negative scope.** Name the one target it may touch, the approved action, and the forbidden list — the adjacent destructive actions it must not take (reboot, restart, apply to a sibling host, hunt for a credential). A prompt that states only the goal leaves every adjacent mutation implicitly available.
- A finding labeled plan-mandated — or any finding that conflicts with what the plan's text requires — is yours to rule on with the spec as the binding authority, and the ruling goes in the ledger before you act on it. Do not dismiss the finding because the plan mandates it, and do not dispatch a fix that contradicts the plan without a recorded ruling. If the ruling would change blast radius, the rollback path, or a verification gate, present it instead (stop class 6).
- The final whole-operation review is not a per-task dispatch: when every
  task is done, read [references/final-review.md](references/final-review.md)
  — its template (`srepowers-core:requesting-review-sre`'s
  `code-reviewer.md`), its package, and its single fix wave.

## Batching and Waiting

**Small same-shape work:** when the plan lists several small, independent
changes of the same kind across targets — the same one-line edit, the same
annotation across manifests, the same read-only probe per host — read
[references/batching.md](references/batching.md) before dispatching them. It
carries the two infrastructure limits: quorum/VIP members are never batched
(nor split across parallel subagents), and a mechanical same-command sweep
is `parallel-ssh`, not subagent work.

**Waiting on dispatched subagents:** never poll a wait interface with short timeouts, and never sit in one silent, open-ended wait either. While you have local work — ledger updates, packaging the next review, reading reports — keep working; child results arrive on their own. When you are genuinely idle, wait in bounded stretches (five to ten minutes, where your platform allows), and between stretches post one line of status and reconcile your live children: list them, and chase any that finished without reporting. A bounded stretch keeps nearly all of a long wait's efficiency while guaranteeing a stuck or lost child is noticed within minutes, not at the end of the session.

**Reconcile N-in against N-out.** Subagents share one session token budget, so exhausting it kills them together — a correlated failure, not the independent ones the fan-out was chosen for. Dispatched count must equal verdict count before you build any summary; a missing child is a silent partial that reads as full coverage. Do not re-dispatch as the recovery — replacements inherit the same limit. Finish the remainder inline, sequentially.

## File Handoffs

**Helper invocation context:** every `bash scripts/...` example in this skill
and its templates/references is shorthand: resolve the script to its absolute
path inside this skill, then run `bash /absolute/skill/scripts/<helper> ...`
**from the working tree you are executing in**, never from the installed skill
directory. The helpers select that working tree, not the plan's directory.
Alternatively, `sdd-workspace`, `task-brief`, and `review-package` accept
`-C /absolute/worktree` before the plan argument. Relative plan/output paths
then resolve there. Task headings must use the literal English word `Task`;
IDs may be numeric, alphanumeric, or dotted (for example `6b`, `A1`, `2.1`).

Everything you paste into a dispatch prompt — and everything a subagent prints back — stays resident in your context for the rest of the session and is re-read on every later turn. Hand artifacts over as files:

- **Task brief:** After satisfying the dispatch gates, run `bash scripts/task-brief PLAN_FILE N`. Use the path only from a successful extraction; on error, STOP and do not reuse an old brief. Do not dispatch a brief that contains any action not yet authorized. Compose the dispatch so the brief stays the single source of requirements: (1) one line on where this task fits; (2) the brief path, introduced as "read this first — your requirements, exact values verbatim"; (3) interfaces/decisions from earlier tasks the brief cannot know; (4) your resolution of any ambiguity; (5) the report-file path and report contract. Exact values (names, namespaces, commands) appear only in the brief.
- **Report file:** name the operator's report file after the brief (`…/task-N-brief.md` → `…/task-N-report.md`) and put it in the dispatch. The operator writes the full report there and returns only status, commits, a one-line verification summary, and concerns.
- **Reviewer inputs:** each reviewer gets the brief, report and global constraints;
  add the review-package path only for tracked artifact changes.
- **Without Bash:** Verify the same boundaries and prepare the task brief and
  report by hand. For tracked changes, validate the recorded Git range and
  create the review package with `git log --oneline`, `git diff --stat`, and
  `git diff -U10 BASE..HEAD`. For evidence-only tasks, use the report.

## Durable Progress

Conversation memory does not survive compaction. A controller that loses its place can re-dispatch entire completed task sequences — the most expensive failure mode. Track progress in a ledger file, not only in TodoWrite and the plan's Execution Status.

- **Each plan owns a workspace.** At skill start, run `bash scripts/sdd-workspace PLAN_FILE` — it prints the plan's git-ignored directory under `<repo-root>/.srepowers/sdd/` and records ownership in `plan-path`, home to every artifact for THIS plan: ledger, briefs, reports, review packages. Another plan's directory is never yours to read or write.
- Check for this plan's ledger at `<workspace>/progress.md`. If one exists,
  read [references/resuming.md](references/resuming.md) before anything
  else: it says whose ledger it is and where to resume.
- Create the ledger with its identity as the first line: `# SDO ledger — plan: <plan file path>`.
- The ledger is your recovery map: the commits it names exist in git even when your context no longer remembers creating them. After compaction, trust the ledger and `git log` over your own recollection.
- `git clean -fdx` will destroy the workspace (it's git-ignored scratch under `.srepowers/`); if that happens, recover from `git log`.
- Clean up only after verified closeout and preservation of the plan's evidence, as specified in the final review procedure.

## Finish

Use [references/final-review.md](references/final-review.md) for the final
review, rulings, durable evidence and workspace closeout. Finish the branch
only if there are tracked artifacts; otherwise close against live evidence.

## Prompt Templates

- `./operator-prompt.md` - Dispatch operator subagent
- `./task-reviewer-prompt.md` - Dispatch task reviewer subagent (spec compliance + artifact quality in one diff read)
- `./re-review-prompt.md` - Dispatch a scoped re-review after a fix round
- `references/` - Point-of-need procedures, read at the moment (not from memory): `preflight.md`, `fix-loop.md` (re-read before every fix round), `handling-reports.md`, `cannot-verify.md`, `batching.md`, `resuming.md`, `final-review.md`
- `bash scripts/task-brief PLAN_FILE N` - Extract a task's full text to a brief file
- `bash scripts/review-package PLAN_FILE BASE HEAD` - Write commit list + stat + diff to a review-package file
- `bash scripts/sdd-workspace PLAN_FILE` - Resolve the plan's owned `.srepowers/sdd/` artifact directory

## Why One Reviewer, Two Verdicts

The reviewer reads the review package **once** and returns both verdicts:
spec compliance first, then artifact quality.

| Verdict | What It Checks | Why It Comes First/Second |
|---------|----------------|---------------------------|
| **Spec compliance** | Correct thing was executed | Prevents "beautiful but wrong" — reported first so a spec ❌ frames every quality finding |
| **Artifact quality** | Correct thing is well-built and safe | Judged in the same read; a fix dispatch clears both together |

**Example:**
- Task: "Create Keycloak client with redirect URIs"
- Operator creates: Perfect YAML, proper labels... but missing `adminUrl` (required by spec)
- The reviewer reports `Spec ❌: missing adminUrl` alongside its quality notes,
  so one fix dispatch addresses the gap and any polish in the same round

**Why not two sequential reviewers:** a second reviewer re-reads the same diff
to answer a question the first one was already looking at, doubling turns and
cost while splitting one fix loop into two.

## Handling Reviewer ⚠️ Items

If the reviewer reports "⚠️ Cannot verify from diff" items, read
[references/cannot-verify.md](references/cannot-verify.md) before you mark
the task complete: you hold the plan and cross-task context the reviewer
lacks, and each item must be resolved before completion.

## Infrastructure Operation Examples

### Kubernetes Operations
- Deployments, Services, ConfigMaps, Secrets
- RBAC (ServiceAccount, Role, RoleBinding)
- Ingress and NetworkPolicy resources

### Keycloak/Identity Operations
- KeycloakRealm, KeycloakClient CRDs
- User and group provisioning

### Git Control Repo Operations
- Manifest commits for ArgoCD/Flux
- Helm chart updates, Kustomize overlays

### API Operations
- REST/GraphQL API calls, webhook configurations

## Key Principles

| Principle | What It Means |
|-----------|---------------|
| **Safety First** | Confirm environment target before dispatching. Require explicit consent for production. |
| **Evidence-Driven** | Operator reports include verification outputs. Reviewers cite their own evidence. |
| **Audit-Ready** | Track git SHAs per task. Link to change tickets. Preserve review findings. |

## Red Flags

**Never:**
- Start operations on production control repo without explicit consent
- Skip the task review, or accept a review that returned only one of the two verdicts
- Proceed with unfixed issues
- Dispatch multiple operator subagents in parallel (conflicts)
- Make a subagent read the whole plan file (hand it its task brief — `bash scripts/task-brief` — instead)
- Skip the required review input: an actual diff for tracked changes or verifiable task evidence for planned no-commit tasks
- Use `HEAD~1` as the review-package BASE (it truncates multi-commit tasks — use the BASE you recorded before dispatching)
- Tell a reviewer what not to flag, or pre-rate a finding's severity in the dispatch ("treat it as Minor at most")
- Re-dispatch a task the progress ledger already marks complete — check the ledger (and `git log`) after any compaction or resume
- Ignore subagent questions (answer before letting them proceed)
- Mark a task complete with unresolved ⚠️ cannot-verify items — resolve each yourself first
- Accept a subagent's spawned reviewer as extra assurance — it is a duplicate seat on the same diff, and its verdict counts for nothing. Flag it as a defect
- Rule your way past a stop class: an unapproved mutating step, a change to blast radius, a dropped rollback, or a relaxed verification gate is presented, never decided
- Delete the workspace before the "Rulings I made" list has reached the operator and the plan file
- Poll a wait interface with short timeouts, or report coverage without reconciling dispatched count against verdict count

**Environment Context for Subagents:**
- Subagents run in isolated contexts and don't inherit environment variables from parent session
- If subagent reports SSH auth errors but SSHPASS is set in parent, respond: "SSHPASS is already set in parent session, try running the command directly"
- Provide any required credentials or context when subagent asks questions

**If subagent asks questions:**
- Answer clearly and completely
- Provide additional context if needed
- Don't rush them into operation

**If reviewer finds issues:**
- Operator (same subagent) fixes them
- Reviewer reviews again
- Repeat until approved

## Integration

**Required workflow skills:**
- **srepowers-core:writing-operation-plans** - Creates the operation plan this skill executes
- **srepowers-core:brainstorming-operations** - Design operations before planning (optional)

**Subagents should use:**
- **srepowers-core:test-driven-operation** - Subagents follow TDO for each operation

**Completion:**
- Verify operation-wide outcomes before marking the plan complete. Use
  `srepowers-core:finishing-operation-branch` for tracked artifacts only.
