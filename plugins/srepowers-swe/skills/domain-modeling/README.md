# domain-modeling

Build and sharpen the project's domain model as you design — challenge
terms against the glossary, pin down fuzzy language with edge-case
scenarios, and write `GLOSSARY.md` entries and ADRs the moment decisions
crystallise. Ships as `srepowers-swe:domain-modeling`. (`SKILL.md` is
the agent-facing trigger doc; this file is for humans.)

## Use cases

- Pin down what a term means when the conversation and the glossary
  disagree ("is that the Customer or the User?")
- Stress-test domain relationships with concrete scenarios before they
  harden into code
- Keep `GLOSSARY.md` current inline — terms captured as they resolve,
  not batched
- Record a decision as an ADR when it's hard to reverse, surprising
  without context, and the result of a real trade-off

## How-to

Ask for it while designing — "let's pin down this terminology",
"does the code agree with what I just said?", "should this be an ADR?"
— or run the `srepowers-swe:domain-modeling` command. It writes
`GLOSSARY.md` and `docs/adr/` lazily, creating each file only when
there's something real to put in it.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — the active discipline: challenge, sharpen, scenarios,
  code cross-reference, the three-part ADR test
- `GLOSSARY-FORMAT.md` — structure of `GLOSSARY.md`: glossary and
  nothing else, no implementation details
- `ADR-FORMAT.md` — ADR template and `docs/adr/` numbering
  (`0001-slug.md`, …)

Single vs multi-context: one root `GLOSSARY.md` fits most repos; a
`GLOSSARY-MAP.md` at the root means per-context files
(e.g. `src/ordering/GLOSSARY.md`).

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/domain-modeling`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
