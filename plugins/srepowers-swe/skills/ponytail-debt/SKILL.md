---
name: ponytail-debt
description: Use when collecting the deliberate shortcuts ponytail left behind into a debt ledger — "ponytail debt", "what did ponytail defer", "list the shortcuts", "ponytail ledger", "what did we mark to do later". Harvests every `ponytail:` comment in the codebase so a deferral cannot quietly become permanent. One-shot report; changes nothing unless asked to write the ledger.
license: MIT
---

# Ponytail Debt

Every deliberate [[ponytail]] shortcut is marked with a `ponytail:` comment
naming its ceiling and upgrade path. This collects them into one ledger so a
deferral cannot quietly become permanent.

> **Attribution:** adapted from a community skill family (MIT). See
> [Provenance](#provenance).

**Announce at start:** "I'm using the ponytail-debt skill — harvesting
`ponytail:` markers."

## Scan

Grep the repo for comment markers — line comments (`#`, `//`, `--`) and
block comments (`/* … */`) — skipping vendored and build output:

```bash
rg -n '(#|//|--|/\*) ?ponytail:' .; rc=$?
case $rc in
  0) ;;                                            # matches found
  1) echo "No ponytail: debt. Clean ledger." ;;     # searched, found nothing
  *) echo "SEARCH FAILED (rg rc=$rc) — this is NOT a clean ledger"; exit "$rc" ;;
esac
```

Each hit is one ledger row. Requiring a comment prefix keeps prose that merely
mentions the convention out of the ledger; the `/*` arm catches C-family
block-comment markers (`/* ponytail: single-shot retry, no backoff */`) that
the line-comment-only pattern silently dropped.

**Skip hits that are not a deferral** — a note about a keyboard shortcut, a
mention of the convention in docs, a string in a test fixture that asserts on
the marker itself. A ledger row must name a ceiling or a limit; a hit that
does not is prose.

**Custom marker words:** if the user names their own marker ("ponytail-debt
TODO", "find the HACK: markers"), grep for that word instead — the ledger
format and rot-risk flags apply unchanged.

**Do not collapse that to `rg … || echo "Clean ledger."`.** `rg` exits 1 for
"no matches" and 2+ for a real error (bad path, unreadable dir, bad pattern),
and `||` fires on both — so a failed search prints a clean bill of health. That
is precisely the failure this skill's own output section warns about, and it
shipped here first.

`rg` respects `.gitignore` by default, so build output and vendored trees drop
out without an explicit skip list. It does **not** search hidden directories
unless told to — add `--hidden` if your stack keeps source under a dotted path.

## Output

One row per marker, grouped by file:

`<file>:<line>, <what was simplified>. ceiling: <the limit named>. upgrade: <the trigger to revisit>.`

The convention is `ponytail: <ceiling>, <upgrade path>`, so pull the ceiling
and the trigger straight from the comment. Want an owner per row? Add
`git blame -L<line>,<line> -- <file>`.

**Flag the rot risk:** any `ponytail:` comment naming no upgrade path or
trigger gets a `no-trigger` tag. Those are the ones that silently rot — a
shortcut with no stated trigger has no condition under which anyone revisits
it.

The footer `<N> markers, <M> with no trigger.` is the **last line** of the
report — nothing follows it. Optional extras (the `git blame` attribution, an
offer to persist the ledger) belong before it, never after. Nothing found:
`No ponytail: debt. Clean ledger.`

A zero count and a failed search look identical in the output. If the grep
returned nothing, say the repo was searched and had no markers — not just
"clean" — so a broken pattern cannot read as a clean bill of health.

## Boundaries

Reads and reports only; changes nothing. To persist it, ask — it then writes
the ledger to a file (e.g. `PONYTAIL-DEBT.md`). One-shot.

Related: [[ponytail]] (which emits the markers), [[ponytail-review]],
[[ponytail-audit]].

## Provenance

Adapted from the [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)
skill family (MIT, © DietrichGebert), locally adapted for SREPowers. The
upstream notice ships in the plugin's `THIRD_PARTY_NOTICES.md`.
