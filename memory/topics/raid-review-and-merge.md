# Site practice: raids, review and merging

Authority: merge, gaze, raid, verify-gate and `rules/workflow.md`.
Rulings: [User rulings][source1]. Tags refer to source episodes.

## Current guidance

- Bookkeeping has mechanical checks and no test suite; full tier has gaze then verify-gate APPROVED; the full suite follows on main, red is ticketed [opt][flows]. Before a close, grep `memory/` and `design/` for the ticket's open path (1506) [morn].
- Claims parse literally: close claims use a `**Ticket:**` line; a filing names its ticket on a Refs line; prose "Closes ticket 1618" is no claim; `raid_land.py` refused a short `**Ticket:** 1626` until given the path [filing][2351][1618][5930]. `--ruled-claims` must equal the body's claims [829e]. For a single short claim, `forge.py normalize-claims` writes and reads back the path [claims]. Ticket-only PRs go to merge at once. Verify-gate needs `repo=` [1618].
- Gate records bind base and head. A sibling merge can stale the verdict [2402], [45e1]. Rebase before each gate (`rules/git.md`). After a push, stale setup persisted until local and forge heads agreed [scratch]. A full-tier change after REVIEWED, even a test, makes the gate refuse without a round until a narrow gaze covers it (2492) [2492]. A deleted base ref refuses with a pointer to `--base-ref` (1548) [2b68].
- Raid Phase 2: per-ticket reimagine at the lead's judgment; the Blind-Spot pass always runs (author, 1417). It changed most plans: a closed ruling deciding the outcome (1448 for 1549), deleted-base paths, a replay, checkpoint record conflicts [2f4a][2b68][6a5c][d24f]. A plan figure from one series was wrong for the store (1648 then 1653); a fix tested on invented fixtures matched no real command: real cases became fixtures [6a5c][1653].
- **Receiving another project's ticket**: receiving Imagine with four premise checks, a ticket-only receipt PR before execution, sender branches preserved; a harness ticket whose work lives elsewhere was re-ticketed there after the author asked why (1552) [1552][1575]. The author kept the status quo plus owner wake (`filed from` log), premise check at pickup and parked askers (1544, PRs 2494-2497); doctor revisit at 20 foreign tickets or 2026-12-25 [tri][xobs]. Pickup corrected filed premises in 1548, 1549, 1624, 1648 and 1658 [2b68][2f4a][1624][1231][5b23].
- Gaze of gate, merge or review machinery plans an other-family seat (`decorrelation.md`); family is a preference [xfam]. A seat that fails to start leaves a self-only answer: rerun [f7aa]. Review's bar is fixed before rounds; a third fix round is the author's; the fix-and-regate breaker parked a doc-only fix, and the author then ruled "KISS and drop" [cost][fc18]. Gaze rounds kept finding neighbouring gaps until the lifecycle was a state table [guic].
- Record `writer:` on notes before `raid_land.py`; without it the landing prints `attribution: not derivable: writer` and the record is written at roar or not at all [88e7][61f5].
- Verify-gate rules NEEDS-AUTHOR on a conversation-only ruling; a PR comment quoting the turns settled 2442 [2442].

## Hazards

- The classifier refused gated `raid_land.py` landings as "Merge Without Review" irregularly: refused with gaze and gate in the same session (2464, 2492), unrefused elsewhere, same-session gaze and gate included (2402, 2428, 2436, 2489, 2633 with no "Land", 2675, 2714); a delegate's merge over NEEDS-AUTHOR was refused (cfh 2429). Each ran after the author typed "land <PR>". The "Harness Gated Merge" allow rule is in settings; its effect is not established [gui][2492][004d][doc][1624][5c2a][ce1c][61f5][f6eb][5b23].
- Piped exit codes pushed a half rebase; a rebase replays annotation commits [fold][1483]. Automatic approval refused a cross-project branch without explicit authorization; nothing retried [1580].

## Open questions

See the memory page for attribution gaps. Gaze setup/closing consumed ~42%; faster orchestration awaits arena data.

## Sources

