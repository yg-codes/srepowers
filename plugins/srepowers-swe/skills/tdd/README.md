# tdd

The per-cycle red → green loop discipline for code: what a good test is
(behavior through public interfaces), where tests go (pre-agreed seams),
the anti-patterns (implementation-coupled, tautological, horizontal
slicing), and the rules of the loop. `tests.md` and `mocking.md` are the
companion references.

- **Ported from** mattpocock/skills `engineering/tdd` (v1.3, `d81f3a1`).
- **Rewired:** the review-stage reference points at
  `srepowers-core:code-reviewer`, not the upstream `code-review` skill.
- **Distinct from** `srepowers-core:test-driven-operation` (the ops loop —
  kubectl/curl/SSH verification gates) and `srepowers-domain:test-master`
  (test strategy authoring, if that plugin is installed). This is the code-level loop that
  `srepowers-swe:implement-spec` runs per ticket.
