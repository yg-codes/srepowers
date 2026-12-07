---
name: sre-runbook
description: Use when creating or updating SRE runbooks for infrastructure operations, executing one and recording evidence, or resuming an interrupted run — procedures with exact commands, approval gates, recovery types and per-step results
---

# SRE Runbook Writer

**Announce at start:** "I'm using the sre-runbook skill to write the runbook."

## Overview

A runbook is a reusable, version-controlled procedure for one operation. It is
organized as **Runbook → optional Phase → Step**; every step carries the exact
command, the expected result, a failure branch and a result slot. The reusable
runbook starts with every result pending. Each execution writes its own
**execution record** — results never go into the reusable file.

The safety semantics are shared with the operation-plan
[execution contract](../writing-operation-plans/execution-contract.md): exact
target, environment scope, action-specific approval, recovery type, evidence
and resume. The document schema is not — a runbook has no tasks, dependency
graph or plan frontmatter.

## When to Use

- Documenting a server operation before or while performing it: restarts, configuration changes, deletions, diagnostics
- Executing a runbook and recording evidence, or resuming one that was interrupted
- Turning an incident procedure into a reusable one

Use `srepowers-core:writing-operation-plans` instead when several tasks must
be coordinated across hosts or environments; a plan task can then reference a
runbook (see the last section).

## Non-Interactive Commands

Every command must run unattended and fail instead of waiting for input:

| Instead of | Use |
|---|---|
| A sudo password prompt | `sudo -n` — fails when no credential is cached |
| An SSH password or host-key prompt | `ssh -o BatchMode=yes` with the host key already verified in `known_hosts` |
| A confirmation prompt | The tool's documented non-interactive mode (`--batch`, `--yes`) — or stop for a human |
| Interactive editors | `sed`, `awk`, or a prepared file copied into place |
| A pager | `--no-pager`, or output redirected to a file |

- **Non-interactive is not authorization.** These flags only make a command
  fail instead of prompting; they never grant permission to run it. Permission
  comes from the gates below.
- **Never `--force` to silence a prompt.** `--force` can disable a protective
  check, not just a question. A prompt with no safe non-interactive mode is a
  gate: stop for a human.
- **Never `StrictHostKeyChecking=no`.** Verify the host key out of band and
  keep the default; `BatchMode=yes` then refuses an unknown key instead of
  prompting.
- **Synchronous by default.** `sudo -n systemctl restart nginx` returns when
  the job completes, so its exit code means something. `--no-block` only
  queues the job: exit code 0 then means *submitted*, and a readiness check
  must follow. It is not a no-prompt flag.

## Hierarchy and Lifecycle

```text
Runbook
├── Phase 1: Pre-checks      optional grouping for longer procedures
│   ├── Step 1.1
│   └── Step 1.2
└── Phase 2: Execution
    └── Step 2.1
```

- **Step** is the unit of execution; **Phase** is optional. A short procedure
  lists `Step 1`, `Step 2` directly under Procedure.
- Number steps `X.Y` inside a phase, or flat `Step N`. Recovery steps may use a
  letter prefix (`Step R1`).
- Existing documents that say `Part` keep working: a `Part` is a `Phase`.

Default phases, where applicable, in this order:

| Phase | Holds | A failure here means |
|---|---|---|
| 1 Pre-checks | Target identity, current state, prerequisites, baseline | STOP — precondition not met |
| 2 Preparation | Recovery artifact with provenance, preview or dry-run | STOP — no recovery point or preview |
| 3 Execution | The approved change | STOP — run the Recovery Procedure |
| 4 Verification | Functional and technical success criteria | STOP — run the Recovery Procedure or investigate |
| 5 Post-checks | Adjacent systems, service health, evidence | Investigate; the change is not rolled back automatically |

These are defaults, not required headings. A read-only diagnostic has no
Execution phase, backup or recovery procedure. A dry-run or preview comes
**after** pre-checks (it is Preparation), never before them, and a preview
the tool does not offer is stated in prose, never invented. Steps that change
state live in the phase named `Execution`.

## Two Documents

| Document | `**Document:**` | Lives in | Results |
|---|---|---|---|
| Runbook | `runbook` | Version control | Every Result is `Pending — not yet executed`; every summary row is `pending` |
| Execution record | `execution record` | Filed with the change ticket | Actual observed values, timestamps, resolved target, approvals and evidence |

Write the runbook once. For each execution, copy it to a record, resolve the
target and fill in results as steps run. A runbook that carries results from
an earlier run is not a runbook — it is evidence for an operation that
already happened, and reusing it as a template turns old success into new
"evidence".

