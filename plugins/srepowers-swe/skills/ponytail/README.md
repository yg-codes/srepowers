# ponytail

Forces the laziest code change that actually works, for the rest of the
session: YAGNI first, reuse what the codebase has, stdlib before custom
code, platform features before dependencies, one line before fifty.
Ships as `srepowers-swe:ponytail`. (`SKILL.md` is the agent-facing
trigger doc; this file is for humans.)

## Use cases

- Keep a coding session from over-building — the ladder is enforced on
  every response until you turn it off
- Get the minimal version of a feature, with what was skipped stated in
  one line
- Fix bugs at root cause: one guard where all callers route through
- Leave deliberate shortcuts self-documenting via `ponytail:` comments
  that `ponytail-debt` can later harvest

## How-to

Say "simplify this", "is this over-engineered", "what's the minimal
version" — or run `srepowers-swe:ponytail`. Once active it persists;
"stop ponytail" or "normal mode" reverts. Switch intensity mid-session:

```text
"ponytail lite"   → build as asked, name the lazier alternative
"ponytail ultra"  → deletion before addition, challenge the requirement
```

It never simplifies away validation at trust boundaries, security,
data-loss prevention, or what you explicitly asked for.
### Verify

Fixture: `evals/fixtures/ponytail/fixture-lru-cache.yaml` — run it via
the `srepowers-core:skill-test-runner` skill.

## Reference

- `SKILL.md` — the seven-rung ladder, rules, output format, "when NOT
  to be lazy", infrastructure caveat

| Level | Behaviour |
|-------|-----------|
| lite | Build what was asked; lazier alternative named in one line |
| full | Ladder enforced — default |
| ultra | YAGNI extremist; ship the one-liner, challenge the rest |

---
Last Updated: 2026-09-14
