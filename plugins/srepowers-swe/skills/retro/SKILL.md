---
name: retro
description: "Conduct a retrospective on a coding session — diagnose what happened with cited evidence (skill timeline, cost and time, stumbles, claims vs evidence), then improve the agent's environment."
license: MIT
---

The user has asked for a **retrospective**. You are diagnosing what happened in a session and suggesting improvements to the coding agent's **environment** to improve future runs.

## Steps

1. **Problem intake.** Establish the problem statement before analyzing: which session(s), the turn range if known, what was expected, what actually happened, and the observable the user cares about (wall-clock, tokens, repeated actions, a skill that didn't fire). Ask one question at a time until you can write that statement. "It took too long" is a complaint, not a problem statement. Skip intake only when the request already contains the statement — an already-scoped request (one specific event, a named transcript, the analysis to run) is itself the statement: proceed without intake questions.

2. **Locate and read the evidence.** Read the primary sources for the session the user names; if they don't specify a session, default to the current one. Resolve the session store from the environment, not from memory (Claude Code: `${CLAUDE_CONFIG_DIR:-~/.claude}/projects/<encoded-cwd>/<session-id>.jsonl`, expanded to an absolute path, plus subagent transcripts; other harnesses: their equivalent), and distinguish the requested session from its children. Confirm a past session by quoting its first prompt and timestamp — recency alone is not confirmation. Tell human messages apart from injected messages, tool results, and a parent agent's dispatch. Establish what the usage counters mean (cumulative vs per-turn) before totalling them, and never turn a missing field into zero. **Context safety:** one transcript record can exceed a megabyte. Measure before reading (`wc -l`, long-line scan), get line numbers first, then extract small fields from specific lines. Never `cat` or unbounded-grep a transcript. Never modify, move, or delete a session file.

3. **Diagnose with citations.** Core rule: **every finding cites `path:line` into the transcript, and every number comes from the transcript or a command run this session. No citation, no finding.** Cover:

- **Skill timeline**: which skills fired and when, and which didn't. For each turn's request, compare against the installed skills' trigger descriptions; a match with no invocation is a finding — state which description matched and quote the request.
- **Cost and time**: where tokens and wall-clock went — the biggest turns, idle gaps, compactions. Only numbers you can cite.
- **Plan adherence**: the agreed plan versus what happened — steps skipped, silently changed, or invented.
- **Repeated work**: the same tool call or conclusion more than once, and whether anything changed in between.
- **Stumbles**: errors, retries, reverted edits, backtracking, user corrections — and whether the session recovered.
- **Claims vs evidence**: every done/fixed/passing/verified claim gets the tool result from that turn that shows it — a claim the session's own tool calls contradict is a finding. Compare commit messages against the tool calls in the turn(s) before them. Report review points acknowledged but not acted on.
- **Request conflicts**: instructions that contradicted each other or a steering file.

For a long transcript, analyst subagents are optional — one dimension each, returning findings with `path:line`; discard any finding without one. Inline reading is the default; keep retro lightweight.

4. **Improve the environment.** Run the categories below **on the cited findings** — diagnosis feeds prescription.

- **Navigation**: how easy was it for the agent to find the right files? Are there hidden dependencies between files? Would a **navigation pointer** make it easier? _Use when_ the session took a long time to find a piece of information.
- **Automated checks**: are there automated checks that could catch errors the agent made? Linting, typing, tests, filesystem linters? Read the repo's own check command first (its `package.json`/build-tool `lint`/`check` scripts, its CI workflow), so a check that already exists but sits unwired or silently broken is the finding, not a reinvention. A repo with no **guardrail** (no pre-commit hook and no CI job running its lint/typecheck/test command) is itself a finding: an un-linted repo is a standing missed opportunity, not a neutral default. _Use when_ the agent made a mistake an automated check could have caught, or the repo has no guardrail at all.
- **Coding standards**: should the **reviewer agent** be given a new rule to enforce? Should an existing rule be removed or clarified? Classify the violation first: a **mechanical** one (a fixed syntactic pattern, a banned API, an import shape, a file-location rule) gets a deterministic check, full stop: a custom rule in the repo's own linter, a new pre-commit hook, or a new CI job, whichever the repo's language and existing guardrail make cheapest. Default to building the check over writing the rule. Reserve `CODING_STANDARDS.md` for genuine **judgement calls** (cross-file consistency, "matches the surrounding style," anything no guardrail could ever substitute for). _Use when_ the reviewer agent failed to catch a mistake.
- **Global AGENTS.md**: are there any steering instructions that should be moved to coding standards (or automated checks) instead? _Use when_ the AGENTS.md file is particularly large - in the repo OR the user's global scope.
- **Tool economy**: did the agent make expensive tool calls that could be streamlined? Is there any custom tooling (CLI's, MCP's) that is particularly token-inefficient? _Use when_ the agent made an expensive tool call.
- **No-ops**: look for instructions in steering files that don't modify the agent's behavior. _Use when_ the steering files are large and unwieldy.
- **Information access**: look for opportunities to increase the agent's access to information. Teeing dev server logs, readonly access to third-party services. _Use when_ a crucial piece of information was not available to the agent.

5. Present these candidates to the user, in order of severity, each carrying its citation.

## Reference

### Implementation vs Review

Remember that all work goes through two stages: implementation and review. The implementation agent has the most **context pressure**. They are responsible for exploration, writing code, and debugging failures.

The review agent has the least context pressure - it receives a diff, so no exploration needed. It often does not need to write code or debug.

This means that the review agent should be responsible for imposing coding standards, not the implementation agent.

### Files

You have access to several files in the repo:

- `CLAUDE.md`/`AGENTS.md`: these files are pushed to the context window of any agent working in this repo. They should be used incredibly sparingly, usually only for **navigation pointers** to other files.
- `CODING_STANDARDS.md`: this file is read during review, not implementation. Add **navigation pointers** to docs folders if the standards file gets more than 1,000 lines long.
- Docs: use docs as references files, pointed to by other files. Look for existing docs before writing new ones.
- Skills: use skills for docs (since their description goes into the agent's context window), or for user-invoked commands.
