# writing-operation-plans

Turn an approved design into an execution plan an operator with zero context
can follow: exact targets, commands, expected outputs, and recovery per task.
When the flow needs a diagram, draw it from the dependencies and STOP gates. Ships as `srepowers-core:writing-operation-plans`.
(`SKILL.md` is the agent-facing trigger doc; this file is for humans.)

## Use cases

- Plan a multi-environment rollout (module → sit → uat → prod) with approval gates before irreversible steps
- Map issue-tracker acceptance criteria to plan tasks in a requirements-traceability table
- Hand the same plan to subagents, a separate session, or a human without losing the cross-task contract (`Interfaces`: consumes/produces)
- Decide honestly whether a plan is needed at all — fast-path work should skip this skill

## How-to

After `srepowers-core:brainstorming-operations` produces a design, say —
"write the operation plan for this" — or invoke
`srepowers-core:writing-operation-plans`. Plans are saved to
`docs/plans/YYYY-MM-DD-<operation-name>.md`.

At the end you get an execution handoff: subagent-driven (this session),
separate session with checkpoints, or manual. Keep Plan → Task → Step; group
with an optional Phase label. Existing scalar-environment plans remain usable;
new plans declare exact task targets within the plan's environment scope.

### Verify

Run the offline structure and resume tests with
`python3 -B scripts/test_validate_plan.py` from this skill's directory. These
checks do not verify live state, operator approval, or agent behavior.

## Reference

| File | Purpose |
|------|---------|
| `SKILL.md` | Plan template, task anatomy, review and handoff |
| [`execution-contract.md`](execution-contract.md) | Scope, dependencies, approval, recovery and resume rules shared by both executors |
| [`plan-checker-prompt.md`](plan-checker-prompt.md) | Semantic review of plan quality and safety |
| `scripts/validate-plan.py` | Optional offline structure check and next-task diagnostics; does not authorize execution |

## Provenance

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT, © Jesse Vincent) `writing-plans`, recast from software development to
infrastructure operations. Deliberate divergences are recorded in
the `RELEASE-NOTES.md` sync sections.

---
Last Updated: 2026-09-14
