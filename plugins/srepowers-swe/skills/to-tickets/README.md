# to-tickets

Break a plan, spec, or conversation into tracer-bullet tickets —
vertical slices that each cut a complete, demoable path through every
layer — each declaring which tickets block it. Published to the
configured tracker: local markdown files, or native blocking links on
GitHub/GitLab/Linear. Ships as `srepowers-swe:to-tickets`. (`SKILL.md`
is the agent-facing trigger doc; this file is for humans.)

## Use cases

- Slice a spec into work a fresh agent session can finish one ticket at
  a time, in dependency order
- Keep every ticket green: a completed slice is demoable on its own
  before the next starts
- Sequence a wide refactor (rename a column, retype a shared symbol)
  as expand–contract instead of forcing it into one slice
- Review the breakdown before it lands: granularity, blocking edges,
  merges and splits — iterate until you approve

## How-to

Say "break this into tickets", optionally passing a spec path or issue
number — or run `srepowers-swe:to-tickets`. The agent drafts the slices,
quizzes you on the breakdown, then publishes (blockers first, with the
`ready-for-agent` label unless told otherwise). Run the tickets by
working the frontier: anything whose blockers are all done. Parent
issues are never closed or modified.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — vertical-slice rules, the expand–contract exception,
  quiz step, local-file and issue templates

| Published to | Blocking edges |
|--------------|----------------|
| Local files | "Blocked by" text in one numbered file per ticket (`.tickets/`-style dirs) |
| Real tracker | Native blocking/sub-issue links, falling back to body references |

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/to-tickets`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
