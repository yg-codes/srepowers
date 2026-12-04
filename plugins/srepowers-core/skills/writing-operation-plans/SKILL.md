---
name: writing-operation-plans
description: Use when you have a design for a multi-step infrastructure operation, before executing
license: MIT
---

# Writing Infrastructure Operation Plans

## Overview

Write comprehensive infrastructure operation plans assuming the operator has zero context for your infrastructure and limited SRE experience. Document everything they need: exact commands, verification, rollback steps. Give them the whole plan as bite-sized tasks.

**Announce at start:** "I'm using the writing-operation-plans skill to create the infrastructure operation plan."

**Context:** This should be run after brainstorming-operations has created a design.

**Do not use for fast-path work:** If the task is low-risk, read-only, or a single-file/local-only change with exact local validation, skip this skill and go straight to `test-driven-operation` or the relevant domain skill.

**Save plans to:** `docs/plans/YYYY-MM-DD-<operation-name>.md`

## Plan Document Format

Read the [execution contract](execution-contract.md) for scope, task metadata,
approval, recovery and resume. Use version 2 for new plans; existing scalar
plans keep their format. Use the structure below, including explicit task targets.

````markdown
---
# Plan Frontmatter (machine-parseable, used by execution skills)
schema_version: 2
ticket: "[TICKET-ID or empty]"  # Issue tracker ID (e.g., OPS-1234, PROJ-456)
ticket_url: "[URL or empty]"    # Full tracker URL
spec: "[path to the design doc this plan implements, or empty]"
risk_level: "[low|medium|high]"
risk_rationale: "[Why this risk level]"
environment: "sit"              # Or environments: [sit, uat, prod]; never both
rollback_plan: "[Operation-wide undo, recovery or containment strategy]"
stakeholders: "[Who to inform before/during/after]"
tasks_count: 2                  # Count runnable task headings
status: "pending"               # pending | in_progress | completed | rolled_back
---

# [Operation Name] Execution Plan

> **For Claude:** REQUIRED SUB-SKILL: Use srepowers-core:subagent-driven-operation to implement this plan task-by-task.

**Goal:** [One sentence describing what this achieves]
**Spec:** [path to the design doc this plan implements — the plan argues from the design, so the design travels with it; executors read both]
**Risk Level:** [Low/Medium/High] — [rationale]
**Rollback Plan:** [Brief undo, recovery or containment strategy]
**Stakeholder Notification:** [Who to inform before/during/after]

---

## Global Constraints

[Operation-wide requirements every task implicitly inherits — environment
prefix, version floors, naming/label conventions, namespace rules, tool-flag
standards (e.g. `--environment` not `--env`), branch/merge order — one line
each, with exact values copied verbatim from the spec or ticket. Each task's
requirements implicitly include this section; the executor and every reviewer
treat it as binding.]

---

## Prerequisites

- Tools required (kubectl version, API access, etc.)
- Information to gather first (current pod counts, existing configs)
- Access requirements (cluster access, API keys, SSH access)

## Requirements Traceability

<!-- Map issue tracker acceptance criteria to plan tasks -->
| Requirement | Task(s) | Status |
|-------------|---------|--------|
| [Acceptance criterion 1] | Task N | pending |
| [Acceptance criterion 2] | Task N, Task M | pending |

## Review Focus

<!-- List up to five likely failure modes, unsafe assumptions, or adjacent-system
     impacts implied by the design but not yet exercised by a task's verification.
     Name the owning task and exact verification added for each. An empty table
     means you checked and found none, not that you skipped the review. -->
| Failure mode or assumption | Owning task | Verification added |
|----------------------------|-------------|--------------------|
| [What could fail or be wrongly assumed] | Task N | `[exact command]` |

## Execution Order

<!-- ASCII diagram of how tasks sequence: what runs in parallel, what is gated,
     where the STOP-for-approval points and irreversible steps fall. See the
     "Execution Order Diagram" section of the skill for what to depict. -->
```
[ASCII flow: parallel groups in boxes, sequential steps with ▼, STOP gates as ◆,
 environment/irreversible boundaries as ║ ║ hard-gate boxes]
```

## Tasks

## Execution Status

<!-- Auto-updated during execution. Used for resume after interruption. -->
- Task 1: [ ] pending
- Task 2: [ ] pending
````

## Output Contract

Every plan must make these sections obvious and complete:

