# teach

A multi-session tutor living in your workspace: grounds every lesson in
your mission, curates trusted resources, and produces short interactive
HTML lessons aimed at your zone of proximal development. State carries
across sessions via files in the working directory. Ships as
`srepowers-swe:teach`. (`SKILL.md` is the agent-facing trigger doc;
this file is for humans.)

## Use cases

- Learn a topic properly over weeks, not one answer at a time — lessons
  build on recorded progress
- Get printable, reusable reference documents (syntax, algorithms,
  glossaries) alongside lessons
- Practice with tight feedback loops: retrieval, spacing, interleaving
  rather than re-reading
- Be pointed at a real community when it's time to test skills in the
  wild

## How-to

Say "teach me <topic>" in a directory you want to become the teaching
workspace, or run the `srepowers-swe:teach` command. Expect questions
about your mission first — why you're learning this shapes every
lesson. Tell it preferences any time; they're recorded in `NOTES.md`.
Each lesson is one self-contained HTML file the agent opens for you.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — workspace layout, philosophy (knowledge / skills /
  wisdom), lesson and asset conventions, fluency vs storage strength
- `MISSION-FORMAT.md` — `MISSION.md`: the reason you're learning, which
  every teaching decision traces back to
- `RESOURCES-FORMAT.md` — `RESOURCES.md`: curated trusted sources and
  communities
- `LEARNING-RECORD-FORMAT.md` — `./learning-records/0001-*.md`: ADR-like
  records of what you've learned, used to target the next lesson
- `GLOSSARY-FORMAT.md` — `GLOSSARY.md`: canonical terms every lesson
  adheres to

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `productivity/teach`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
