---
name: ponytail-review
description: Use when reviewing a diff for over-engineering only — "review for over-engineering", "what can we delete", "is this over-engineered", "simplify review". Finds reinvented standard library, unneeded dependencies, speculative abstractions, and dead flexibility, one line per finding. Complements correctness-focused review; this one hunts complexity only.
license: MIT
---

# Ponytail Review

Review diffs for unnecessary complexity. One line per finding: location, what
to cut, what replaces it. The diff's best outcome is getting shorter.

> **Attribution:** adapted from a community skill family (MIT). See
> [Provenance](#provenance).

**Announce at start:** "I'm using the ponytail-review skill — over-engineering
only."

## Format

`<N>. L<line>: <tag> <what>. <replacement>.` — or `<N>. <file>:L<line>: ...`
for multi-file diffs. Number findings `1.`, `2.`, … across the whole report,
so the user can say "fix 2 and 5".

| Tag | Means | Replacement |
|-----|-------|-------------|
| `delete:` | dead code, unused flexibility, speculative feature | nothing |
| `stdlib:` | hand-rolled thing the standard library ships | name the function |
| `native:` | dependency or code doing what the platform already does | name the feature |
| `reuse:` | equivalent helper, util, or pattern already in this repo | name the path |
| `yagni:` | abstraction with one implementation, config nobody sets, layer with one caller | inline it |
| `shrink:` | same logic, fewer lines | show the shorter form |
| `merge:` | near-copies that must change together | keep one, name the path |
| `split:` | one function doing several unrelated jobs | split by job — never by line count, and never into helpers that exist only to shorten |

## Examples

❌ "This EmailValidator class might be more complex than necessary — have you
considered whether all these validation rules are needed at this stage?"

✅ `1. L12-38: stdlib: 27-line hand-rolled date parser. datetime.fromisoformat, 1 line.`

✅ `2. L4: native: moment.js imported for one format call. Intl.DateTimeFormat, 0 deps.`

✅ `3. L18-29: reuse: slugify helper duplicates src/lib/slug.ts slugify. Delete it, import the existing one.`

✅ `4. repo.py:L88: yagni: AbstractRepository with one implementation. Inline it until a second one exists.`

✅ `5. L52-71: delete: retry wrapper around an idempotent local call. Nothing replaces it.`

✅ `6. L30-44: shrink: manual loop builds dict. dict(zip(keys, values)), 1 line.`

The failure mode the examples guard against is hedged prose. A finding that
does not name the replacement is an opinion, not a review line.

## Check before you report

- Read the diff, then the code it touches — callers of every changed function.
A change can hide complexity it does not touch: when a signature, return
value, or behavior changes, grep every caller before calling the old shape
"unused".
- Every finding needs a concrete confirmation, not a vibe: for `reuse:`, the
named path exists and does the same thing including edge cases; for `stdlib:`
and `native:`, the named function or feature exists in this project's
language and platform version; for `delete:`, a whole-tree grep (tests,
fixtures, string and dynamic references) comes up empty.
- A shortcut marked with a `ponytail:` comment that names its ceiling is a
decision, not a finding — unless the load the code actually runs at already
crosses that ceiling. Find the expected load in the repo (README, deploy
config) and say which load you assumed.
- No style taste, no "consider", no vague worries. Name the cut and its
replacement, or say nothing.

## Scoring

End with the only metric that matters: `net: -<N> lines possible.`

If there is nothing to cut, say `Lean already — no complexity findings.` and
stop.

Add a `Not checked:` line when something in scope mattered and you could not
check it (a caller you could not resolve, a dependency you could not inspect).
Scope honesty is part of the report, not an apology.

**Do not say "Ship."** This pass never looked at correctness, security, or
performance, so it has no basis for a ship verdict — and a reader who sees one
from a review that only counted lines will take it as broader clearance than it
is. Release readiness is `srepowers-core:code-reviewer`'s call, after its own
pass.

## Boundaries

**Scope: over-engineering and complexity only.** Correctness bugs, security
holes, and performance are explicitly out of scope — route them to
`srepowers-core:code-reviewer` or `srepowers-domain:security-reviewer` (if the
`srepowers-domain` plugin is installed), not
this pass. Reporting a bug here instead of there is how it gets lost.

A single smoke test or `assert`-based self-check is the ponytail minimum, not
bloat — never flag it for deletion. The same applies to an operational script's
dry-run, rollback, or verification step: those are the operation, not
scaffolding.

Lists findings; applies nothing. "stop ponytail-review" / "normal mode" reverts
to verbose review style.

Related: [[ponytail]] for authoring, [[ponytail-audit]] for a whole repo,
[[ponytail-debt]] for the deferral ledger.

## Provenance

Adapted from the [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)
skill family (MIT, © DietrichGebert), locally adapted for SREPowers. The
upstream notice ships in the plugin's `THIRD_PARTY_NOTICES.md`.
