# ponytail-audit

Scan a whole repository for over-engineering and get a ranked list of
what to delete, simplify, or replace with stdlib/native equivalents —
biggest cut first. One-shot report; applies no fixes. Like
`ponytail-review` but repo-wide instead of diff-scoped. Ships as
`srepowers-swe:ponytail-audit`. (`SKILL.md` is the agent-facing trigger
doc; this file is for humans.)

## Use cases

- "What can I delete from this repo?" — dead code, dead flags, dead
  config, ranked by size of the cut
- Find hand-rolled reimplementations of things the stdlib or platform
  ships
- Spot single-implementation interfaces, one-product factories, and
  delegating wrappers before they calcify
- Get a net line/dependency reduction estimate for the whole tree

## How-to

Say "audit this codebase", "audit for over-engineering", "find bloat"
— or run the `srepowers-swe:ponytail-audit` command. Name a module or
pain point to bound the scan, or let it weight toward what changes
most. Vendored trees, generated code, and lockfiles are skipped. For
structural depth (seams, testability) use
`srepowers-swe:improve-codebase-architecture` instead — this one asks
whether a module should exist, not whether it's shaped well.

### Verify

Fixture: `evals/fixtures/ponytail-audit/fixture-repo-audit.yaml` — run
it via the `srepowers-core:skill-test-runner` skill.

## Reference

- `SKILL.md` — scan scoping, hunt list, output format, boundaries

| Tag | Means | Replacement |
|-----|-------|-------------|
| `delete:` | dead code, unused flexibility | nothing |
| `stdlib:` | hand-rolled what the stdlib ships | named function |
| `native:` | what the platform already does | named feature |
| `yagni:` | one-implementation abstraction, unset config | inline it |
| `shrink:` | same logic, fewer lines | shorter form |

---
Last Updated: 2026-09-14
