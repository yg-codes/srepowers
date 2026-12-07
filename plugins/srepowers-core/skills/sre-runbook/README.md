# sre-runbook

Write executable SRE runbooks for infrastructure operations and keep the
evidence of each run separate from the reusable procedure. Every step carries
**Command / Expected / On Failure / Result**, steps sit under optional phases
(pre-checks → preparation → execution → verification → post-checks), and the
skill shares its safety semantics — exact target, environment scope,
action-specific approval, recovery type, evidence, resume — with the
operation-plan [execution contract](../writing-operation-plans/execution-contract.md)
without adopting its plan schema. Ships as `srepowers-core:sre-runbook`.
(`SKILL.md` is the agent-facing trigger doc; this file is for humans.)

## Use cases

- Document a server operation before or while performing it — restarts, config changes, deletions, read-only diagnostics
- Execute a runbook as an **execution record**: one status row per step (`pending`, `passed`, `failed`, `blocked`, `skipped`, `unknown`) with evidence, closed by an explicit `**Outcome:**` (`in_progress`, `succeeded`, `recovered`, `aborted`, `failed`)
- Resume an interrupted run by reconciling live state instead of replaying a mutation
- Reference a reusable runbook from an operation-plan task at a pinned revision

## How-to

Say "write a runbook for this operation" or "document this procedure" — the
skill triggers automatically. Invoke directly as `srepowers-core:sre-runbook`.
A step looks like:

```markdown
#### Step 3.1: Restart nginx

**Command**
```bash
ssh -o BatchMode=yes web01.example.com 'sudo -n systemctl restart nginx'
```

**Expected**: Exit code 0. Readiness is not proven here; Step 4.1 verifies it.

**On Failure**: STOP. Do not retry. Inspect `systemctl status nginx`, then run the Recovery Procedure.

**Result**: Pending — not yet executed
```

Before a gated step, one line names the approval boundary:

```text
STOP: nginx-restart — confirm Steps 1.1 to 2.1 passed and approve restarting nginx on web01.example.com.
```

### Verify

Fixtures under `evals/fixtures/sre-runbook/` — run them with the
`srepowers-core:skill-test-runner` skill. Each declares a `structure_check`
against `scripts/validate-runbook.py`, so the golden and any real output are
held to the per-step contract, not to single keywords:

| Fixture | Scenario |
|---|---|
| `fixture-restart-service.yaml` | production restart with a verified recovery artifact and two gates |
| `fixture-verification-unavailable.yaml` | a verification step that could not run is `failed`, never "no errors found" |
| `fixture-resume-interrupted.yaml` | a restart interrupted mid-command is reconciled from live state, not replayed |
| `fixture-irreversible-delete.yaml` | irreversible removal of one lab file, bound to an approved digest, with an informed risk decision and no fabricated undo |
| `fixture-read-only-diagnostic.yaml` | read-only diagnosis: no Execution phase, no invented backup or rollback |

Offline suites: `python3 -B scripts/test_validate_runbook.py` (the contract
checker, including every fixture golden) and `python3 -B
scripts/test_skill_examples.py` (the skill's own step examples, the
fail-closed log and readiness commands against stubs, and the irreversible
fixture's exact commands in a throwaway directory: matching scope, drift,
dangling link and failed checksum retrieval).

## Reference

| Item | Purpose |
|------|---------|
| `scripts/validate-runbook.py` | Read-only structure check: metadata, hierarchy, per-step fields, gate placement (HTML-comment gates do not count), recovery consistency, `**Success Check:**`/Verification resolution, structured `**Approval Evidence:**`, Outcome invariants, status rows. `--next` lists the next candidate forward step, recovery decisions and the STOPs owed; `--strict` rejects legacy documents |
| `scripts/test_validate_runbook.py` | Offline contract tests, positive and negative — hidden-comment gates, recovery selection on resume, Outcome closeout, approval evidence, current-authorization diagnostics |
| `scripts/test_skill_examples.py` | The documented commands, run against stubs: retrieval failure → STOP, matches → FAIL, clean → PASS; bounded probe |
| `SKILL.md` | Template, step anatomy, gate matrix, recovery types, Outcome table, fail-closed patterns, status vocabulary, resume rules, plan reference |

Exit codes of the checker: `0` structure valid (grants no permission), `1`
invalid, `3` `--next` found STOPs to satisfy.

- Legacy documents with `Part` headings and filled-in results remain
  readable; only their step fields are checked unless `--strict` is given.
- The checker is advisory: a valid structure proves neither that a command is
  right nor that an action is authorized now. Recorded `**Approval Evidence:**`
  is audit history; every gated step still needs a current decision when it
  is attempted.

---
Last Updated: 2026-12-05
