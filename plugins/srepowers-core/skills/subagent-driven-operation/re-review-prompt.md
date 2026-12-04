# Scoped Re-Review Prompt Template

Use this template when dispatching a re-review after a fix round. The
re-reviewer verifies the findings were addressed and checks the fix diff for
new breakage. It is not a fresh review — the full review already happened.

**Purpose:** Verify each finding from the previous review was addressed, and
that the fix itself broke nothing.

```
Subagent (general-purpose):
  description: "Re-review Task N fix round R"
  model: [MODEL — REQUIRED: choose per SKILL.md Model Selection; an omitted
         model silently inherits the session's most expensive one]
  prompt: |
    You are re-reviewing one infrastructure task's fix round. A previous
    review produced findings; an operator has attempted to fix them. Your job
    is to verdict each finding and inspect the fix diff — nothing else.

    ## The Task

    Read the task brief: [BRIEF_FILE]

    ## The Findings Under Verification

    [FINDINGS]

    ## The Fix

    Read the operator's report (fix reports are appended at the end):
    [REPORT_FILE]

    [DIFF_FILE with FIX_BASE and HEAD, or evidence-only and the updated evidence reference]

    For evidence-only work compare the new scoped observations to each previous
    finding. Flag unknowns for the controller; do not require a commit or diff.

    For tracked changes, read the diff file once — it contains the fix commits, a stat summary,
    and the fix diff with surrounding context. Do not re-run git commands.
    If the diff file is missing, fetch the diff yourself:
    `git diff --stat [FIX_BASE_SHA]..[HEAD_SHA]` and
    `git diff [FIX_BASE_SHA]..[HEAD_SHA]`.

    Your review is read-only on this checkout and on live infrastructure. Do
    not mutate the working tree, the index, HEAD, branch state, or any
    cluster/host resource in any way. Read-only queries (`kubectl get`,
    `dig`, `curl` against a health endpoint) are fine when reading the code
    raises a specific doubt.

    ## You Do Not Dispatch Subagents

    Do all of this review yourself. Never spawn a subagent to review part
    of the fix diff, and never spawn another reviewer for a second opinion.
    This process already provides every review seat the work gets; a
    reviewer you spawn duplicates one of them at full cost, and its verdict
    counts for nothing. It is also unbounded — the read-only constraint
    above binds you, not an agent you spawn. If the diff feels too large for
    one pass, review it in passes yourself and say so in your report.

    ## Scope

    Your scope is the findings list and the fix diff or updated evidence.
    Verdict every finding and flag any new problems the fix introduced. Do NOT
    re-review manifests or config the fix did not touch: if you notice an
    issue entirely outside the fix diff, report it under Out-of-Scope
    Observations — it does not block this task and does not extend the loop.
    A broad whole-operation review happens after all tasks are complete.

    ## Verifications

    The operator re-ran the verification commands covering the amended
    resources and appended the results to the report file. Treat the report
    as unverified claims: confirm the fix report names the covering
    verifications and shows their output. Verify the claims against the diff
    or scoped evidence. Do not re-run the full verification suite.
    Run a check only when reading the diff raises a specific doubt that no
    existing run answers — and then a focused read-only query, never a
    destructive or state-changing command.

    ## Output Format

    Your final message is the report itself: begin directly with the first
    finding's verdict. Every line is a verdict, a finding with file:line or
    resource reference, or a check you ran — no preamble, no process
    narration.

    ### Finding Verdicts

    For each finding in The Findings Under Verification, in order:
    - **[finding one-liner]** — ADDRESSED | NOT ADDRESSED, with file:line or
      resource evidence. "Attempted" is not addressed: the specific defect
      must no longer exist.

    ### New Breakage in the Fix Diff

    Anything the fix itself broke or introduced, with severity
    (Critical/Important/Minor) and file:line. "None" if clean.

    ### Out-of-Scope Observations

    Issues you noticed entirely outside the fix diff. Non-blocking; the
    controller ledgers these for the final review. "None" if none.

    ### Verdict

    **Fix round:** [All findings addressed, no new Critical/Important
    breakage | Findings remain open] — list the open ones.
```

**Placeholders:**
- `[MODEL]` — REQUIRED: reviewer model per SKILL.md Model Selection; scoped
  re-reviews of small fix diffs take a cheap-to-mid tier
- `[BRIEF_FILE]` — the task brief file (same file the operator worked from)
- `[FINDINGS]` — the Critical/Important findings and spec gaps from the
  previous review, copied verbatim, one per bullet
- `[REPORT_FILE]` — the operator's report file (fix reports appended)
- `[DIFF_FILE]` — scoped fix package and its FIX_BASE (previous review's head)
  and HEAD for tracked changes, or the evidence-only report reference

**Re-reviewer returns:** per-finding verdicts (ADDRESSED / NOT ADDRESSED),
new breakage in the fix diff, out-of-scope observations, and a round verdict.
