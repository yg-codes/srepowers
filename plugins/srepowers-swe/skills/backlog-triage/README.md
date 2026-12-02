# backlog-triage

Move tracker issues (and external PRs, when configured) through a small
state machine of triage roles — backlog sorting, not incident response.
Ships as `srepowers-swe:backlog-triage`. (`SKILL.md` is the agent-facing
trigger doc; this file is for humans.)

## Use cases

- Review a busy issue queue: unlabeled items, in-progress triage, and
  `needs-info` tickets with fresh reporter replies, oldest first
- Take one issue or PR through triage — verify the claim against the
  codebase, get a recommendation, then apply the outcome
- Promote a fleshed-out issue to `ready-for-agent` with a durable
  agent brief; record rejected requests in `.out-of-scope/`.

## How-to

Run `srepowers-swe:project-onboarding` first if the issue tracker and
label vocabulary aren't configured for the repo. Then just ask:

```text
"Show me anything that needs my attention"
"Let's look at #42"
"Move #42 to ready-for-agent"
```

A quick override ("move #42 to ready-for-agent") applies the role
directly without grilling; a full triage verifies the claim first.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — triage flow, role/state transitions, needs-info template
- `AGENT-BRIEF.md` — how to write durable agent briefs (behavioral
  contracts, acceptance criteria), with good and bad examples
- `OUT-OF-SCOPE.md` — the `.out-of-scope/` knowledge base: file format,
  when to write it, how triage dedups against prior rejections

| Role type | Values |
|-----------|--------|
| Category | `bug`, `enhancement` |
| State | `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix` |

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/triage`, rewired onto srepowers skill
names and doctrines. Renamed from upstream `triage` to stake out the issue-backlog sense against incident triage. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