## Runbook Template

The authoritative layout. The structure check below enforces it.

````markdown
# [Operation] on [target]

**Document:** runbook
**Runbook ID / Version:** [ID] / [1.0]
**Owner:** [team]
**Environment / Target:** [local|sit|uat|prod|mgmt] / [exact host, account, cluster or path; a parameter when the runbook is reused]
**Risk Level / Blast Radius:** [low|medium|high] / [worst-case impact in one sentence]
**Recovery Type:** [read-only|reversible|recoverable|irreversible]

## Purpose and Applicability

[What this achieves and when it applies — including when it must not be used.]

## Prerequisites

- [Access, tools, credentials or records needed before Step 1]

## Global Constraints

- [Rules every step inherits: transport (`ssh -o BatchMode=yes`, `sudo -n`), naming, version pins, flags]

## Procedure

### Phase 1: Pre-checks

STOP: [access-gate label, when the target is prod or mgmt] — [identity and access checks to confirm].

#### Step 1.1: [Title]

[What this step establishes and why it comes first.]

**Command**
```bash
[exact, non-interactive command]
```

**Expected**: [exit code and the exact value, count or status string]

**Result**: Pending — not yet executed

### Phase 2: Preparation

#### Step 2.1: [Create or verify the recovery artifact; preview or dry-run]

**Command**
```bash
[exact command]
```

**Expected**: [what proves the artifact or preview is valid]

**Result**: Pending — not yet executed

### Phase 3: Execution

STOP: [action-gate label] — [checks to confirm] and approve [the exact action, including whether recovery is covered].

#### Step 3.1: [Title]

**Command**
```bash
[exact command]
```

**Expected**: [exit code and observable effect; what is deliberately not proven here]

**On Failure**: STOP. [What to inspect; whether a retry is allowed; which recovery step applies.]

**Result**: Pending — not yet executed

### Phase 4: Verification

#### Step 4.1: [Functional check on the client-facing path]

**Command**
```bash
[exact command]
```

**Expected**: [the pass value]

**On Failure**: STOP. [Branch.]

**Result**: Pending — not yet executed

## Recovery Procedure

[What can be recovered and from which artifact; `N/A (read-only)` for a read-only runbook.]

#### Step R1: [Restore …]

**Command**
```bash
[exact command]
```

**Expected**: [the value that proves recovery, including the service health check after it]

**On Failure**: STOP. [Escalation.]

**Result**: Pending — not yet executed

## Escalation

[Who to contact when a step fails, with the channel.]

## Notifications

[Who is told before, during and after.]

## Completion Summary

- Step 1.1: pending
- Step 2.1: pending
- Step 3.1: pending
- Step 4.1: pending
- Step R1: pending
````

An execution record adds `**Operator:**`, `**Started:**` and `**Outcome:**`.
Include `**Change Ticket:**` when applicable and `**Approval Evidence:**` for
attempted gated steps. Resolve `**Environment / Target:**` to one environment
and the exact target, without placeholders.

| `**Outcome:**` | Meaning | Requires |
|---|---|---|
| `in_progress` | Execution or reconciliation ongoing | No `**Ended:**` |
| `succeeded` | Intended outcome verified | Required action and verification steps `passed`; recovery `skipped`; no failed row |
| `recovered` | Forward operation failed; recovery verified | A failed forward step and passed recovery steps, including post-recovery verification |
| `aborted` | Intentionally terminated | Record why and retain any failed evidence |
| `failed` | Terminated unsuccessfully | At least one `failed` step; preserve failure evidence |

Every terminal outcome requires `**Ended:**`. Reconcile `unknown` effects
first and record a disposition for every unexecuted step; do not rewrite a
failed step as skipped. A skipped step must record why it did not run.

For success, all steps in the Verification phase must pass. If there is no
Verification phase, declare `**Success Check:** <step ID>` in the runbook
and carry it unchanged into the record. Name the step that independently
checks the intended result, not an identity check or other prerequisite.
For mutations, steps in the Execution phase must also pass. In a flat
mutating procedure put the success check last and require the preceding
steps to pass.

## Step Anatomy

Each step has one verifiable action and four fields, in this order — Command,
Expected, On Failure (where required), Result. A step without a Result line is
incomplete, including pre-checks:

- **Command** — exact and copy-pasteable, in a fenced block. A remote command
  goes through `ssh -o BatchMode=yes host '…'`; a longer script through
  `ssh -o BatchMode=yes host 'bash -s' <<'EOF' … EOF`.
