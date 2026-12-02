# project-onboarding

Scaffold the per-repo configuration the other `srepowers-swe` skills
assume: which issue tracker to use, the triage label vocabulary, and
where the domain docs (`GLOSSARY.md`, ADRs) live. Prompt-driven: the
agent explores the repo, proposes defaults section by section, shows
you a draft, then writes. Ships as
`srepowers-swe:project-onboarding`. (`SKILL.md` is the agent-facing
trigger doc; this file is for humans.)

## Use cases

- Set up a new repo so `to-tickets`, `to-spec`, `backlog-triage`, and
  friends know where issues live
- Map the five canonical triage roles to your tracker's actual label
  strings
- Declare single-context vs multi-context domain layout
- Add an `## Agent skills` block to `CLAUDE.md`/`AGENTS.md` without
  creating duplicates

## How-to

Say "onboard this project" or run `srepowers-swe:project-onboarding`.
The agent infers GitHub/GitLab from `git remote -v`, offers local
markdown for remoteless repos, and skips sections that don't apply
(triage labels when `backlog-triage` isn't installed; multi-context
without monorepo signals). You approve a draft before anything is
written. Only re-run to switch trackers or restart from scratch — the
`docs/agents/*.md` files are editable by hand.

### Verify

No fixture — verify by invoking the skill on a representative task in a
scratch repo.

## Reference

- `SKILL.md` — explore → present → confirm → write process, section
  questions, the `## Agent skills` block
- `issue-tracker-github.md` / `issue-tracker-gitlab.md` /
  `issue-tracker-local.md` — seed templates for the chosen tracker
  (`gh` / `glab` / `.tickets/` conventions)
- `triage-labels.md` — seed role→label mapping table
- `domain.md` — seed rules for how skills read `GLOSSARY.md` and ADRs

## Provenance

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © Matt Pocock) `engineering/setup-matt-pocock-skills`, rewired onto srepowers skill names. Upstream notices ship in the plugin's `THIRD_PARTY_NOTICES.md`.

---
Last Updated: 2026-09-14
