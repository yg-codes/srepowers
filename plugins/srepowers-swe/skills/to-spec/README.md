# to-spec

Turn the current conversation into a spec (PRD) and publish it to the
project's configured issue tracker — no interview, just synthesis of
what you've already discussed. Ships as `srepowers-swe:to-spec`.
(`SKILL.md` is the agent-facing trigger doc; this file is for humans.)

## Use cases

- Capture a feature discussion as a durable spec before it evaporates
- Publish with the `ready-for-agent` label so an agent can pick it up
  without further triage
- Record implementation and testing decisions — seams, modules, what
  makes a good test here — without brittle file paths
- Carry a validated prototype snippet into the spec when it encodes a
  decision more precisely than prose

## How-to

Say "turn this into a spec" or run `srepowers-swe:to-spec` after a
conversation that settled the design. The agent checks the testing
seams with you, then publishes to the tracker configured by
`srepowers-swe:project-onboarding`. The template is fixed: Problem
Statement, Solution, an extensive numbered list of User Stories,
Implementation Decisions, Testing Decisions, Out of Scope, Further
Notes.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — process (explore → seams → publish) and the full spec
  template

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/to-spec`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
