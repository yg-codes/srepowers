# prototype

Build throwaway code that answers one design question — then throw it
away, keeping only the answer. Two shapes: a tiny interactive terminal
app to feel out logic or a state model, or several radically different
UI variations on one route, switchable in the browser. Ships as
`srepowers-swe:prototype`. (`SKILL.md` is the agent-facing trigger doc;
this file is for humans.)

## Use cases

- "Does this state machine feel right?" — drive it by hand through the
  edge cases that are hard to reason about on paper
- "What should this page look like?" — flip between real variants in
  the browser instead of imagining three vague mockups
- Check a data model or API shape before committing to it
- Keep main clean: the validated decision folds into real code; the
  prototype itself is committed to a throwaway branch for reference

## How-to

Ask to "prototype this", "let me play with this state model", or
"show me some UI options" — or run the `srepowers-swe:prototype`
command. Rules the agent follows: one command to run, no persistence
by default, no polish, full state surfaced after every action, clearly
marked as throwaway. If the question is ambiguous the agent defaults
logic-vs-UI by the surrounding code and says so.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — branch picking, rules common to both, capture-on-done
  workflow
- `LOGIC.md` — logic branch: interactive terminal app pushing a state
  model through real cases
- `UI.md` — UI branch: multiple variants on a single route, switchable
  via search param and a floating bottom bar

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/prototype`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
