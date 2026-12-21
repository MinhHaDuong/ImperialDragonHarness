# Site practice: CI, the test suite and the doctors

All timings are padme (32 cores, shared with parallel sessions and arena coders).

## Current guidance

- **Gate speed.** `make check` and `make check-fast` take `-n N` from `scripts/pytest_workers.py` (2..24); check-fast ~6-7 s warm (PR 2441); `make check` median 41 s (2026-11-10); after-merge pytest 44-52 s late November [visit][source18]; [96ff][d471]. CPU sharing is a hypothesis.
- **Testing doctor** (`/test-doctor`): author-called; probes one at a time. Revisit after ~30 sessions: check-fast median near 10 s; a fast-tier flake reruns at `IDH_TEST_WORKERS=0`; a ~181 s wait cluster in coder worktrees is unexplained [visit][source18]. Smart-testing helper retired; testmon only on the author's word [source2].
- **CI install.** `astral-sh/setup-uv` then `uv sync --locked`; `ubuntu-latest` ships no uv/ruff/pytest (recheck at 26.04) [source7]. `scripts/local-ci.sh` is not `make check`; `scoped-check.py` errors here (no `.idh-checks.json`) [source8][source19]. A docs-only diff's touched selection reads `none/fallback none/skipped`: not a pass [96ff].
- **After-merge red.** Read `.git/idh/after-merge.log` and the runner's `/proc/<pid>/environ` before blaming main. The detached runner inherits the mover's environment: TMPDIR (dropped by PR 2362) and PATH (padme's non-interactive shell lacked uv; the hook adds `~/.local/bin`, PR 2658) [source20][adb6]. A red with `gh` timing out at 5 s could not open its ticket; the next tip passed, cause not isolated [adb6].
- Tests that drive a red run set `IDH_NO_POPUP` by an autouse fixture only; base sent 22 real popups (PR 2489) [004d]. Tests asserting git output pin `LC_ALL=C`: the host locale is French (PR 2628) [1618]. check-fast misses `test_skill_reference_pointers`; `make check` caught it (PR 2691) [6a5c].

## Hazards

- `TMPDIR` inside a worktree: five "outside a git repository" tests fail [1483][source21]; a `make check` hung at ~99% for 20 min, one worker spinning (`test_review_trajectory.py::test_unreadable_repo_is_not_checked`, 0 s default vs 90 s timeout) [2b68]; recurred in raid 96ff36 [96ff]. On December 13 the same setup stalled for over four minutes at 99%. The default passed in 50 s [health]. Hunt § Worktree now keeps the default `TMPDIR` for tests ([ticket 1659](../../tickets/closed/1659-hunt-tmpdir-recipe-against-observed-test.erg)).
- **Test scratch (1665, 2026-12-14).** The author approved default tool locations in #2767 [scratch]. The gate keeps test scratch outside Git [pool]. Both merge stages check the worktree parent and pass a clean temporary environment to checks and version probes. Pytest checks overrides before clearing `--basetemp`. Its private pool keeps three recent numbered runs by default. In a disposable pool, a live run kept its marker through five overlapping short runs. A mode-000 fixture denied access and later left a `garbage-*` directory with cleanup warnings. Isolation keeps such residue outside checkouts. Interruption can leave files and a lock, and pytest treats locks older than three days as stale.
- Sandboxed runs fail socket fixtures; the same target passes elevated [96ff][1580].
- Live Zotero tests skip in every gate; run them with `DISPLAY=:0` before landing `scripts/zotero.py` [source22].
- Flakes, cause not established: pool/kill-group tests, two `idh` lifecycle tests [source11]; a guard pgrep [source23]; a 9-min stall at 98% [source24]. Killed runs leave `idh-tracked-*`, below the floor [source15]. run_pool's 127-return race remains [source10].
- Under a Linux subreaper, #2785 reproduced a kill-group failure with a zombie child. The revised test failed when the final group kill was disabled. The original log lacks child state, so its cause remains open [dec21].

## Open questions

- Forge ruleset still seven required checks? Unverified. Verify-gate ran pytest twice on a project with no declared check set (cadens PR 63) [source17].

## Sources

[health]: ../journal/2026/2026-12-13-roar-raid-e18451-health-actor-and-tmpdir.md
[scratch]: ../journal/2026/2026-12-17-scratch-review.md
[pool]: ../journal/2026/2026-12-14-raid-5bf4d1-cleanup-and-test-scratch.md
[dec21]: ../journal/2026/2026-12-21-raid-181493.md

- Carried claims and adapted native provenance: [accepted sixth report](../smelts/2026-11-01-sixth-smelt.md), [fifth native annex](../smelts/2026-10-30-fifth-smelt-native-notes.md), and [sixth native annex](../smelts/2026-11-01-sixth-smelt-native-notes.md).

- Provenance: [source inventory](../../design/memory-v8/source-inventory.md); revisions in [source-revisions.tsv](../../design/memory-v8/source-revisions.tsv).
- [Suite economics](../journal/2026/2026-10-02-session-suite-economics.md); [PR #1245](../journal/2026/2026-10-07-pr1245-forced-gaze-stuck-ci-merge.md); [1082](../journal/2026/2026-10-10-merge-script-ci-refusal-and-ticket-1082.md)
- [Doctors landing](../journal/2026/2026-10-27-harness-doctor-and-project-coherence.md); [1240](../journal/2026/2026-10-27-harness-doctor-idh-root-paragraph-1240.md); [rename](../journal/2026/2026-10-27-test-doctor-rename-1228.md); [wall time](../journal/2026/2026-10-27-trace-wall-time-pr1722.md); [yawn](../journal/2026/2026-10-27-yawn-to-rest-pr1782-pr1789.md); [practice](../journal/2026/2026-10-28-doctor-practice-and-catalog-links.md); [triage](../journal/2026/2026-10-29-harness-doctor-triage.md); [1088](../journal/2026/2026-10-12-local-ci-wrap-up-inefficiency.md)
- [1419 closure](../../tickets/closed/1419-after-merge-red-39718125e6a6.erg) (named cause caller-reported, not re-isolated); [2362/2370 landed](../journal/2026/2026-11-10-roar-pr2362-pr2370-false-red-ended.md).
[diagnostics]: ../journal/2026/2026-11-07-raid-train-controls.md

[source1]: ../journal/2026/2026-10-29-test-doctor-gate-contention.md
[source2]: ../journal/2026/2026-10-21-pulse-gate-wall-time.md
[source3]: ../journal/2026/2026-10-30-test-doctor-reruns-probe-1367.md
[source7]: ../journal/2026/2026-10-30-python-tool-baseline-github-runner.md
[source8]: ../journal/2026/2026-10-06-local-ci-act-equivalence.md
[source10]: ../journal/2026/2026-10-31-t1396-run-pool-throttle.md
[source11]: ../journal/2026/2026-10-28-after-merge-red-1322-cleared.md
[source12]: ../journal/2026/2026-10-31-t1396-session-identity-leak.md
[source14]: ../journal/2026/2026-10-21-velocity-scan-stale-baseline.md
[source15]: ../journal/2026/2026-10-21-pulse-testing-expert-1541.md
[source16]: ../journal/2026/2026-10-31-t1381-result-names-checks.md
[source17]: ../journal/2026/2026-10-31-monitoring-and-data-locations.md
[source18]: ../journal/2026/2026-11-10-test-doctor-check-fast-workers.md
[source19]: ../journal/2026/2026-11-09-raid-1488-single-ticket.md
[source20]: ../journal/2026/2026-11-09-weekly-ticket-audit-and-false-red.md
[source21]: ../journal/2026/2026-11-09-raid-1483-paper-skill.md
[source22]: ../journal/2026/2026-11-10-roar-raid-13f6d8-zotero-attach-licence-and-embedded-title.md
[source23]: ../journal/2026/2026-11-10-roar-raid-ce1c5a-raid-land-nested-worktree.md
[source24]: ../journal/2026/2026-11-10-raid-f7aac3-staging-recognition-and-receipts.md
[96ff]: ../journal/2026/2026-11-27-roar-raid96ff36-cumulative-replication.md
[d471]: ../journal/2026/2026-11-30-raid1593-1599-delivery.md
[adb6]: ../journal/2026/2026-12-02-raid-adb67b-padme-day.md
[004d]: ../journal/2026/2026-11-13-roar-raid-004d93-test-popups-opt-out.md
[1618]: ../journal/2026/2026-11-30-roar-t1618-replicate-findings-15-26.md
[6a5c]: ../journal/2026/2026-12-04-raid-6a5c99-receive-three-tickets.md
[2b68]: ../journal/2026/2026-11-13-roar-raid-2b6800-review-notes-deleted-base.md
[1580]: ../journal/2026/2026-11-27-raid1580-report-contracts.md
- Off the page, in their episodes: the act/`-j` details [source8], `close-and-clean.sh:67` consider [source16], the after-merge criterion rewording (PR 2370) [source20], the run_pool pid fix (PR 2105), the session-identity strip (PR 2097) [source12], `--watch` on a stuck check [source14], the FIFO probe hang [diagnostics], skill-card size counting only once tracked [source15], the reruns probe (0 red in 7 days) [source3], gaze wall time as model turns (~67 s orchestrator, derived) [source17].

## Fallback
