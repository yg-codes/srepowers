# ponytail-debt

Harvest every `ponytail:` comment in the codebase into one ledger, so a
deliberate shortcut can't quietly become permanent. Each row shows what
was simplified, its stated ceiling, and the trigger to revisit. One-shot
report; changes nothing unless asked to write the ledger. Ships as
`srepowers-swe:ponytail-debt`. (`SKILL.md` is the agent-facing trigger
doc; this file is for humans.)

## Use cases

- List the shortcuts `ponytail` left behind and what each is waiting on
- Find markers with no upgrade trigger — the ones that silently rot
- Persist a snapshot to a file (e.g. `PONYTAIL-DEBT.md`) on request
- Attach owners to rows via git blame

## How-to

Say "ponytail debt", "what did we mark to do later", "list the
shortcuts", "ponytail ledger" — or run the `srepowers-swe:ponytail-debt`
command. It greps for `(#|//|--) ponytail:` markers, so prose that
merely mentions the convention stays out of the ledger. The scan says
so explicitly when the repo was searched and had no markers — a failed
search never reads as a clean bill of health.

### Verify

Fixture: `evals/fixtures/ponytail-debt/fixture-marker-ledger.yaml` —
run it via the `srepowers-core:skill-test-runner` skill.

## Reference

- `SKILL.md` — the scan command (with the `rg` exit-code gotcha),
  ledger row format, `no-trigger` flag, boundaries

| Output | Meaning |
|--------|---------|
| `<file>:<line>, … ceiling: … upgrade: …` | one ledger row per marker |
| `no-trigger` tag | marker names no upgrade path — rot risk |
| `No ponytail: debt. Clean ledger.` | searched, genuinely nothing |

---
Last Updated: 2026-09-14
