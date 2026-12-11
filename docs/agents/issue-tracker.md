# Issue tracker: GitHub

Issues for this repo are GitHub issues. Use the `gh` command-line tool for all operations. Specs and Tickets are not issues: Specs are files in `docs/specs/`, and Tickets are files in `docs/tickets/`, one folder per Spec.

## Conventions

- **Create an issue**: `gh issue create --title "..." --body "..."`. Use a heredoc for multi-line bodies.
- **Read an issue**: `gh issue view <number> --json number,title,body,labels,comments`.
- **List issues**: `gh issue list --state open --json number,title,body,labels,comments --jq '[.[] | {number, title, body, labels: [.labels[].name], comments: [.comments[].body]}]'` with appropriate `--label` and `--state` filters.
- **Make an issue a sub-issue of a parent**: `gh issue create --parent <parent> ...`, or `gh issue edit <parent> --add-sub-issue <child>` afterwards (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<parent>/sub_issues -F sub_issue_id=<child-db-id>` (database id, as in **Blocking** below). Without sub-issues, put `Part of #<parent>` at the top of the child body.
- **Blocking**: use GitHub's **native issue dependencies**. They are the official record of which issue blocks which, and they show on the GitHub website. Add an edge with `gh issue create --blocked-by <n>,<n> ...` or `gh issue edit <child> --add-blocked-by <blocker>` (`gh` 2.94+). Older `gh`: `gh api --method POST repos/<owner>/<repo>/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`, where `<blocker-db-id>` is the blocker's numeric **database id** (`gh api repos/<owner>/<repo>/issues/<n> --jq .id`, _not_ the `#number` or `node_id`). Where dependencies aren't available, fall back to a `Blocked by: #<n>, #<n>` line at the top of the child body. An issue is unblocked when every blocker is closed. For a Ticket, which is a file, see "fetch the relevant ticket" below.
- **Count open blockers**: `gh api repos/<owner>/<repo>/issues/<n> --jq .issue_dependencies_summary.blocked_by` (open blockers only; 0 means startable). `gh issue view <n> --json blockedBy` also lists closed blockers, so filter it: `--jq '[.blockedBy.nodes[] | select(.state == "OPEN")] | length'`.
- **Comment on an issue**: `gh issue comment <number> --body "..."`
- **Apply / remove labels**: `gh issue edit <number> --add-label "..."` / `--remove-label "..."`
- **Close**: post the explanation with `gh issue comment <number> --body "..."`, then `gh issue close <number>`. On an already-closed issue, `gh issue close --comment` drops the comment and still exits 0.

Infer the repo from `git remote -v`; `gh` does this automatically when run inside a clone.

File issues only into the user's own repo. Never file into `mattpocock/skills` (the repo these skills come from) unless the user owns it. In a fork (a copy of someone else's repo), `gh` may send issues to the original repo by default. So before the first `gh issue create` of a session, check the target with `gh repo view --json nameWithOwner`, and confirm it with the user if it is not their repo.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats pull requests from outside contributors as feature requests. The `/triage` command reads this setting.)_

When set to `yes`, PRs run through the same labels and states as issues, using the `gh pr` equivalents:

- **Read a PR**: `gh pr view <number>`, then `gh pr view <number> --comments` (off a TTY, `--comments` prints only the comments, not the body), and `gh pr diff <number>` for the diff.
- **List external PRs for triage**: `gh api --paginate 'repos/{owner}/{repo}/pulls?state=open' --jq '.[] | select(.author_association | IN("OWNER","MEMBER","COLLABORATOR") | not) | {number, title, author: .user.login, author_association, labels: [.labels[].name]}'`.
- **Comment / label / close**: `gh pr comment`, `gh pr edit --add-label`/`--remove-label`, `gh pr close`.

Issues and PRs share one set of numbers on GitHub, so `#42` on its own may be either. Try `gh pr view 42` first, and if that fails, `gh issue view 42`.

## When a skill says "publish to the issue tracker"

