# wayfinder

Plan a chunk of work too big for one agent session: chart it as a
shared map of decision tickets on the issue tracker, then work the map
one ticket at a time until the route to the destination is clear.
Planning by default — tickets resolve decisions, not deliverables.
Ships as `srepowers-swe:wayfinder`. (`SKILL.md` is the agent-facing
trigger doc; this file is for humans.)

## Use cases

- Find the way through a foggy effort — the destination is set first,
  then only sharp questions become tickets; dimmer ones wait in "Not
  yet specified" fog until the frontier reaches them
- Let several agent sessions (or teammates) work the frontier in
  parallel, claiming tickets by assignment
- Keep an audit trail: every closed ticket posts a resolution comment
  and is indexed in the map's Decisions so far
- Run research tickets as parallel subagents right at charting time

## How-to

Say "chart a map for <idea>" with a loose idea, or "work the map"
with a map URL or number. Charting is one session; working the map
resolves at most one ticket per session (research excepted). Requires
the tracker configured via `srepowers-swe:project-onboarding`; without
one it defaults to local markdown.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — charting and working modes, map body, fog of war vs
  out-of-scope, refer-by-name rule

| Ticket type | Mode | Resolves by |
|-------------|------|-------------|
| `wayfinder:research` | AFK | subagent reading docs/APIs/knowledge bases |
| `wayfinder:prototype` | HITL | a cheap artifact you react to |
| `wayfinder:grilling` | HITL | one-question-at-a-time conversation (default) |
| `wayfinder:task` | either | manual work that unblocks a decision |

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/wayfinder`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
