# grilling

Stress-test a plan, decision, or idea by being interviewed — one
question at a time, down every branch of the decision tree, until you
and the agent reach a shared understanding. Each question comes with
the agent's recommended answer. Ships as `srepowers-swe:grilling`.
(`SKILL.md` is the agent-facing trigger doc; this file is for humans.)

## Use cases

- Poke holes in a plan before committing to it
- Walk a design decision-by-decision with dependencies resolved in
  order, one at a time
- Force vague requirements into decisions — facts get looked up,
  decisions get put to you
- Get a recommendation with every question instead of open-ended
  prompts

## How-to

Ask directly: "grill me", "grill this plan", "grill this design",
"poke holes in my thinking" — or run the `srepowers-swe:grilling`
command. Questions arrive one at a time; nothing acts on the plan until
you confirm the shared understanding is reached.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — session rules: one question at a time, look up facts
  yourself, wait for each answer, no acting before confirmation

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `productivity/grilling`, rewired onto srepowers skill
names and doctrines. This version retains one-question-at-a-time dialogue; upstream's frontier-rounds variant is not adopted. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