- **Pre-checks** — prerequisites, current-state capture, and target confirmation
- **Execution Order** — a diagram when the plan has parallel work, gates, multiple environments, or irreversible steps
- **Execution** — one independently verifiable objective per task, one unambiguous action per step
- **Verification** — exact RED or baseline and GREEN checks for changes; exact observation and expected result for read-only tasks
- **Review Focus** — up to five implied failure modes or assumptions, each closed by verification in its owning task
- **Recovery** — exact undo/restore, containment, or read-only N/A as applicable, per task and for the operation overall
- **Risk** — declared environment scope, exact task targets, blast radius, and rationale for risk level

### Frontmatter Rules

| Field | Required | Notes |
|-------|----------|-------|
| `schema_version` | **Yes** for new plans | `2`; unversioned or `1` is legacy |
| `ticket` | No | Issue tracker ticket ID (Jira, ClickUp, Linear, etc.) |
| `ticket_url` | No | Full URL for subagent access |
| `spec` | No | Reachable approved design if one exists; executors read it |
| `risk_level` | **Yes** | Must be `low`, `medium`, or `high` |
| `risk_rationale` | **Yes** | One sentence justifying the risk level |
| `environment` / `environments` | **Exactly one** | One label or a list of allowed labels; task targets must stay in scope |
| `rollback_plan` | **Yes** | Operation-wide undo, recovery or containment; `N/A (read-only)` if nothing mutates |
| `stakeholders` | No | Who to notify |
| `tasks_count` | **Yes** | Must match actual number of tasks |
| `status` | **Yes** | Updated during execution |

### Requirements Traceability Rules

- When a ticket exists in the issue tracker, extract acceptance criteria and map each to one or more plan tasks
- Every acceptance criterion MUST map to at least one task
- If a criterion cannot be mapped, add a task for it or explicitly flag it as out-of-scope
- Status column updated during execution: `pending` → `done` | `skipped` | `failed`

### Review Focus Rules

- Examine the design, risk analysis, and task interfaces for failure modes,
  unsafe assumptions, or adjacent-system impacts that no task verifies yet
- List the five most consequential gaps at most; the limit is presentation-only,
  not permission to discard additional gaps
- Assign each item to the task that owns the affected resource and add an exact
  verification command to that task
- An empty Review Focus section means the check was performed and found no gaps

## Execution Order Diagram

When needed, put an **ASCII diagram of the execution order** before Tasks.
Draw it from task order, `Depends On`, and the named gates. It is a view of those
controls, not an additional source of prerequisites or approvals.

**Depict these (only those that apply):**

| Element | Render as | Meaning |
|---------|-----------|---------|
| Parallel group | tasks boxed together | order among them is free (e.g. independent file edits on one branch) |
| Sequential step | `▼` between nodes | B cannot start until A completes |
| STOP-for-approval gate | `◆` | operator approval required before proceeding (e.g. before a prod noop/apply) |
| Environment / irreversibility boundary | double-line box `║ ║` | enter only when verified prerequisites and exact action approvals hold |
| Phase label | a header line inside/above a group | groups tasks by stage (module → SIT → UAT → PROD) |

**Skip the diagram** for a strictly linear plan of a few tasks with no parallelism, no gates, and no boundary crossings — a flat numbered list already shows the order. Add it whenever the plan has parallel work, approval gates, multiple environments, or an irreversible step.

**Keep it in sync:** every node in the diagram must correspond to a real task; update the diagram when tasks are added, removed, or renumbered. End with a short legend defining the symbols used.

**Example** (`environments: [sit, uat, prod]`; each task depends on the preceding task):

```text
Task 1: Verify SIT artifact
  ▼  ◆ uat-apply
Task 2: Apply and verify the same artifact in UAT
  ▼  ◆ prod-apply (fresh UAT evidence and explicit PROD approval)
Task 3: Apply and verify the same artifact in PROD

Legend: ▼ prerequisite   ◆ STOP for approval
```

## Task Structure

Aim for short, independently verifiable tasks; 2–5 minutes is a heuristic,
not a limit on safe execution or bounded waits. Apply TDO to changes. A read-only
task verifies the observation instead of inventing RED, a mutation, or undo.

````markdown
### Task 2: [One verifiable objective]

