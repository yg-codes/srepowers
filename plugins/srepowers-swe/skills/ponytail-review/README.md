# ponytail-review

Review a diff for over-engineering only: reinvented standard library,
unneeded dependencies, speculative abstractions, dead flexibility. One
line per finding — location, what to cut, what replaces it. The diff's
best outcome is getting shorter. Ships as
`srepowers-swe:ponytail-review`. (`SKILL.md` is the agent-facing
trigger doc; this file is for humans.)

## Use cases

- "What can we delete from this PR?" before approving it
- Catch a hand-rolled parser where a stdlib call would do, or a
  dependency imported for one function
- Get a net line count: `net: -N lines possible.`
- Complement a correctness review — this pass hunts complexity only and
  never issues a ship verdict

## How-to

Say "review for over-engineering", "is this over-engineered",
"simplify review" — or run the `srepowers-swe:ponytail-review` command
on the current diff. Findings are tagged, e.g.
`L12-38: stdlib: 27-line hand-rolled date parser. datetime.fromisoformat, 1 line.`
Bugs, security holes, and performance are out of scope — route those to
`srepowers-core:code-reviewer` or
`srepowers-domain:security-reviewer` (if the `srepowers-domain` plugin is installed). "stop ponytail-review" reverts.

### Verify

Fixture: `evals/fixtures/ponytail-review/fixture-diff-review.yaml` —
run it via the `srepowers-core:skill-test-runner` skill.

## Reference

- `SKILL.md` — finding format, worked examples, scoring, boundaries

| Tag | Means |
|-----|-------|
| `delete:` | dead code, speculative feature — replace with nothing |
| `stdlib:` | hand-rolled what the stdlib ships |
| `native:` | dependency/code doing what the platform already does |
| `yagni:` | abstraction with one implementation, config nobody sets |
| `shrink:` | same logic in fewer lines |

---
Last Updated: 2026-09-14
