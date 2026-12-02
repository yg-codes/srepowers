---
name: ponytail-audit
description: Use when auditing a whole repository for over-engineering — "audit this codebase", "audit for over-engineering", "what can I delete from this repo", "find bloat". Like ponytail-review but repo-wide instead of diff-scoped — a ranked list of what to delete, simplify, or replace with stdlib/native equivalents. One-shot report; applies no fixes.
license: MIT
---

# Ponytail Audit

[[ponytail-review]], repo-wide. Scan the whole tree instead of a diff. Rank
findings biggest cut first.

> **Attribution:** adapted from a community skill family (MIT). See
> [Provenance](#provenance).

**Announce at start:** "I'm using the ponytail-audit skill — repo-wide
over-engineering scan."

## Scope before you scan

A whole-tree scan that reports everything reports nothing useful. Bound it
first:

- If the user named a direction — a module, a subsystem, a pain point — take it.
- Otherwise weight toward what changes: `git log --oneline` over a good stretch
  surfaces the hot spots, and dead flexibility in code nobody touches costs
  less than the same in code edited weekly.
- Skip vendored trees, generated code, and lockfiles. A finding in
  `node_modules` is not a finding.

## Tags

Same vocabulary as [[ponytail-review]]:

| Tag | Means | Replacement |
|-----|-------|-------------|
| `delete:` | dead code, unused flexibility, speculative feature | nothing |
| `stdlib:` | hand-rolled thing the standard library ships | name the function |
| `native:` | dependency or code doing what the platform already does | name the feature |
| `reuse:` | equivalent helper, util, or pattern already in this repo | name the path |
| `yagni:` | abstraction with one implementation, config nobody sets, layer with one caller | inline it |
| `shrink:` | same logic, fewer lines | show the shorter form |
| `merge:` | near-copies that must change together | keep one, name the path |
| `split:` | one function or class doing several unrelated jobs | split by job — never by line count, and never into helpers that exist only to shorten |

## Hunt

Dependencies the stdlib or platform already ships, single-implementation
interfaces, factories with one product, wrappers that only delegate, files
exporting one thing, dead flags and config, hand-rolled code the platform
already ships (a helper reinventing a builtin), helpers duplicating an
equivalent that already lives in this repo.

**Before emitting `delete:`, grep the whole tree for the symbol** — including
tests, fixtures, and string or dynamic references. "Dead" code that a test,
a fixture, or a dynamic lookup still names is not dead; a `delete:` finding
that survives this check is one you can act on without re-verifying.

**Check before you report.** Every finding needs a concrete confirmation: the
named replacement exists in this project's language or platform version, the
`reuse:` path does the same thing including edge cases, the "unused" flag
really has no setter anywhere. A shortcut marked with a `ponytail:` comment
that names its ceiling is a decision, not a finding — unless the load the
code runs at crosses it. Find the expected load in the repo (README, deploy
config, entry points) and judge ceilings against it; **say which load you
assumed.** No style taste, no "consider", no vague worries.

## Output

One line per finding, numbered and ranked by estimated line saving, biggest
first:

`<N>. <tag> <what to cut>. <replacement>. <saving: N lines>. [path]`

State the estimated saving on every finding, and make it cover the whole swap,
not just the require: when a `native:` finding replaces hand-rolled code with
the platform feature, the saving is the lines that replacement removes, not
the dependency line alone. The footer total is the sum of these savings, so
each one has to be checkable against the file.

Number findings `1.`, `2.`, … across the whole report, so the user can say
"fix 2 and 5".

State what you scanned. A ranked list with no denominator reads as complete
coverage when it may have been one subtree — say which paths were in scope and
which were skipped.

Add a `Not checked:` line when something in scope mattered and you could not
check it — a module you could not resolve, a dependency you could not inspect.
Notes like these go before the footer, never after it.

The footer `net: -<N> lines, -<M> deps possible.` is the **last line** —
nothing follows it. Nothing to cut:
`Lean already — no complexity findings.` Do not say "Ship": this pass never
examined correctness, security, or performance, so it cannot clear a release.

## Boundaries

**Scope: over-engineering and complexity only.** Correctness bugs, security
holes, and performance are explicitly out of scope — route them to
`srepowers-core:code-reviewer` or `srepowers-domain:security-reviewer` (if the `srepowers-domain` plugin is installed).

Lists findings; applies nothing. One-shot.

For structural depth rather than deletion —  module seams, testability,
interface shape — use `srepowers-swe:improve-codebase-architecture` instead.
That one asks whether a module is *shallow*; this one asks whether it should
exist.

Related: [[ponytail]], [[ponytail-review]], [[ponytail-debt]].

## Provenance

Adapted from the [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)
skill family (MIT, © DietrichGebert), locally adapted for SREPowers. The
upstream notice ships in the plugin's `THIRD_PARTY_NOTICES.md`.
