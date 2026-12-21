# Site practice: git, worktrees and parallel sessions

Scope: checkouts, cleanup and shared refs. Authority: `rules/git.md`,
`rules/claude-code.md`, `rules/prose/workpackages.md`.

## Current guidance

- The primary is the author's workspace; agents commit on branches. With the author's leave for a trivial author edit only, `ALLOW_MAIN_COMMIT=1 git -c idh.mainGuard=warn commit`; pre-commit refuses main in the primary (1372) [workspace]. Author-open files: only in an author-started turn.
- Isolation uses plain worktrees: add && lock, then `cd`; `$PPID-$RANDOM` distinguishes children [adoption]. `EnterWorktree` is retired [isolation]. A restart resets cwd; a subagent's `cd` may not persist, so a bare push once ran from the primary [f7aa]. Use `git -C` or a subshell. Children inherit the spawner's cwd: two wave coders worked in the session worktree and one's `git add -A` swept the other's staged edit [adb6]; another coder's first write there was refused [2f4a].
- rtk excludes git (1078); SHA reads follow `rules/git.md`. The commit-id push exception covers `<oid>:<ref>` only; a ref-name push can send nothing and exit 0 [push]. Sync local main after each merge.
- Successful cleanup follows git's contract (1500): ignored files and `.tmp/` go with the tree (porcelain can miss them); a tree holding a nested registered worktree is kept (1512) [1500][ce1c]. Author: clean up after oneself, never recycle a tree [1500]. A dead-pid tree, clean at upstream, is reclaimed with its branch kept (1495). Owner-less locks expire after 72 h idle; dissent: a live sandboxed session idle 72 h can lose its tree; a pid in a name proves no liveness (1096, 1638/1640).
- Classifier: `git push --force-with-lease` was refused (2026-11-12; twice 2026-12-04; call shape not recorded); alone in its call it passed on 2026-11-10. Earlier runs merged main or landed disjoint changes on a current gate record [guic][d24f][ce1c]. `update-ref -d`/`branch -d` replace `-D` (1644). A denial is never retried verbatim. Today `rules/git.md` requires rebasing onto `origin/main` before each gate.

## Hazards

- A failed removal can drop registration and tracked files while leaving unreadable scratch behind. File survival differed across two trials. Check both the registry and disk. The lander now checks visible process working directories before unlocking. Four trees were retained until their users left [pool], [dec21].
- A disposable trial left an inherited checkout on its branch. The positive control switched in an explicitly assigned clean tree [dec16].

- `worktree-exit-preflight.sh --removal` removes (purged `.panel/` twice); read a script before a "read-only" reproduction [tmpg][632b]. Outer `git worktree remove` deleted an inner tree's file [1500]; a setup link is expendable only if its counterpart resolves outside (1406) [copy].
- Yawn's "merged, remove" list reads ancestry, not dirtiness: two such trees held stale staged edits rolling back closed tickets [hk]. Molt's live-peer check: prove it by a session process's cwd, not a ListAgents row [hk].
- Shared checkout: untracked author tickets in the primary blocked the main sync twice; backed up, removed on the author's yes [4afd][9b9a]. Local main carried commits into a peer PR (#1145); a reviewer switched primary (#1183); one VS Code window shares its tree; private skill links alter tests (1091); installed-primary edits reach live sessions (0887); in two projects `core.hooksPath` points into the primary [1478].
- `raid_land.py` refuses a cwd on another branch name; a PR branch held by a live peer's tree landed by hand from a same-SHA review tree, by an idle clean one from that tree [2f4a][5b23].
- A forced notes fetch rewinds local appends; forked gaze resolves PRs in its base repo; main guard enforcing [pins]. Idle branch names prove no scope; a locked orphan's commit surfaced only by its ahead count; split drafts blocked sync [stranded][orphan][split].

## Open questions

None exposed in this pass.

## Sources

[pool]: ../journal/2026/2026-12-14-raid-5bf4d1-cleanup-and-test-scratch.md
[dec21]: ../journal/2026/2026-12-21-raid-181493.md
[dec16]: ../journal/2026/2026-12-16-raid-db72b7.md

- Carried claims and adapted native provenance: [accepted sixth report](../smelts/2026-11-01-sixth-smelt.md), [fifth native annex](../smelts/2026-10-30-fifth-smelt-native-notes.md), and [sixth native annex](../smelts/2026-11-01-sixth-smelt-native-notes.md).

