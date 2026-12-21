# Git, worktrees, and parallel sessions

## Current guidance

- The primary belongs to the author. Work on a branch. Only an author-started turn touches author-open files. The trivial author edit exception requires permission under `rules/git.md` [workspace].
- Add and lock a fresh worktree, then enter it. Children inherit the launching directory. After a fork or restart, check the root or use `git -C`. A shared `git add -A` once swept another worker’s edit [adoption], [f7aa], [adb6], [dec16].
- Rebase onto `origin/main` before each gate. The [author’s exception](user-rulings.md) covers only `<oid>:<ref>`. A ref-name push can exit zero without sending the intended commit. Sync main after landing [push].
- Clean up your own tree. Ignored files go with it. A nested registered worktree keeps its parent in place. A setup link is expendable only when its counterpart resolves outside [1500], [ce1c], [copy].

## Hazards

- A failed removal can drop registration and tracked files while leaving unreadable scratch. Check disk and registration separately. The lander checks visible process working directories before unlocking. Once users left, scoped cleanup succeeded [pool], [dec21].
- `worktree-exit-preflight.sh --removal` deletes files [tmpg]. Yawn’s merged list measures ancestry. Check for staged edits and prove a live peer by process cwd before Molt [hk].
- A clean upstream tree with a dead owner can be reclaimed with its branch kept. Ownerless locks expire after 72 idle hours. A sandbox can hide a live owner. A PID in a name proves little. Check ahead counts before discarding an orphan [orphan], [stranded].
- Untracked author tickets can block sync. Removal required the author’s consent [4afd]. A shared editor window shares one checkout. Installed links can affect other sessions and tests [1478]. A forced notes fetch can rewind local appends [pins]. Force-push refusals varied across runs [guic], [d24f].

## Open questions

How reliably can cleanup see an idle sandboxed owner?

## Sources

[Tenth smelt retirements](../journal/2026/2026-12-21-tenth-smelt-retirements.md)

[1478]: ../journal/2026/2026-11-09-1478-fanout-claims-rollout.md
[workspace]: ../journal/2026/2026-11-01-author-workspace-rule-1372.md
[adoption]: ../journal/2026/2026-10-28-raid-b6aabf-worktree-adoption.md
[f7aa]: ../journal/2026/2026-11-10-raid-f7aac3-staging-recognition-and-receipts.md
[adb6]: ../journal/2026/2026-12-02-raid-adb67b-padme-day.md
[dec16]: ../journal/2026/2026-12-16-raid-db72b7.md
[push]: ../journal/2026/2026-10-30-push-by-commit-id-exit-code-1366.md
[1500]: ../journal/2026/2026-11-10-raid-91a35c.md
[ce1c]: ../journal/2026/2026-11-10-roar-raid-ce1c5a-raid-land-nested-worktree.md
[copy]: ../journal/2026/2026-11-05-t1406-worktree-copy-review.md
[pool]: ../journal/2026/2026-12-14-raid-5bf4d1-cleanup-and-test-scratch.md
[dec21]: ../journal/2026/2026-12-21-raid-181493.md
[tmpg]: ../journal/2026/2026-11-08-tmp-guard-arena-misfires-and-panel-purge.md
[hk]: ../journal/2026/2026-12-04-roar-housekeeping-sweep.md
[orphan]: ../journal/2026/2026-11-04-t1444-orphaned-worktree-rescue.md
[stranded]: ../journal/2026/2026-11-07-molt-stranded-ticket-branches.md
[4afd]: ../journal/2026/2026-11-09-raid-4afdb3-post-skill-gaze-close.md
[pins]: ../journal/2026/2026-11-07-smelt-1451-follow-ups-1452.md
[guic]: ../journal/2026/2026-11-12-guichet-design-red-team-to-c1.md
[d24f]: ../journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md

## Fallback