- **Expected** — the exit code and the value that proves success: a status
  string, a count, a code. "Should work" is not an expectation.
- **On Failure** — required in the Execution and Verification phases: what to
  inspect, whether a retry is allowed, which recovery step applies. Pre-check
  and Preparation failures default to STOP.
- **Result** — `Pending — not yet executed` in the runbook. In a record: the
  observed value (`✅ …`), the deviation (`❌ …`), or `Not executed — <reason>`.

## Approval Gates

Approval is per target and per action. A general "go ahead", a ticket, a
prior run or a parsed document is not approval, and approval of one action
never covers another: apply is not reboot, restart or sibling-target
approval.

| Boundary | Required when | Marker goes |
|---|---|---|
| Production access, including live reads | Environment is `prod` or `mgmt` | Immediately before the first step |
| The action itself | Recovery Type is `recoverable` or `irreversible`, or the target is `prod`/`mgmt` and the runbook mutates | Inside `Phase 3: Execution`, immediately before its first step |
| Irreversible action | Always | Same marker; it also records the informed risk decision |

A marker is one line outside any code block:

```text
STOP: nginx-restart — confirm Steps 1.1 to 2.1 passed and approve restarting nginx on web01.example.com, restoring the pre-change copy if Step 4.1 fails.
```

- One label per gate (`[A-Za-z][A-Za-z0-9_-]*`, unique in the document), the
  checks to confirm, and the exact action to approve — including whether
  recovery is covered by the same approval.
- Obtain current approval for the exact target and action before crossing
  each gate. Do not put approval into the reusable runbook.
- In `**Approval Evidence:**`, record `<gate> <decision> <actor-id> <timestamp>`
  entries separated by semicolons. Use `approved`, `denied` or `revoked` and a
  timestamp with seconds and an offset, e.g.:

  ```text
  **Approval Evidence:** prod-access approved sre-lead 2026-06-01T10:01:00+09:00; nginx-restart approved sre-lead 2026-06-01T10:03:00+09:00
  ```

  Each gate has at most one unambiguous entry. Only `approved` satisfies the
  recorded-evidence check for an attempt. If decisions conflict, STOP and
  reconcile with the source; preserve the decision history there. Leave this
  field out if there are no decisions to record. It is not proof of current
  authorization, even when the structure checker accepts it.

| Excuse | Reality |
|---|---|
| "The ticket approved the change" | A ticket authorizes work; the gate confirms the exact target and action at execution time. |
| "It was approved earlier in this record" | Recorded evidence is history; each gated step needs a current decision when it is attempted. |
| "It is only a restart" | A restart is an action with its own blast radius; approval of the configuration change does not cover it. |
| "Pre-checks are read-only, no gate needed" | Production reads are production access; policy gates them the same way. |
| "The operator said continue" | "Continue" names neither a target nor an action; ask for the gate by label. |

**Red flags — STOP:** about to run a `prod`/`mgmt` step with no STOP marker
before it · a restart justified by "exit 0 last time" · filling a Result into
the reusable runbook · `--force` to get past a prompt.

## Recovery Types

State one type in the metadata; the Recovery Procedure must match it. Never
invent an undo for a restart, a deletion or anything else that has none.

| Recovery Type | Recovery Procedure contains |
|---|---|
| `read-only` | `N/A (read-only)`. No Execution phase, no backup, no undo. |
| `reversible` | The exact reachable undo and an independent check after it — for a restore: validate the restored file, then the service health check. Recovery steps may live under a `recovery`-named section outside the main phases. |
| `recoverable` | A tested restore or rebuild from a verified backup or source: where the artifact is, how it was verified, expected downtime and data loss, and an approval gate. |
| `irreversible` | What cannot be recovered, the remaining containment (usually "stop before Step X"), loss and downtime bounds, and the informed risk decision. If policy requires an undo and none exists, the action does not run. |

A recovery artifact counts only when it is **known-good and has provenance**:
taken before the change (or from a versioned source), with its checksum or
revision recorded, and validated before the change runs. A copy made after
the edit may hold the broken configuration; `cp -n` may keep a stale file
from an earlier change; "there is a backup somewhere" is not a recovery point.

## Fail-Closed Verification

A check that cannot run must say so; it must never read as a pass.

### Fail-Closed Log Check

Retrieval, matching and the verdict are separate. A pipeline such as
`journalctl … | grep -iE 'error|fail' | tail -5 || echo 'No errors found'`
reports `tail`'s exit code, so a failed retrieval prints "No errors found".