- Provenance: [source inventory](../../design/memory-v8/source-inventory.md); revisions in [source-revisions.tsv](../../design/memory-v8/source-revisions.tsv).
- [1077](../journal/2026/2026-10-14-enterworktree-opt-in-dropped-1077.md), [rtk exclusion](../journal/2026/2026-10-09-rtk-git-exclusion.md), [census](../journal/2026/2026-10-09-worktree-isolation-census.md), [1074](../journal/2026/2026-10-09-close-1074-guard-refusals.md), [raid 1072](../journal/2026/2026-10-09-raid-1072-guard-and-invented-waiver.md), [PR 1253](../journal/2026/2026-10-08-haiku-review-delay.md)
- [raid 1084-1086](../journal/2026/2026-10-12-raid-1084-1086-detached-gaze-occupancy.md), [PR 1374 revision](../journal/2026/2026-10-13-pr1374-author-scope-revision-and-merge.md), [PR 1374 evidence](../journal/2026/2026-10-13-pr1374-review-evidence/gate-and-author-comments.md), [1090 remeasure](../journal/2026/2026-10-14-roar-remeasure-1090.md), [1098](../journal/2026/2026-10-14-roar-exit-check-1098.md), [1095](../journal/2026/2026-10-14-1095-design-panel-pr1399.md), [1096](../journal/2026/2026-10-14-1096-split-and-session-cleanup.md)
- [#1145](../journal/2026/2026-10-02-local-main-double-carried-open-pr-commits.md), [1015](../journal/2026/2026-10-02-raid-1015-annotation-collision.md), [0853 raid](../journal/2026/2026-10-02-raid-853-937-979-1014-vibe-runtime.md), [1008](../journal/2026/2026-10-02-raid-1008-gaze-panel-runtime-child-cap.md), [WAVE_BASE](../journal/2026/2026-10-03-raid-verification-loop-wave-base-live.md), [0938](../journal/2026/2026-10-03-raid-0938-profiles-subsystem.md), [#1183](../journal/2026/2026-10-04-review-subagent-switched-primary-checkout-branch.md), [0887](../journal/2026/2026-10-05-0887-activation-live-reinstall-regression.md), [2026-10-06](../journal/2026/2026-10-06-two-sessions-one-set-of-routing-remarks.md), [PR 1300](../journal/2026/2026-10-09-pr1300-branch-held-direct-merge.md), [arena 1053](../journal/2026/2026-10-12-t1053-close-shared-arena-checkout.md), [cross-repo](../journal/2026/2026-10-12-cross-repo-session-gaze-forks.md), [1091/1092](../journal/2026/2026-10-13-raid-1091-1092-and-gaze-1374.md), [relocation](../journal/2026/2026-10-09-import-2026-09-29-relocation-lessons.md)
- [1644](../journal/2026/2026-10-23-branch-sweep-1644.md), [1638/1640](../journal/2026/2026-10-23-worktree-gc-ownerless-locks-1638-1640.md), [PR 1583](../journal/2026/2026-10-21-gc-liveness-scan-lazy-pr1583.md), [1366](../journal/2026/2026-10-30-gate-record-lost-shared-ref-rewind-1366.md), [1495](../journal/2026/2026-11-09-roar-1495-gc-reclaim-third-round.md)
[split]: ../journal/2026/2026-11-07-stranded-1444-split-blocked-sync.md
[pins]: ../journal/2026/2026-11-07-smelt-1451-follow-ups-1452.md
- Legacy notes: [git in a worktree session](../reference_git_in_a_worktree_session.md), [branch-cleanup incidents](../reference_branch_cleanup_incidents.md); native notes quoted in the smelt annex.
[workspace]: ../journal/2026/2026-11-01-author-workspace-rule-1372.md
[adoption]: ../journal/2026/2026-10-28-raid-b6aabf-worktree-adoption.md
[isolation]: ../journal/2026/2026-10-14-enterworktree-opt-in-dropped-1077.md
[push]: ../journal/2026/2026-10-30-push-by-commit-id-exit-code-1366.md
[copy]: ../journal/2026/2026-11-05-t1406-worktree-copy-review.md
[stranded]: ../journal/2026/2026-11-07-molt-stranded-ticket-branches.md
[orphan]: ../journal/2026/2026-11-04-t1444-orphaned-worktree-rescue.md
[f7aa]: ../journal/2026/2026-11-10-raid-f7aac3-staging-recognition-and-receipts.md
[1500]: ../journal/2026/2026-11-10-raid-91a35c.md
[ce1c]: ../journal/2026/2026-11-10-roar-raid-ce1c5a-raid-land-nested-worktree.md
[2358]: ../journal/2026/2026-11-09-roar-pr2358-interface-context-ceiling.md
[tmpg]: ../journal/2026/2026-11-08-tmp-guard-arena-misfires-and-panel-purge.md
[632b]: ../journal/2026/2026-11-09-raid-632b19-wave2-projects-untrack.md
[4afd]: ../journal/2026/2026-11-09-raid-4afdb3-post-skill-gaze-close.md
[1478]: ../journal/2026/2026-11-09-1478-fanout-claims-rollout.md
[adb6]: ../journal/2026/2026-12-02-raid-adb67b-padme-day.md
[2f4a]: ../journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md
[guic]: ../journal/2026/2026-11-12-guichet-design-red-team-to-c1.md
[d24f]: ../journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md
[hk]: ../journal/2026/2026-12-04-roar-housekeeping-sweep.md
[9b9a]: ../journal/2026/2026-11-26-raid-9b9a7a-replicate.md
[5b23]: ../journal/2026/2026-12-06-raid-5b2305-padme-host-probe.md
- Off the page, in their episodes: autosave prompt (PR 2130) [workspace], unchained add locking the spawner's tree [adoption], GC lazy cwd reads (PR 1583), ten draft branches deleted outright on the author's ruling [hk].

## Fallback
