# codebase-design

Design deep modules — a lot of behaviour behind a small interface,
placed at a clean seam, testable through that interface. A shared
vocabulary and working principles for module-level design decisions.
Ships as `srepowers-swe:codebase-design`. (`SKILL.md` is the
agent-facing trigger doc; this file is for humans.)

## Use cases

- Decide where a seam goes and what a module's interface should look
  like before writing code
- Judge whether a module is deep or shallow — the deletion test
- Make a module testable through its interface: accept dependencies,
  return results, keep the surface small
- Give other skills (notably `improve-codebase-architecture`) the exact
  vocabulary: module, interface, depth, seam, adapter, leverage,
  locality

## How-to

Ask for it when design is on the table — "is this module deep?",
"where should this seam go?", "how should this interface be shaped?" —
or run the `srepowers-swe:codebase-design` command. It applies to any
scale: function, class, package, or tier-spanning slice.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — glossary, deep-vs-shallow, design principles, rejected
  framings (depth as line ratio, "interface" as the keyword, "boundary")
- `DEEPENING.md` — deepening a cluster of shallow modules given its
  dependencies: dependency categories, seam discipline,
  replace-don't-layer testing
- `DESIGN-IT-TWICE.md` — parallel sub-agent pattern to draft several
  radically different interfaces, then compare on depth, locality, and
  seam placement

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/codebase-design`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