- **A Ticket**: write it as a file in `docs/tickets/spec<n>/`, as `AGENTS.md` describes. Do not create a GitHub issue for it unless the user asks for one.
- **Anything else**, such as a bug or a question: create a GitHub issue.

## When a skill says "fetch the relevant ticket"

- **A Ticket**: read its file in `docs/tickets/spec<n>/`. Its blockers are the Tickets in its "Blocked by" line, and a blocker is finished when its Status line says `done`.
- **An issue**: read it as in **Read an issue** above.

## Tickets mirrored as issues

The user may ask for a Ticket to be shown on the project board. It is then copied into a GitHub issue titled `C<nn>-<NN>: <Ticket title>`, as a sub-issue of one issue for its Spec, with its blockers as native issue dependencies. The Spec's issue is titled `C<nn> — <Spec title>`. In an issue title the Change's number is written with two digits (`C01`, `C02-03`), so that C1 is not taken for C10 on the board. Files, folders and the docs keep `C1`. The file stays the Ticket. The issue is its card on the board: it shows where the Ticket stands and holds a copy of its text. Nobody works from the issue, and nothing is decided in it.

What to update, and when:

| When | In the file | On the issue |
|---|---|---|
| Work on the Ticket starts | Status becomes `in progress`, in the first commit of the branch | Assign it, and move its card to "In progress". Remove the label `ready-for-agent`. |
| During the work | Nothing, unless the Ticket's text must change | Nothing. Do not tick boxes on the issue. |
| The Ticket's text changes (a box is added or reworded) | Change the file, with the Spec first if the Spec changes | Once the change is on `main`, copy the new text into the issue's body. Its boxes stay unticked while the work goes on. |
| The Ticket is finished | The PR ticks the boxes and sets Status to `done` | The PR's description says `Closes #<issue>`, so merging closes the issue. Once the PR is merged, copy the Ticket's text from `main` into the issue's body again, with its Status and its ticked boxes, so that the closed issue shows the same checklist as the file. |
| A "By hand" box is still open after the PR | The person who makes the check ticks it in the file, or asks an agent to | The issue stays open until then: write `Part of #<issue>` in the PR instead of `Closes`. When the box is ticked on `main`, copy the text into the issue again and close it. |

An issue's body has a `## Status` section with the file's Status line. In the Spec's issue, a Ticket in its list is ticked when that Ticket's Status is `done`. A link inside the Ticket's text that is relative to the file is written as a full link to `main` in the issue.

When the file and the issue disagree, the file is right and the issue is corrected. A comment on the issue that changes what to build is moved into the file, or into the Spec, before anyone acts on it. The link to the Ticket file in the issue's body points at `main`.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a single issue with **child** issues as tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding the Notes / Decisions-so-far / Fog body. `gh issue create --label wayfinder:map`.
- **Child ticket**: an issue linked to the map as a GitHub sub-issue (see **Make an issue a sub-issue of a parent**). Where sub-issues aren't enabled, add the child to a task list in the map body and put `Part of #<map>` at the top of the child body. Labels: `wayfinder:<type>` (`research`/`prototype`/`grilling`/`task`). Once claimed, the ticket is assigned to the driving dev.
- **Blocking**: see **Blocking** under Conventions.
- **Frontier query** (which ticket to take next): list the map's open sub-issues that have no assignee and no open blocker, in map order. Take the first one. `gh api --paginate repos/{owner}/{repo}/issues/<map>/sub_issues --jq '.[] | select(.state == "open" and (.assignees | length) == 0 and .issue_dependencies_summary.blocked_by == 0) | "#\(.number) \(.title)"'`. Without sub-issues, read the children from the map's task list instead, and drop any with an assignee or an open issue in its `Blocked by` line.
- **Claim**: `gh issue edit <n> --add-assignee @me`, the session's first write.
- **Resolve**: `gh issue comment <n> --body "<answer>"`, then `gh issue close <n>`, then append a context pointer (gist + link) to the map's Decisions-so-far.