```bash
ssh -o BatchMode=yes web01.example.com 'bash -s' <<'EOF'
log=$(mktemp); trap 'rm -f "$log" "$log.hits"' EXIT
if ! sudo -n journalctl -u nginx --since '-10min' --no-pager >"$log"; then
  echo 'STOP: log retrieval failed - verification unavailable'; exit 2
fi
grep -iE 'error|fail|crit' "$log" >"$log.hits"; rc=$?
echo "retrieved $(wc -l <"$log") line(s), $(wc -l <"$log.hits") match(es)"
[ "$rc" -le 1 ] || { echo 'STOP: log scan failed - verification unavailable'; exit 2; }
[ -s "$log" ] || { echo 'STOP: no log lines - check the unit name and time range'; exit 2; }
if [ "$rc" -eq 0 ]; then tail -5 "$log.hits"; echo 'FAIL: errors matched - investigate'; exit 1; fi
echo 'PASS: no errors matched'
EOF
```

| Outcome | Exit | Verdict |
|---|---|---|
| Logs retrieved, nothing matched | 0 | PASS |
| Logs retrieved, errors matched | 1 | FAIL or investigate |
| Retrieval failed, or no lines at all | 2 | STOP — verification unavailable |

### Bounded Readiness Probe

Each request has its own network timeout and the loop a fixed attempt count,
so the step always ends with a verdict.

```bash
ssh -o BatchMode=yes web01.example.com 'bash -s' <<'EOF'
attempts=10; code=none
for ((i = 1; i <= attempts; i++)); do
  code=$(curl -sS -o /dev/null --max-time 3 -w '%{http_code}' http://localhost/healthz) || code=none
  [ "$code" = 200 ] && { echo "PASS: HTTP 200 on attempt $i"; exit 0; }
  sleep 2
done
echo "FAIL: no HTTP 200 in $attempts attempts (last: $code)"; exit 1
EOF
```

Worst case: 10 × (3 s + 2 s) = 50 s. State the bound in Expected.

### Other Rules

- `systemctl is-active` printing `active` is the supervisor's opinion; gate on
  the client-facing response.
- `grep -c` exits 1 on a zero count, and `cmd | tail` hides `cmd`'s exit
  code. Capture to a file, check the retrieval exit code, then inspect the
  file.
- Count structured entries, not display lines. `aws --output text` can wrap
  several tab-separated values onto one line, so `wc -l` is not an object
  count: get JSON (`--output json`) and count the parsed entries with a
  parser that fails closed — a parse failure, a shape error or a count
  mismatch must exit non-zero, never fall through to a final `echo`.
- Verify identity and destructive scope in ONE execution context. The
  profile that resolves to the approved account on your workstation is not
  proven to resolve to it on another host: caller identity, inventory and
  deletion run on the same host, the account is re-verified immediately
  before destructive steps, and owner-pinning flags (`--expected-bucket-owner`)
  are used where the API supports them.
- Print the denominator — how many lines or items were examined. "0 problems"
  out of 0 examined is not a result.

## Execution Records

One status row per step under `## Completion Summary`, in step order:

```text
- Step 1.1: pending
- Step 3.1: passed (evidence: exit code 0 at 10:03 JST)
- Step 4.2: failed (evidence: sudo: a password is required; exit code 2)
- Step 5.1: blocked (reason: waiting for Step 4.2)
- Step R1: skipped (reason: Step 4.1 passed)
- Step 3.2: unknown (reason: SSH session dropped before the exit code was seen)
```

| Status | Meaning | Row carries |
|---|---|---|
| `pending` | Not executed yet | Nothing; the step's Result stays pending |
| `passed` | Executed; the observed value matched Expected | `evidence:` the observed value |
| `failed` | Executed; the value did not match, including a non-zero exit | `evidence:` the observed value |
| `blocked` | Not executed; a gate or an earlier step stopped it | `reason:` |
| `skipped` | Not executed by decision; not applicable | `reason:` |
| `unknown` | Attempted or interrupted; the outcome was not observed | `reason:` — reconcile before any retry |

A record is closed only with a terminal `**Outcome:**`. Steps after a
failure are `blocked`, not `pending`; before closeout, reconcile every
`unknown` row and record a disposition (`skipped` with its reason, or `failed`)
for each step that never ran.

After a failure the record also says what happens next: the cause to resolve,
which step may then be re-run (read-only checks only), and what must not be
re-run or loosened — no repeated mutation, no relaxed threshold, pattern or
time window. The record stays `in_progress`, with no `**Ended:**`, until the
outcome is decided. Put it in a `## Next action` section after the
Completion Summary.