**Goal:** [One sentence]
**Environment:** sit
**Target:** [Exact cluster/host/account and resource, or repo/ref]
**Phase:** [Optional group by outcome]
**Depends On:** 1
**Approval Gate:** [Checkpoint label if required]
**Recovery Type:** reversible
**Files/Resources:** Create/Modify `exact/resource/name.yaml`, Namespace: `namespace-name`
**Verification:** `[exact verification command]`
**Expected (Before):** `[exact failure output OR baseline output before the change]`
**Expected (GREEN):** `[exact success output]`
**Rollback:** `[exact rollback command]`
**Side Effects Check:** `[command to verify adjacent systems]`
**Interfaces:**
- Consumes: [what this task uses from earlier tasks — exact resource names, output values, file paths produced upstream]
- Produces: [what later tasks rely on — exact names/values a downstream task must reuse verbatim]

**Step 1: Run the RED check or capture the baseline**

Run: `[exact check]`
Expected: [specific failure for absent target, or known baseline]

**Step 2: Preview on the resolved target**

Run: `[exact preview]`
Expected: [specific diff, no other changes]

STOP: [gate label, when required] — [checks and exact action to approve]

**Step 3: Apply the minimal change**

Run: `[exact command with explicit target and pinned inputs]`

**Step 4: Verify GREEN**

Run: `[exact verification]`
Expected: [target state]

**Step 5: Check adjacent resources**

Run: `[exact side-effect check]`
Expected: [relevant baseline still holds]

**Step 6: Record evidence**

Record the checks and results. If this task changes tracked artifacts, include
explicit staging and commit as separate steps and cite the commit here.
````

### Task Header Fields (Required)

Use these header fields in version 2 tasks. Omit optional fields that do not apply:

| Field | Required | Purpose |
|-------|----------|---------|
| **Goal** | **Yes** | One-sentence objective |
| **Environment**, **Target** | **Yes** | One in-scope environment and exact target(s) |
| **Phase** | No | Label for a logical group; no effect on execution order |
| **Depends On** | When a task relies on earlier work | Comma-separated earlier task IDs |
| **Approval Gate** | When required by the contract or policy | Label of a STOP checkpoint before the gated action |
| **Recovery Type** | **Yes** | `read-only`, `reversible`, `recoverable`, or `irreversible` |
| **Files/Resources** | **Yes** | Exact paths and namespaces |
| **Verification** | **Yes** | Exact command to verify the change or observation |
| **Expected (Before)** | For changes | Expected RED failure if meaningful, otherwise the baseline |
| **Expected (GREEN)** | For changes | Expected output after the change |
| **Expected Observation** | For read-only tasks | Expected observation or validation result |
| **Rollback** | **Yes** | Undo, restore/rebuild, containment and loss bounds, or `N/A (read-only)` |
| **Side Effects Check** | For changes | Command to verify adjacent systems unaffected |
| **Interfaces** | When tasks share state | Consumes/Produces — exact names and values crossing task boundaries |
| **Runbook**, **Runbook Revision**, **Runbook Scope** | When the task executes a reusable runbook | Path, the commit SHA that holds it, and the phases or steps this task covers — all three together |

Because subagent-driven-operation hands each operator only its own task brief, the **Interfaces** block is the contract across task boundaries: it is how an isolated subagent learns the exact resource names and values that neighboring tasks produce or expect. Omit it only when tasks are fully independent.

## Key Principles

| Principle | What It Means |
|-----------|---------------|
| **Exact commands** | No "check the pods" → `kubectl get pods -n namespace` |
| **Complete YAML** | No "add labels" → full YAML with all fields |
| **Expected outputs** | Show what success looks like for every command |
| **Recovery per task** | Document the applicable recovery path and verify its preconditions; never invent rollback |
| **Pre-mutation safety gate** | Preview when available, regardless of recovery type. Where no preview exists, disclose the expected effect, independently capture relevant state, and obtain the required approval |
| **Irreversible last** | Order tasks so all reversible prep and the state-capture safety gate complete *before* any irreversible step; place a STOP gate immediately before the first irreversible task |
| **Command correctness** | Every command must run as written in the target env: correct tool flags, no fragile text parsing, no assumed-but-unverified binaries/paths |
| **Side-effect check** | Verify adjacent systems weren't affected |
| **TDO discipline** | Define verification/baseline → Verify RED or capture baseline → Preview/safety gate → GREEN → Verify GREEN → Side effects → Record evidence |
| **Template-first** | If an existing plan template exists in the project, populate it rather than generating a new structure |
| **Unambiguous, not complete** | A step is done when the operator can execute exactly one reasonable action. Pin the decisions the operator cannot make alone — which hosts, which commands, which order, which rollback — not a transcript. Pasted command output and keystroke-by-keystroke narration of a procedure the exact commands already determine is bloat; rollback, state-capture, and STOP-gate content is never the part to trim |