[claims]: ../journal/2026/2026-12-18-pr2772-normalize-claims-forge-verb.md
[scratch]: ../journal/2026/2026-12-17-scratch-review.md

- Provenance: [source inventory](../../design/memory-v8/source-inventory.md); revisions in [source-revisions.tsv](../../design/memory-v8/source-revisions.tsv).
- Carried from the previous page, still in their episodes: seat parsing and reach lines [bdf7], local family from the grid row [f3ac], forged headless header [2102], headless Codex stdin [d225], reroll ancestry and delta gaze [3d5ae7], branch gaze carry-over [carry], long tails and contract greps [vel][29bf], moved head and forge lag [eve][1302], verify-gate repo/session [1634], forced notes rewind [1366], foreign-cwd PR resolution [hunt], unexplained full-suite failures [eve], auto-merge delay [cat], historical reruns [1303][roster].
[opt]: ../journal/2026/2026-10-27-raid-optimistic-merge-afternoon.md
[flows]: ../journal/2026/2026-10-28-review-gate-flows-pr1863.md
[1316]: ../journal/2026/2026-10-28-erg-close-hand-recipe-dropped-ticket.md
[1246]: ../journal/2026/2026-10-27-raid-sitrep-ticket-1246.md
[cost]: ../journal/2026/2026-10-27-review-cost-raid-and-redesign.md
[1303]: ../journal/2026/2026-10-28-raid-1303-pr1862.md
[roster]: ../journal/2026/2026-10-28-raid-534413-wait-roster-pr1927.md
[29bf]: ../journal/2026/2026-10-29-raid-29bf18-gaze-close-and-deletion-path.md
[d225]: ../journal/2026/2026-10-30-raid-d2253c-gaze-seat-evidence.md
[vel]: ../journal/2026/2026-10-21-velocity-raid-1167-1169.md
[eve]: ../journal/2026/2026-10-26-evening-review-ceremony.md
[1302]: ../journal/2026/2026-10-28-raid-1302-1306-wrapup.md
[1634]: ../journal/2026/2026-10-23-review-merge-1634-1635.md
[fold]: ../journal/2026/2026-10-21-gate-on-folds-and-wall-down.md
[1366]: ../journal/2026/2026-10-30-gate-record-lost-shared-ref-rewind-1366.md
[hunt]: ../journal/2026/2026-10-27-hunt-phases-1235-override-merge.md
[prem]: ../journal/2026/2026-10-29-ready-ticket-review-premise-check.md
[cat]: ../journal/2026/2026-10-19-catalog-grouping-and-merge-delay.md
[xfam]: ../journal/2026/2026-10-31-cross-family-gate-dropped.md
[bdf7]: ../journal/2026/2026-11-01-raid-bdf7dd-2fb774-seat-parsing.md
[f3ac]: ../journal/2026/2026-10-31-raid-f3ac96-seat-identity.md
[2102]: ../journal/2026/2026-10-31-t1396-seat-forgery-regression.md
[3d5ae7]: ../journal/2026/2026-10-31-raid-3d5ae7-skill-case-notes.md
[dd72]: ../journal/2026/2026-10-31-raid-dd72df-t1402.md
[late]: ../journal/2026/2026-11-01-raid-1f0534-late-merges.md
[filing]: ../journal/2026/2026-11-05-pr2223-filing-pr-ticket-line-parsed-as-close-claim.md
[carry]: ../journal/2026/2026-10-30-raid-0da24b-scrub-fields-and-review-carry-over.md
[train]: ../journal/2026/2026-11-07-raid-train-controls.md
[morn]: ../journal/2026/2026-11-10-roar-morning-landings-1369-1417-1465-1504-1505-1506.md
[2351]: ../journal/2026/2026-11-09-roar-pr2351-government-cooldown-review.md
[829e]: ../journal/2026/2026-11-09-raid-829e9e-native-store-prune.md
[2402]: ../journal/2026/2026-11-10-roar-pr2402-codex-reader-raid-3429da.md
[3429]: ../journal/2026/2026-11-10-roar-pr2407-pi-reader-raid-626455.md
[45e1]: ../journal/2026/2026-11-10-roar-raid-45e130-fleet-audit-trace-runtimes.md
[1479]: ../journal/2026/2026-11-09-raid-1479-pin-moved-during-gate.md
[88e7]: ../journal/2026/2026-11-09-raid-88e70d-blind-spot-exit-check.md
[632b]: ../journal/2026/2026-11-09-raid-632b19-wave2-projects-untrack.md
[1488]: ../journal/2026/2026-11-09-raid-1488-single-ticket.md
[4afd]: ../journal/2026/2026-11-09-raid-4afdb3-post-skill-gaze-close.md
[91a3]: ../journal/2026/2026-11-10-raid-91a35c.md
[13f6]: ../journal/2026/2026-11-10-roar-raid-13f6d8-zotero-attach-licence-and-embedded-title.md
[2378]: ../journal/2026/2026-11-10-roar-pr2378-reach-tail-raid-6ee79f.md
[ce1c]: ../journal/2026/2026-11-10-roar-raid-ce1c5a-raid-land-nested-worktree.md
[f7aa]: ../journal/2026/2026-11-10-raid-f7aac3-staging-recognition-and-receipts.md
[1495]: ../journal/2026/2026-11-09-roar-1495-gc-reclaim-third-round.md
[a8b3]: ../journal/2026/2026-11-09-roar-raid-a8b3e4-gate-cleanup-and-publist.md
[2442]: ../journal/2026/2026-11-10-pr2442-gate-needs-author-on-conversation-ruling.md
[5c2a]: ../journal/2026/2026-11-09-roar-raid-5c2a37-landing-and-doudou-control.md
[2397]: ../journal/2026/2026-11-10-roar-pr2397-audit-names-runtimes-read.md
[1483]: ../journal/2026/2026-11-09-raid-1483-paper-skill.md
[2365]: ../journal/2026/2026-11-10-roar-pr2365-context-length-design-note.md
[61f5]: ../journal/2026/2026-11-10-raid-61f50c.md
[5930]: ../journal/2026/2026-12-02-raid-5930f3-sol-6-2-relabel.md
[1618]: ../journal/2026/2026-11-30-roar-t1618-replicate-findings-15-26.md
[2492]: ../journal/2026/2026-11-13-roar-pr2492-doifetch-pin-v0-4-0.md
[2b68]: ../journal/2026/2026-11-13-roar-raid-2b6800-review-notes-deleted-base.md
[2f4a]: ../journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md
[6a5c]: ../journal/2026/2026-12-04-raid-6a5c99-receive-three-tickets.md
[d24f]: ../journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md
[1653]: ../journal/2026/2026-12-04-raid-6a5c99-1653-inline-timeout.md
[1552]: ../journal/2026/2026-11-25-roar-1552-replicate-decomposition.md
[1575]: ../journal/2026/2026-11-27-raid1575-receiving.md
[tri]: ../journal/2026/2026-11-12-guichet-triage-trial.md
[xobs]: ../journal/2026/2026-11-13-cross-repository-observation.md
[1624]: ../journal/2026/2026-12-04-roar-1624-check-staging-sqlite.md
[1231]: ../journal/2026/2026-12-04-1231-replay-corrects-1648-premise.md
[5b23]: ../journal/2026/2026-12-06-raid-5b2305-padme-host-probe.md
[f6eb]: ../journal/2026/2026-12-03-raid-f6eb95-replicate-data-forensics.md
[fc18]: ../journal/2026/2026-12-03-raid-fc18a7-replicate-makefile.md
[guic]: ../journal/2026/2026-11-12-guichet-design-red-team-to-c1.md
[gui]: ../journal/2026/2026-11-12-guichet-1541-publish-notes-collection.md
[004d]: ../journal/2026/2026-11-13-roar-raid-004d93-test-popups-opt-out.md
[doc]: ../journal/2026/2026-12-01-roar-replicate-doctor-1621.md
[1580]: ../journal/2026/2026-11-27-raid1580-report-contracts.md
- Off the page, in their episodes (2026-11-10 page): `raid_land.py` staging both sides of a close [1316], stale records after a close commit [1246], WAVE_BASE ancestry [1483], premise rechecks 4/9 [prem][a8b3], the +0.28 findings/seat estimate, Codex seat identity [45e1], coder skipping hunt's worktree [13f6], restricted-access notes [train], forced notes rewind [1366], foreign cwd [hunt], hunt adopting another session's tree [late], two wave PRs sharing a rebased annotation commit [45e1]. November replicate raids (receipts, parked receivers, step clocks): [ebfa](../journal/2026/2026-11-26-raid-ebfa91-confirmation-identification.md), [menus](../journal/2026/2026-11-27-raid-ebfa91-probe-menus.md), [542d](../journal/2026/2026-11-27-raid542dcd-pilot-findings.md), [rul](../journal/2026/2026-11-27-roar-1575-author-rulings.md), [96ff](../journal/2026/2026-11-27-roar-raid96ff36-cumulative-replication.md), [1600](../journal/2026/2026-11-29-roar-raid1600-parallel-handoffs.md), [d471](../journal/2026/2026-11-30-raid1593-1599-delivery.md), [1567](../journal/2026/2026-11-26-raid-1567-selected-target.md), [5f40](../journal/2026/2026-11-26-raid-5f403d-replicate-evidence.md), [8484](../journal/2026/2026-11-26-raid-8484af-auto-disabled.md), [9b9a](../journal/2026/2026-11-26-raid-9b9a7a-replicate.md), [rec](../journal/2026/2026-12-02-replication-review-record.md).

