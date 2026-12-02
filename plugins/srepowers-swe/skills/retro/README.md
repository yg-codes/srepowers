# retro

A retrospective on a coding session: first a **diagnosis** of what actually
happened (problem intake, evidence rules, six dimensions), then improvements
to the **agent's environment** — navigation pointers, automated checks (read
the repo's own check command first — an unwired or broken existing check is
the finding), coding standards for the reviewer, oversized AGENTS.md files,
tool economy, no-op steering instructions, and information access.

- **Ported from** mattpocock/skills `engineering/retro` (v1.3, `d81f3a1`),
  which graduated it out of `in-progress/` (the STUB label was dropped).
- **Diagnosis phase adopted from** superpowers `diagnosing-superpowers`
  (b739a8a, post-v7.0.0) in 5.33.0: problem intake before analysis ("it took
  too long" is a complaint, not a statement), the citation rule (every
  finding cites `path:line`; every number comes from the transcript — no
  citation, no finding), session-discovery rules (resolve the store from the
  environment — `${CLAUDE_CONFIG_DIR:-~/.claude}/projects/...` on Claude
  Code — never a hardcoded path; distinguish the requested session from its
  children; human messages from injected ones; establish usage-counter
  semantics before totalling), transcript context safety (measure before
  reading; never cat a multi-MB jsonl), and seven dimensions: skill
  timeline, cost and time, plan adherence, repeated work, stumbles, claims
  vs evidence, request conflicts. Diagnosis feeds prescription: the
  improvement categories run on the cited findings.
- **Diverged from superpowers:** no GitHub issue search/filing or templates
  (no public-reporter triage need); no export bundle / scrub / redaction
  tooling (exists for sharing transcripts with upstream maintainers); no
  `~/.superpowers` workspace or case/report template set (reports inline);
  `similar-session` matching not ported; from `quality-evidence`, only the
  claims-vs-evidence items are adopted (the seventh dimension) — its
  test-run inventory and acceptance-criteria grading are refused
  (scorekeeping the work, not the environment); analyst subagents demoted
  from "all analysts always run" to optional for long transcripts — inline
  reading is the default.
- **Diverged from mattpocock:** upstream retro reads the session and goes
  straight to improvement categories; this port adds the intake and
  diagnosis phases ahead of them and requires the categories to cite the
  findings they came from.
- **Rewired:** upstream references the `writing-for-agents` skill twice
  (style-guide step + Files section); that skill is not ported here, so
  both references are dropped and each candidate is presented as a
  specific, diff-sized change (name the file, the rule, and the check).
- **Distinct from** `srepowers-core:post-mortem-writer` (infrastructure
  *incident* post-mortems with timeline/root-cause) and `session-log`
  (appending a changelog entry). This skill reviews the *environment* the
  agent worked in, after a normal session.
