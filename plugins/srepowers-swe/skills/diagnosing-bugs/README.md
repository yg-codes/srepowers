# diagnosing-bugs

A discipline for hard bugs and performance regressions: build a **tight
feedback loop first** (one command that goes red on *this* bug — failing
test, curl script, replay, harness, bisect runner), reproduce and minimise,
generate **3–5 ranked falsifiable hypotheses** before testing any,
instrument one variable at a time with tagged logs, fix with a regression
test at a **correct seam**, then clean up every trace.

- **Use when** the user says "diagnose"/"debug this", or reports something
  broken/throwing/failing/slow that resists a first glance — the
  intermittent flake, the regression between two known-good states.
- **The core rule:** no red-capable command, no hypothesising. Jumping
  straight to a theory is the exact failure this skill prevents.
- **Ports** `scripts/hitl-loop.template.sh` — the last-resort structured
  loop when only a human can click: the agent runs the script, the user
  follows prompts, captured values come back as `KEY=VALUE`.

## How to invoke

- Claude Code: `/srepowers:diagnosing-bugs` or ask for a diagnosis.
- Codex / mirror installs: the `diagnosing-bugs` skill via `.agents/skills/`.

## Verify

Fixture: `evals/fixtures/diagnosing-bugs/fixture-flaky-checkout.yaml`
(lint: `python3 plugins/srepowers-core/skills/fixture-lint/scripts/fixture_lint.py evals/fixtures/diagnosing-bugs/fixture-flaky-checkout.yaml`).

## Provenance

- **Ported from** mattpocock/skills `engineering/diagnosing-bugs` (v1.3.1,
  `6fd9479`; the skill itself dates to `221ffca`, 2026-05-31, and had no
  recorded disposition in earlier syncs — this port closes that gap).
- **Rewired:** the no-correct-seam finding points at
  `srepowers-swe:improve-codebase-architecture`, and cleanup hands off to
  `srepowers-swe:retro` (upstream routes both from its router; here they are
  in-skill). The `GLOSSARY.md`/ADR reading convention matches the one
  adopted repo-wide in 5.24.0.
- **Ops counterpart:** `srepowers-core:systematic-troubleshooting` owns
  *incident* debugging (outages, infrastructure root cause); this skill owns
  hard bugs in code.