## Resume

- An interrupted mutation is `unknown`, never replayed. Read live state first
  — identity, service state and its start time, readiness, logs — and close
  the step as `passed` with exactly that evidence, or leave it `unknown` and
  STOP for the operator. Re-running a restart to "finish" it is a new action
  under the old approval.
- Forward steps and recovery steps are decided differently. Which steps are
  recovery is structural: steps under the Recovery Procedure section. A
  forward pre-check whose title mentions recovery is a forward step, and a
  recovery step never runs because it is the next pending line: on a healthy
  run it is closed as `skipped`; after a failed forward step it runs only on
  the approved recovery decision, named by the STOP.
- Re-verify the resolved target and environment. Recorded `**Approval
  Evidence:**` is audit history, not current authorization: before any gated
  step is attempted or re-attempted, obtain and record a current decision for
  that exact gate. A missing gate or unreconciled state means STOP, and a
  passed, failed or unknown step behind a gate needs an `approved` entry as
  evidence that its attempt was authorized.
- Read-only checks may be re-run; mutations may not.
- Reconciliation is written into the record itself — the step's Result and
  its status row carry the evidence — not into a separate report.
- `validate-runbook.py RECORD --next` lists the next candidate step and the
  STOPs still owed (unknown, failed or blocked steps; every gate on a pending
  step needs a current decision, whatever the record already holds; a pending
  recovery step that needs a decision). A closed record reports its outcome
  and selects nothing. Exit 3 means STOP; exit 0 grants no permission.

## Structure Check

```bash
python3 /absolute/path/to/sre-runbook/scripts/validate-runbook.py RUNBOOK.md [--next]
```

The helper is read-only and needs only Python 3. It checks metadata,
hierarchy, the fields of every step, gate placement, recovery consistency and
status rows. HTML comments are invisible structure: a STOP gate inside
`<!-- … -->` does not exist, and an unclosed comment is rejected. Exit 1
names the defect; fix it before executing. Exit 0 means
the structure is valid, not that the commands are right or approval exists —
review those yourself. Documents without `**Document:**` are legacy: only
their step fields are checked (`--strict` rejects them). If the tooling is
unavailable, perform the same checks by reading the document; if you cannot
resolve the structure, STOP.

## Referencing a Runbook from an Operation Plan

A plan task may point at a runbook instead of restating it:

```text
**Runbook:** runbooks/pve-node-upgrade.md
**Runbook Revision:** 3f2c9e1
**Runbook Scope:** Phases 1–4 for one node
```

All three fields go together; the revision is the commit that holds the
runbook. The controller resolves the runbook at that revision, keeps the
task's target and approved action scope, and still enforces the task's own
STOP gate before dispatching — the reference does not widen what was
approved.

## Anti-Patterns

| Anti-pattern | Why it fails | Do instead |
|---|---|---|
| `--force` or `--yes` to avoid a prompt | May disable a protective check | Documented non-interactive mode, or STOP |
| `--no-block` described as non-interactive | It queues the job; exit 0 is not readiness | Synchronous command, or `--no-block` plus a readiness probe |
| `journalctl … \| grep … \| tail \|\| echo 'No errors found'` | Reports the last command's status | Fail-closed log check |
| A step's verification exit code is ignored before an unconditional `echo` | A failed query can print a success message | Capture, check the exit status, then interpret the output |
| Deleting against the current contents of a path | Unreviewed objects created or changed after approval are deleted too | Bind deletion to the approved target and digest; drift is a STOP |
| An unbounded `curl` in a retry loop | The step can hang | `--max-time` plus a fixed attempt count |
| `cp -n file file.bak` after the edit as the recovery point | May hold the broken config or a stale copy | Verified pre-change artifact with provenance |
| Results filled into the reusable runbook | Old success masquerades as new evidence | Execution record per run |
| A dry-run phase numbered before pre-checks | Previews come after the baseline | Preparation phase |
| Re-running an interrupted restart | New action under an old approval | Reconcile from live state |
| An invented rollback for an irreversible action | False safety | State the loss and the informed decision |

## Output

Save the runbook as `<slug>-runbook.md` where the user asks, or under
`docs/runbooks/`. Save each execution record beside it as
`<slug>-runbook.<date>-<ticket>.md`. A runbook or record file contains only
the document: it begins with the title and ends with the last section — notes
to the operator go in the reply, never before or inside the file. Run the
structure check before handing either over and report its result.
