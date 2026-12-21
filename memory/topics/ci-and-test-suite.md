# CI and test diagnosis

## Current guidance

- After a red merge, start with `.git/idh/after-merge.log`. Check the runner’s PATH and temporary directory without dumping its environment. The detached runner inherited both. The hook now drops TMPDIR and adds `~/.local/bin`. A forge timeout can prevent filing the failure [source20], [adb6].
- `make check-fast` misses reference checks. `make check` caught a broken skill pointer. Local CI runs a different selection. Here `scoped-check.py` lacks a manifest, and an empty docs selection proves nothing [6a5c], [source8], [source19], [96ff].
- Test-doctor runs on request, one probe at a time. Rerun a fast-tier flake serially with `IDH_TEST_WORKERS=0`. Worker selection is in `scripts/pytest_workers.py`. Testmon needs author direction [source18], [source2].

## Hazards

- Leave tool-managed temporary files at their defaults. A worktree TMPDIR broke outside-repository tests and stalled a worker near completion. Both gate stages isolate scratch. Pytest checks overrides before clearing `--basetemp`. Unreadable fixtures and interrupted runs can leave debris or locks. Pytest treats locks older than three days as stale [2b68], [health], [pool], [scratch].
- The suite suppresses real failure popups via `IDH_NO_POPUP`. Pin `LC_ALL=C` for Git output on French hosts. Socket fixtures failed in the sandbox and passed outside it [004d], [1618], [1580].
- Live Zotero checks skip in gates. Changes to `scripts/zotero.py` need the live run with `DISPLAY=:0` [source22]. After a reinstall, check for Xvfb and LaTeX before comparing skip counts [health].

## Open questions

The subreaper reproduction found a zombie child. The original kill-group log lacks child state [dec21]. The exit-127 race, slow worker waits, duplicate pytest on an undeclared check set, and current forge check requirements remain unverified [source10], [source18], [source17].

## Sources

[Tenth smelt retirements](../journal/2026/2026-12-21-tenth-smelt-retirements.md)

[source20]: ../journal/2026/2026-11-09-weekly-ticket-audit-and-false-red.md
[adb6]: ../journal/2026/2026-12-02-raid-adb67b-padme-day.md
[6a5c]: ../journal/2026/2026-12-04-raid-6a5c99-receive-three-tickets.md
[source8]: ../journal/2026/2026-10-06-local-ci-act-equivalence.md
[source19]: ../journal/2026/2026-11-09-raid-1488-single-ticket.md
[96ff]: ../journal/2026/2026-11-27-roar-raid96ff36-cumulative-replication.md
[source18]: ../journal/2026/2026-11-10-test-doctor-check-fast-workers.md
[source2]: ../journal/2026/2026-10-21-pulse-gate-wall-time.md
[2b68]: ../journal/2026/2026-11-13-roar-raid-2b6800-review-notes-deleted-base.md
[health]: ../journal/2026/2026-12-13-roar-raid-e18451-health-actor-and-tmpdir.md
[pool]: ../journal/2026/2026-12-14-raid-5bf4d1-cleanup-and-test-scratch.md
[scratch]: ../journal/2026/2026-12-17-scratch-review.md
[004d]: ../journal/2026/2026-11-13-roar-raid-004d93-test-popups-opt-out.md
[1618]: ../journal/2026/2026-11-30-roar-t1618-replicate-findings-15-26.md
[1580]: ../journal/2026/2026-11-27-raid1580-report-contracts.md
[source22]: ../journal/2026/2026-11-10-roar-raid-13f6d8-zotero-attach-licence-and-embedded-title.md
[dec21]: ../journal/2026/2026-12-21-raid-181493.md
[source10]: ../journal/2026/2026-10-31-t1396-run-pool-throttle.md
[source17]: ../journal/2026/2026-10-31-monitoring-and-data-locations.md

## Fallback
