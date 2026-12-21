# raid — cases
Updated: 2026-12-21 · authority: current raid skill; cases remain dated observations

## Blind-Spot found what the plan missed — 2026-11-09/12-04
Context: leads skipped or trusted the per-ticket reimagine. What happened: the pass found a stranding exit check (88e70d), a path a literal grep missed (632b19), closed ticket 1448 deciding 1549's outcome as refusal (2f4a88), and five record conflicts for the 1650 checkpoint (d24f16). Reaction: findings went into the executors' briefs before execution. Source: memory/journal/2026/2026-11-09-raid-88e70d-blind-spot-exit-check.md; memory/journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md; memory/journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md.
In #2770 the same pass found ten heading variants and stray prose IDs (memory/journal/2026/2026-12-18-raid-8c197a-tracker-children-list.md).
Use: include real examples from the receiving store in the executor brief.

## Plan figure from one series, fix on invented fixtures, 1648 and 1653 — 2026-12-04
What happened: 1648 merged on "0 of 2032 untimed calls past 300 s", from one arena series; the full replay found 11 legitimate calls of 601-1205 s. The first 1653 fix passed tests on invented commands and matched none of the real ones (`cd <worktree> && timeout N`). Reaction: the real commands became fixtures (3 red, then green); the gate replayed all 19. Source: memory/journal/2026/2026-12-04-raid-6a5c99-1653-inline-timeout.md; memory/journal/2026/2026-12-04-1231-replay-corrects-1648-premise.md.
Use: check a plan figure's population, and test on real cases when they exist.

## Coders worked in the session worktree — 2026-11-10, 2026-12-02
What happened: the 1511 coder committed on the raid's session branch; in raid adb67b two wave-2 coders inherited the session worktree as cwd, and 1642's `git add -A` swept 1641's staged edit. Reaction: commits moved to own branches and trees before gating. Source: memory/journal/2026/2026-11-10-roar-raid-13f6d8-zotero-attach-licence-and-embedded-title.md; memory/journal/2026/2026-12-02-raid-adb67b-padme-day.md.
Use: check each coder's worktree and branch before gating.

## Shared annotation commit split the wave, PRs 2423 and 2424 — 2026-11-10
What happened: two executors forked from one annotation commit; the second PR conflicted and its rebase voided the gaze. Raid d24f16 landed annotations first as ticket-only PR 2699, and its waves landed cleanly. Source: memory/journal/2026/2026-11-10-roar-raid-45e130-fleet-audit-trace-runtimes.md; memory/journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md.
Use: land annotations as their own ticket-only PR before forking.
