# implement-spec

Implements a spec's ticket graph on a single **integration branch**: read
the task graph, optionally explore via a subagent, then run **implementer
subagents** (each in its own worktree, building each ticket with
`srepowers-swe:tdd`, rebasing onto the integration branch before
reporting done), merge completions via **merger subagents**, and keep
grabbing frontier tickets until the spec is done. Ends with
`srepowers-core:code-reviewer` on the integration branch, then the PR.

- **Ported from** mattpocock/skills `engineering/implement-spec` (v1.3,
  `d81f3a1`), which graduated it out of `in-progress/` with a rewrite.
- **Rewired:** `tdd` → `srepowers-swe:tdd`; `code-review` →
  `srepowers-core:code-reviewer`; `/setup-matt-pocock-skills` →
  `srepowers-swe:project-onboarding`. This completes the swe chain:
  `to-spec` → `to-tickets` → **implement-spec** → `pr` → `retro`.
- **Ops counterpart:** `srepowers-core:subagent-driven-operation` runs the
  same shape (operator/reviewer subagents, two-stage review) for
  infrastructure operation plans.