Also examined, no claim kept: [1390 evidence](../journal/2026/2026-10-14-pr1390-review-evidence.md), [healthcheck](../journal/2026/2026-10-15-morning-healthcheck-merges-ticket-revalidation.md), [1456](../journal/2026/2026-10-19-pr1456-review-and-attribution.md), [1150](../journal/2026/2026-10-20-raid-1150-and-1146-integration.md), [1153 stack](../journal/2026/2026-10-21-1153-stack-landed.md), [waits](../journal/2026/2026-10-21-await-external-probes.md), [1170](../journal/2026/2026-10-21-raid-1170-1173-1175.md), [stack](../journal/2026/2026-10-21-raid-stack-and-merge-helper.md), [1212](../journal/2026/2026-10-26-raid-1212-1211-1221-1219-1220-1215.md), [capture-pr](../journal/2026/2026-10-27-capture-pr-and-merge-commit-attribution.md), [1732](../journal/2026/2026-10-27-erg-sync-molt-step-1732.md), [1214](../journal/2026/2026-10-27-raid-1214-1218-waiting-follies.md), [1841](../journal/2026/2026-10-27-roar-1841-watchlist-closures.md), [run-pool](../journal/2026/2026-10-31-t1396-run-pool-throttle.md), [wrapup](../journal/2026/2026-11-01-raid-1f0534-wrapup.md), [wave 3](../journal/2026/2026-11-01-raid-1f0534-wave3-pi-agents.md), [1307](../journal/2026/2026-10-28-raid-1307-1308-pr1874-pr1876.md), [1136](../journal/2026/2026-10-20-raid-1136-1137-1126-and-1100-split.md), [1309](../journal/2026/2026-10-29-tracker-1309-closed.md), [t1396](../journal/2026/2026-10-31-t1396-session-identity-leak.md), [t1381](../journal/2026/2026-10-31-t1381-result-names-checks.md), [identity](../journal/2026/2026-11-05-pr2217-attribution-capture.md), [1485](../journal/2026/2026-11-09-1485-mission-skill-hunt.md), [fc10](../journal/2026/2026-11-10-raid-fc1083-doifetch-pin-v0-3-0.md), [2418](../journal/2026/2026-11-10-roar-pr2418-zotero-statements-ticket-1514.md), [075f](../journal/2026/2026-11-10-roar-raid-075fa8-one-roots-definition.md).
Previous page's 2026-10-02 to 10-15 episodes are in git: `git show HEAD:memory/topics/raid-review-and-merge.md`.

[source1]: user-rulings.md

## Fallback
