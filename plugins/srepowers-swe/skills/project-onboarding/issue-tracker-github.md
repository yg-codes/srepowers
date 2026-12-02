# Issue tracker: GitHub

Issues and PRDs for this repo live as GitHub issues. Use the `gh` CLI for all operations.

## Conventions

- **Create an issue**: `gh issue create --title "..." --body "..."`. Use a heredoc for multi-line bodies.
- **Read an issue**: `gh issue view <number> --json number,title,body,labels,comments`.
- **List issues**: `gh issue list --state open --json number,title,body,labels,comments --jq '[.[] | {number, title, body, labels: [.labels[].name], comments: [.comments[].body]}]'` with appropriate `--label` and `--state` filters.
- **Make an issue a sub-issue of a parent**: `gh issue create --parent <parent> ...`, or `gh issue edit <parent> --add-sub-issue <child>` afterwards (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>` (database id, as in **Blocking** below). Without sub-issues, put `Part of #<parent>` at the top of the child body.
- **Blocking**: GitHub's **native issue dependencies** — the canonical, UI-visible representation. Add an edge with `gh issue create --blocked-by <n>,<n> ...` or `gh issue edit <child> --add-blocked-by <blocker>` (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`, where `<blocker-db-id>` is the blocker's numeric **database id** (`gh api repos/<owner>/<repo>/issues/<n> --jq .id`, _not_ the `#number` or `node_id`). Where dependencies aren't available, fall back to a `Blocked by: #<n>, #<n>` line at the top of the child body. A ticket is unblocked when every blocker is closed.
- **Count open blockers**: `gh api repos/<owner>/<repo>/issues/<n> --jq .issue_dependencies_summary.blocked_by` (open blockers only; 0 means startable). `gh issue view <n> --json blockedBy` also lists closed blockers, so filter it: `--jq '[.blockedBy.nodes[] | select(.state == "OPEN")] | length'`.
- **Comment on an issue**: `gh issue comment <number> --body "..."`
- **Apply / remove labels**: `gh issue edit <number> --add-label "..."` / `--remove-label "..."`
- **Close**: post the explanation with `gh issue comment <number> --body "..."`, then `gh issue close <number>`. On an already-closed issue, `gh issue close --comment` drops the comment and still exits 0.

Infer the repo from `git remote -v` — `gh` does this automatically when run inside a clone.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external PRs as feature requests; the `backlog-triage` skill reads this flag.)_

When set to `yes`, PRs run through the same labels and states as issues, using the `gh pr` equivalents:

- **Read a PR**: `gh pr view <number>`, then `gh pr view <number> --comments` (off a TTY, `--comments` prints only the comments, not the body), and `gh pr diff <number>` for the diff.
- **List external PRs for triage**: `gh pr list --state open --json number,title,body,labels,author,authorAssociation,comments` then keep only `authorAssociation` of `CONTRIBUTOR`, `FIRST_TIME_CONTRIBUTOR`, or `NONE` (drop `OWNER`/`MEMBER`/`COLLABORATOR`).
- **Comment / label / close**: `gh pr comment`, `gh pr edit --add-label`/`--remove-label`, `gh pr close`.

GitHub shares one number space across issues and PRs, so a bare `#42` may be either — resolve with `gh pr view 42` and fall back to `gh issue view 42`.

## When a skill says "publish to the issue tracker"

Create a GitHub issue.

## When a skill says "fetch the relevant ticket"

Read it as in **Read an issue** above.

## Wayfinding operations

Used by the `wayfinder` skill. The **map** is a single issue with **child** issues as tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding the Notes / Decisions-so-far / Fog body. `gh issue create --label wayfinder:map`.
- **Child ticket**: an issue linked to the map as a GitHub sub-issue (see **Make an issue a sub-issue of a parent**). Where sub-issues aren't enabled, add the child to a task list in the map body and put `Part of #<map>` at the top of the child body. Labels: `wayfinder:<type>` (`research`/`prototype`/`grilling`/`task`). Once claimed, the ticket is assigned to the driving dev.
- **Blocking**: see **Blocking** under Conventions.
- **Frontier query**: read the map's native sub-issues directly, not the repository-wide issue list. Set `repo` to the map's `OWNER/REPO` and `map` to its issue number. Collect all pages before sorting by creation time, not by GitHub's sub-issue order:

  ```bash
  (
    set -o pipefail
    gh api --paginate "repos/${repo:?set map repository}/issues/${map:?set map issue number}/sub_issues?per_page=100" |
      jq -es '
        if length == 0 or any(.[]; type != "array") then error("expected sub-issue pages")
        else [ .[][] | select(.state == "open" and .assignees == [])
          | select(any(.labels[]; .name | test("^wayfinder:(research|prototype|grilling|task)$")))
          | {number, title, html_url, created_at, open_blockers: .issue_dependencies_summary.blocked_by}
          | select(.open_blockers == 0 or .open_blockers == null)
        ] | sort_by(.created_at, .html_url)
        end'
  )
  ```

  On a nonzero exit, discard the output and stop; a failed or partial read is not an empty frontier. `open_blockers: null` is unknown, not unblocked: use **Count open blockers** on that child's own repository and issue number before treating it as eligible.

  Unless the map is known to use native links exclusively, also check for legacy children even when the native query returns results. Read any explicit child task list on the map, and page through open issues in the map repository for each `wayfinder:<type>` label. Keep exact top-of-body `Part of #<map>` matches, not prefixes. Merge by issue URL, keep only open, unassigned children with a Wayfinder ticket-type label, and check their open blockers. For a tracker explicitly configured as legacy-only, use these membership checks instead of the native query.

  Where blocking uses the legacy `Blocked by` line, look up the referenced issues even if the native count is zero. Take the oldest confirmed eligible child from the combined results; if you cannot verify whether an earlier candidate is blocked, stop rather than skipping it.

- **Claim**: `gh issue edit <child-url> --add-assignee @me` — the session's first write. Use the issue URL to target the child's repository.
- **Resolve**: `gh issue comment <child-url> --body "<answer>"`, then `gh issue close <child-url>`, then append a context pointer (gist + link) to the map's Decisions-so-far.
