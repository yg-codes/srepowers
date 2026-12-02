# to-questionnaire

Turn a decision you can't answer alone into a questionnaire: a Markdown
document you hand to the person who holds the missing knowledge — a
vendor, a service owner, a change approver — to fill in async or work
through in a meeting. Ships as `srepowers-swe:to-questionnaire`.
(`SKILL.md` is the agent-facing trigger doc; this file is for humans.)

## Use cases

- Pull CCB or change-approval inputs out of the person who owns them
- Ask a vendor exactly what their portal/API can and can't do
- Get ownership and blast-radius answers before planning a cutover
- Get one clean written pass instead of a week of fragmented pings —
  questions are ordered most-important-first because async may allow
  only one round

## How-to

Say "write a questionnaire for X" or run
`srepowers-swe:to-questionnaire`. The agent grills you about the send —
who it goes to and what you need back — never the subject matter. Two
exchanges, then it writes `to-questionnaire-<slug>.md` in the current
directory: purpose, context, how-to-answer notes, themed questions with
answer stubs, and a closing catch-all.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — the two interview steps, document structure, and the
  full questionnaire template (one idea per question, `_why this
  matters_` where a question could be misread)

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `productivity/to-questionnaire`, rewired onto srepowers skill
names and doctrines. Upstream reference rewires are recorded in
`RELEASE-NOTES.md`.

---
Last Updated: 2026-09-14
