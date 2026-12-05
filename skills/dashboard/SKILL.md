---
metadata:
  category: session
  order: 3
name: dashboard
description: "Build a quick live status dashboard for several development repositories, one repository’s work in progress, or a hosting machine and its services. Infer the view from context or ask which dashboard the user wants."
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

Use the repositories the user names or the infrastructure inventory
documented for the current host or workspace. If the set is unclear, ask
which repositories to include. Resolve their checkout paths.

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
requests with their auto-merge state, and recent merges. It also runs
`foreign_tickets.py --ref origin/main` for `rules/workflow.md` § Cross-project
work; include those rows for owner attention. Without the helper, inspect
provenance log dates in that snapshot against branch names and worktree locks
by hand; report an unavailable inspection.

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
