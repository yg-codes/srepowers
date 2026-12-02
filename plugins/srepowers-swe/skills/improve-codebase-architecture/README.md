# improve-codebase-architecture

Surface architectural friction in a codebase as deepening
opportunities — refactors that turn shallow modules into deep ones —
presented in a visual HTML report, then explore whichever candidate you
pick in a grilling loop. Ships as
`srepowers-swe:improve-codebase-architecture`. (`SKILL.md` is the
agent-facing trigger doc; this file is for humans.)

## Use cases

- Find where the codebase fights change: shallow modules, leaky seams,
  logic that can't be tested through its interface
- Get before/after visualisations of each proposed deepening, ranked
  by recommendation strength
- Weight the scan toward hot spots — the code that keeps changing
- Have the picked candidate walked to a design: constraints, seam
  shape, what tests survive

## How-to

Ask to "find deepening opportunities" or "review the architecture", or
run the `srepowers-swe:improve-codebase-architecture` command. The
report is written to the OS temp directory and opened in your browser —
nothing lands in the repo. You then choose a candidate; no interfaces
are proposed before that. Pairs with `srepowers-swe:project-onboarding`
for the domain glossary it reads first.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — explore → HTML report → grilling loop, and what the
  loop updates (`GLOSSARY.md`, ADRs) as decisions crystallise
- `HTML-REPORT.md` — the self-contained, offline HTML scaffold: inline
  CSS + hand-built SVG diagrams, candidate cards, before/after diagram patterns

| Recommendation strength | Meaning |
|-------------------------|---------|
| `Strong` | Tackle first |
| `Worth exploring` | Reasonable candidate |
| `Speculative` | Uncertain payoff |

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/improve-codebase-architecture`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