## Template-First Planning

Before generating a plan from the standard format above, check whether the project already has a plan template:

1. **Search for existing templates** in `docs/plans/`, looking for files named `*-template.md` or `*-template*.md`
2. **If a template exists:** Populate it with the operation's specific values rather than creating a new structure. Templates encode domain-specific safety gates, conditional sections, and lessons learned that the generic format doesn't cover.
3. **If no template exists:** Use the standard format in this skill.

Existing templates are authoritative for their domain — they may include sections (replication pre-sync, quorum gates, pool conditionals) that are essential for that specific operation type.

## Planning Anti-Patterns

Never:

- Write a mutating task without an approved undo, recovery or containment path allowed by policy
- Use placeholders like "check the pods" instead of exact commands
- Mix multiple risky changes into one task
- Omit environment or blast-radius context
- Create a full plan for a trivial fast-path task just to satisfy process
- Schedule an irreversible step before its safety and approval gates, or claim a dry-run exists without checking the actual command
- Reference a binary or path without confirming it exists in the target environment, or parse tool output with fragile commands like `tail -1`
- Write a plan that reads like a session transcript — pasted tool output, keystroke narration, procedure bodies where the exact commands already determine them — instead of the decisions, commands, and safety gates the operator needs

## Final Verification Section

After all tasks:

```markdown
## Final Verification

After completing all tasks, run these commands to verify overall success:

1. [Verification command 1]
2. [Verification command 2]
3. [Smoke test command]

Expected outputs:
- [Expected output 1]
- [Expected output 2]

If any verification fails:
- Stop and reconcile actual state; follow the approved recovery or containment procedure
- Use the defined post-recovery checks to verify the result
```

## Plan Quality Gate

Use [plan-checker-prompt.md](plan-checker-prompt.md) for semantic review; it
owns the check dimensions. First check plan structure using the validator or
manual checks in the [execution contract](execution-contract.md). Fix structural
errors before dispatching the checker. Neither check grants approval.

**Author self-check (do this BEFORE dispatching the checker — don't burn an iteration on self-catchable defects):**
- Every binary and path referenced is confirmed to exist in the target environment (state it in the plan's Prerequisites)
- No command depends on fragile text parsing of tool output
- Every gated action has its STOP and relevant freshness, preview and recovery checks before it
- Every Review Focus item names an owning task and a verification added to it
- The plan is proportionate to the change it describes: decisions, exact commands, and safety content dominate; pasted output and narration are cut (a plan several times longer than its spec or ticket is a transcript — but never trim rollback, state-capture, or STOP-gate content to reach a length)

**Checker workflow:**
1. Dispatch the plan-checker with the template, the [execution contract](execution-contract.md), the plan and current **Environment Facts** (exact target mapping and tool versions/locations), not the session history.
2. If issues found: fix the plan, re-run checker (max 2 iterations)
3. If still issues after 2 iterations: surface to human for review
4. If passes: proceed to execution handoff

## Execution Handoff

After saving and checking the plan, link it for the operator to read. If they
already supplied an execution method, ask them to review the plan and confirm it
captures their intent; wait for that review, then preserve the selected method.
Otherwise, ask them to review the plan, confirm it captures their intent, and
choose an execution method. Do not implement before this plan-stage approval.

**When no execution method has already been supplied:**

**"Plan complete and saved to `docs/plans/<filename>.md`. Please review the plan and confirm it captures your intent. Three execution options:**

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Separate session** - Open new session with executing-operation-plans, batch execution with human checkpoints — good for high-risk or multi-environment operations

**3. Manual execution** - You execute each task manually following the plan

**Does the plan capture what you want, and which approach should we use?"**

**When an execution method has already been supplied:**

**"Plan complete and saved to `docs/plans/<filename>.md`. Please review the plan. Does it capture what you want?"**

**If Subagent-Driven chosen:**
- **REQUIRED SUB-SKILL:** Use srepowers-core:subagent-driven-operation
- Stay in this session
- Fresh subagent per task + one task reviewer returning spec and quality verdicts

**If Separate session chosen:**
- Guide user to open new session in git worktree
- **REQUIRED SUB-SKILL:** New session uses srepowers-core:executing-operation-plans
