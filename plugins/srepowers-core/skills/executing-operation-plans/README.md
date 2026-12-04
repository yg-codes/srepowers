# executing-operation-plans

Execute a written infrastructure operation plan in a separate session:
in batches, with verification after each batch and a human approval
checkpoint between batches. Follow the shared
[execution contract](../writing-operation-plans/execution-contract.md) at
every gated action, including when resuming an interrupted plan. Ships as
`srepowers-core:executing-operation-plans`. (`SKILL.md` is the
agent-facing trigger doc; this file is for humans.)

## Use cases

- Long-running, multi-environment operations needing review between batches
- High-risk changes that require explicit approval checkpoints
- Resuming by reconciling task IDs and evidence against current state
- sit → uat → prod promotion with an explicit prod confirmation gate

## How-to

Say "execute this plan" or "continue the operation" — or invoke the
`srepowers-core:executing-operation-plans` skill on a plan produced by
`srepowers-core:writing-operation-plans`. Flow: isolated worktree
(`srepowers-core:using-git-worktrees-sre`) → critical review of the plan →
pre-execution safety check → batches of ~3 tasks run with
`srepowers-core:test-driven-operation` → batch verification → checkpoint
report. A generic "continue" is not approval for a gated action. Close out
with final verification, then use `srepowers-core:finishing-operation-branch`
when there are branch artifacts.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo: run a two-task plan and confirm it checks the worktree,
verifies each batch, and pauses for approval before the next one.

## Reference

| Rule | Deviation type | Action |
|------|----------------|--------|
| R1 | Minor bug | auto-fix, re-verify, continue (3 retries max) |
| R2 | Missing info | Check authoritative evidence; stop if unresolved |
| R3 | Output format drift | Adjust parsing, not the approved pass condition |
| R4 | Scope, uncertain state or gate change | STOP and present the decision to the operator |

`SKILL.md` holds the batch/checkpoint process. The execution contract owns
promotion, recovery and resume rules.

## Provenance

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT, © Jesse Vincent) `executing-plans`, recast from software development to
infrastructure operations. Deliberate divergences are recorded in
the `RELEASE-NOTES.md` sync sections.

---
Last Updated: 2026-09-14
