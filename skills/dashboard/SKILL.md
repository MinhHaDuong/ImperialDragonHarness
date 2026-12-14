---
metadata:
  category: session
  order: 3
name: dashboard
description: "Live dashboards for dev repos, hosting health and backups, or one repo’s tickets and PR progress."
user-invocable: true
argument-hint:
---

# Dashboard

A dashboard is a concise, read-only snapshot across several aspects of one
scope. Collect live evidence on each request. Lead with the table and
timestamp it. Use 🟢 for a verified healthy check, 🔴 for a verified issue,
and ⚪ for an unavailable check. Accompany each dot with a short status or
measurement. Use dots for assessed health, where a pass or failure has a
clear meaning.

Add one compact **Exceptions and blockers** line below the table. Include
only actionable anomalies, stalled dependencies, and unavailable checks.
Give the affected item and the reason it needs attention. When the checks
pass and there are no blockers, say so. After authorized fixes, recheck
affected rows and show the updated table.

Use the requested metrics, named entities, and conversation context to
choose the view. If more than one view fits and the choice would change
the answer, ask one short question naming the plausible views.

## Development infrastructure

One call collects the data: `python3 "$IDH_ROOT/skills/dashboard/dev-infra.py" [repo ...]`
(`$IDH_ROOT` as in § 1). It prints one block per repository, runs the
repositories in parallel and marks anything it could not read `NOT inspected`
(unreadable checkout, no `origin/main`, failed fetch, no forge, forge unable
to look, no `tickets/`). Discovery is bounded to `~/.agents`, `~/CNRS/code/*`
and `~/CNRS/projets/actifs/*`; `IDH_DEV_INFRA_ROOTS` (colon-separated globs)
overrides it. Order the rows as a stack, a repository above those it uses
(Parnas's *uses* hierarchy): each `CITATION.cff` lists what it uses under
`references`; hardware at the bottom, applications on top. Judge the dots and the blockers line from its output.

Use the repositories the user names; otherwise those whose root `CITATION.cff` lists the keyword `idh-infrastructure`. Skip linked worktrees
(their `.git` is a file): they belong to a checkout, not separate repositories. Search local disk
only, never a forge. If the search finds none, say so and ask which
repositories to include.

Use one row per repository with checkout path, dirty files, open tickets,
open PRs, worktrees, and local branches. Check every registered worktree and
flag unpushed branches and branches without a worktree. Read the ticket
count from a verified live main snapshot when a remote exists, and query
the forge for open PRs.

## Hosting infrastructure

Use one row per resource or service group. Check CPU and load, RAM, GPUs,
storage, services, and backups on the requested host. For services, check
runtime state and a cheap functional probe when available. For backups,
check the last successful run or snapshot, its age against the expected
schedule, and any recent failure. Report restore verification when there
is a recorded result. Use live host observations and report access limits.

For padme, when it is the host you are on and its checkout carries the probe,
run `tools/report-host-health.sh` from that checkout (found as in
§ Development infrastructure, keyword `idh-infrastructure`) and read each
stdout line as a row: `RESSOURCE<TAB>ÉTAT<TAB>VALEUR<TAB>DÉTAIL`, with `ok`,
`problème`, `non vérifié` shown as 🟢, 🔴, ⚪ and DÉTAIL verbatim. Exit 1 means
some problem, 2 none but something unverified, 0 all clear: all three are
results, and only empty or malformed stdout is a probe failure. You still judge
the dots and the blockers line. Another host supplies its own probe with the
same line contract; with none, or off-host, use the checks above and mark what
you could not reach ⚪ with the reason.

## Single-repository progress

Use the workflow below for a project's ticket queue, branches, and PRs.

## 1. Collect

```bash
IDH_ROOT="${IDH_ROOT:-$(p="<loaded-SKILL.md>"; [ -d "$p" ] || p=$(dirname "$p"); cd -P "$p/../.." && pwd -P)}"
DASH_DIR="$IDH_ROOT/skills/dashboard"
"$DASH_DIR/dashboard.sh"
```

Replace `<loaded-SKILL.md>` with the absolute path the runtime supplied for
this skill. "Read-only" means no write to the work: the fetch still updates
remote-tracking refs.

It fetches and reads `origin/main` (never the working tree), lists open
tickets with title, labels and `Blocked-by`, remote branches, open merge
requests with their auto-merge state, and recent merges.

## 2. Report

Every call prints the **full state**: one table of open tickets grouped as
in progress (branch or merge request), takeable, blocked, deferred; then the
open merge requests. The delta never replaces it.

When a previous dashboard is available, put changed rows (item | before |
after) below the fresh table. If the state is unchanged, say so in one line.

- **Lead the summary with the open-ticket count trend.** A good delta is a
  falling count; flag growth and name what created tickets.
- A ticket created and closed in the same merge request leaves the count
  unchanged.
- A `Blocked-by` on a closed ticket means takeable, not a stale header.

## 3. Inspect

For each merge request new or changed since the last call, read its diff,
checks and verify-gate verdicts, sequentially, and report findings against
its stated claims: ticket line in path form, a branch head that adds at most
a bookkeeping delta to the `ruled_tip_sha` (`skills/merge/SKILL.md` § Gating
tiers; more is a finding), test gaps, rules relaxed. Report only; fixes belong to the session doing the work or to
the author.
