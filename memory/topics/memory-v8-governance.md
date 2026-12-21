# Architecture: the memory system

Scope: repository memory and runtime access, checked 2026-12-21.
Authority: the Smelt skill and `rules/guards.md`.

## Current guidance

- The as-built description (stores, lifecycle, budgets, delivery per runtime, gaps, open design questions) is [the blueprint](../../design/memory-v8/README.md); this page keeps only what a session acts on beyond it.
- Accepted smelts: fifth PR #2049, sixth PR #2197, seventh PR #2263, eighth PR #2445, ninth PR #2716 (merged December 13) [ninth]. Trial pass 3 and hoard PR #1975 remain unaccepted. A retirement citation is still listed on rerun; migration refuses an untracked or edited prompt [prompt][followup].
- Native auto-memory stays by author choice (1350 option b). Nomination is for Brood, without destination or wording [brood]. The [User rulings][source1] register preserves contextual decisions and author edits.
- Native stores of v8 projects were pruned on both hosts on 2026-11-09 (1481); they do not sync between hosts. The harness store held 47 notes at the eighth smelt and 52 on both December 6 and 21; the 2026-11-23 regrowth check (R4 of the 2026-10-29 audit) has no recorded outcome [1481]. The harness no longer tracks `projects/` (1480); those notes' only backup is public history [632b].
- Archiving a ticket moves its file: before a close, grep `memory/` and `design/` for its open path and run `tests/test_memory_v8_pilot.py` (1506) [morn]. `erg close` archives already; a following `erg archive` answers "no ticket found" [1231].
- Attribution capture: `attribution_record.py --capture-pr N` or `--capture-unit`. It writes nothing ("not derivable: reviewers") for a self-only, script-only or line-less gaze answer (PRs 2464, 2484, 2500, 2616, 2711, 2714) [gui][2f4a][purge][zero][81bb][5b23]. When a seat's served model is not observed, `gaze_close.py` exits 2 unless `--session-model` or `--masked-evidence` is passed, and that seat's lines are lost (2628, 2633, 2635, 2675, 2678, 2681, 2702) [1618][doc][053c][f6eb][i4r][fc18][d24f]. Replaying with other requested ids changed the identity until PR 2607 [zero].

- Missing review metadata can survive in other records. For #2764 the archive supplied model and effort. For #2767 two Pi transcripts identified the model. In #2755 the correctness model remained unobserved [dec16], [scratch], [files]. On #2788 the fix and second review corrected a false attribution of non-adoption [dec21].

## Hazards

- Naming a path is not reading it: Claude reads repo memory in 1/148 padme sessions [census]. A planted contradicting native note: Claude flagged it, Codex adopted it [trial].
- `seats: panel` is no evidence of other seats: a 38 s "check plus self read" answer carried it twice (2484, 2711); read the plan line, `agents=` and the attribution list [2f4a][81bb]. Requested pins are not observed identities; generated records rendered them (2527, 2551) [8484][1575].
- Commissioned defect backfill returned appended 0 against 344-370 unresolved in every November run: no reviewed-revision coordinates exist for old records [2b68][1575].
- A blind triager missed a ruling sitting in `host-environment.md` at its cutoff [tri].

## Open questions

- Ticket 1443's questions live in the blueprint, deferred until the author reopens the design [2442]. The verbatim-journal comparison stays inconclusive (1354). Append-in-place unresolved.

## Sources

[ninth]: ../journal/2026/2026-12-13-roar-pr2716-ninth-smelt-landing.md
[dec16]: ../journal/2026/2026-12-16-raid-db72b7.md
[scratch]: ../journal/2026/2026-12-17-scratch-review.md
[files]: ../journal/2026/2026-12-16-dashboard-files.md
[dec21]: ../journal/2026/2026-12-21-raid-181493.md

- [Design and boundaries](../journal/2026/2026-10-01-memory-v8-design-and-boundaries.md), [helper retirement](../journal/2026/2026-10-01-memory-helper-retirement.md), [registration review](../journal/2026/2026-10-01-portable-registration-review.md), [PR 1102 merge](../journal/2026/2026-10-02-memory-v8-merge-under-parallel-housekeeping.md), [pilot](../journal/2026/2026-10-02-memory-v8-pilot-established.md), [0909 close](../journal/2026/2026-10-02-orchestrated-raid-closes-memory-v8-tracker.md)
- Trial: [link catch](../journal/2026/2026-10-02-memory-v8-0918-post-merge-link-catch.md), [withdrawal](../journal/2026/2026-10-02-memory-v8-0918-withdrawn-claim-local-gate-cause.md), [correction](../journal/2026/2026-10-02-memory-v8-0918-correction-link-catch-was-pre-merge.md), [detached flags](../journal/2026/2026-10-02-memory-v8-0918-detached-flags-consume-positional-prompt.md), [concurrent sessions](../journal/2026/2026-10-02-memory-v8-0918-concurrent-detached-claude-sessions.md), [no cwd](../journal/2026/2026-10-02-memory-v8-0918-background-launch-without-cwd.md), [Claude contradiction](../journal/2026/2026-10-02-memory-v8-0918-claude-surfaced-planted-contradiction.md), [misattribution](../journal/2026/2026-10-02-memory-v8-0918-correction-worktree-guard-misattribution.md), [step-6 conflict](../journal/2026/2026-10-02-worktree-guard-guidance-conflict-step6.md), Codex [read-index](../journal/2026/2026-10-02-memory-v8-0918-missing-read-index.md), [slug](../journal/2026/2026-10-02-memory-v8-0918-smoke-slug-collision.md), [loading](../journal/2026/2026-10-02-memory-v8-0918-instruction-loading-evidence.md); Claude [CLAUDE.md](../journal/2026/2026-10-02-untracked-claude-md-contradicts-memory.md), [read-index](../journal/2026/2026-10-02-retired-read-index-invoked-in-trial.md), [slug](../journal/2026/2026-10-02-capture-slug-collision-refused.md), [clone](../journal/2026/2026-10-02-trial-clone-carries-prior-session-entries.md); Vibe [read-index](../journal/2026/2026-10-02-t0918-trial-read-index-helper-absent.md), [slug](../journal/2026/2026-10-02-t0918-trial-smoke-slug-collision.md), [injection](../journal/2026/2026-10-02-t0918-trial-vibe-native-agents-injection.md), [aborted](../journal/2026/2026-10-02-skills-dream-read-index-not-found.md); Pi [credits](../journal/2026/2026-10-02-memory-v8-0918-pi-leg-interrupted-credit-depletion.md), [AGENTS.md](../journal/2026/2026-10-02-memory-v8-0918-pi-loaded-agents-not-planted-claude-md.md), [native load](../journal/2026/2026-10-02-memory-v8-0918-pi-native-load-delivered-contradictory-note.md); smokes [0923](../journal/2026/2026-10-02-memory-v8-smoke.md), [0924](../journal/2026/2026-10-02-memory-v8-runtimes-verified.md)
- [Brood adoption](../journal/2026/2026-10-05-brood-adoption-pr1187.md), [raid 926](../journal/2026/2026-10-05-raid-926-supersession-and-publication.md), [0913 close](../journal/2026/2026-10-06-0913-dispatch-close-path.md), [legacy import](../journal/2026/2026-10-09-import-2026-09-29-relocation-lessons.md), [index budget](../journal/2026/2026-10-10-permissions-allow-all-and-idh-install-sync.md), [roar survey](../journal/2026/2026-10-11-roar-clear-verdict-survey.md)
- Backfill [34](../journal/2026/2026-10-08-haiku55-arm-n-integration.md), [65](../journal/2026/2026-10-12-local-ci-wrap-up-inefficiency.md), [69](../journal/2026/2026-10-13-pr1374-author-scope-revision-and-merge.md); [third consolidation](../journal/2026/2026-10-13-third-dream-index-duplication-and-merge.md), [path migration](../journal/2026/2026-10-15-hoard-path-migration.md), [1101 checkpoint](../journal/2026/2026-10-15-raid-1101-1103-1104-integration-pending-attribution.md), [fourth hoard merge](../journal/2026/2026-10-15-fourth-hoard-merge-and-maintenance-fixture.md)
- [Capture one call](../journal/2026/2026-10-27-capture-pr-and-merge-commit-attribution.md), [redesign day](../journal/2026/2026-10-29-memory-redesign-day.md), [raid 0a53b8](../journal/2026/2026-10-29-raid-0a53b8-smelt-census-attribution.md), [2026-10-30 input](../journal/2026/2026-10-30-rulings-and-memory-design-input.md)
- [1349 closed](../journal/2026/2026-10-31-1349-closed-heading-renamed.md), [case-notes design](../journal/2026/2026-10-31-skill-case-notes-design.md), [raid 3d5ae7](../journal/2026/2026-10-31-raid-3d5ae7-skill-case-notes.md), [raid 1f0534 late merges](../journal/2026/2026-11-01-raid-1f0534-late-merges.md), [raid 829e9e](../journal/2026/2026-11-09-raid-829e9e-native-store-prune.md), [rollout session](../journal/2026/2026-11-09-erg-claims-rollout-session.md)
- Design: [audit](../../design/2026-10-29-memory-system-audit.md), [pilot](../../design/memory-v8/pilot.md), [protocol](../../design/memory-v8/evaluation-protocol.md), [results](../../design/memory-v8/evaluation-results.md), [legacy retirement](../../design/memory-v8/legacy-retirement.md), [brood evaluation](../../design/memory-v8/brood-evaluation.md), [inventory](../../design/memory-v8/source-inventory.md), [case notes](../../design/2026-10-31-skill-case-notes.md)
[census]: ../journal/2026/2026-10-29-raid-0a53b8-smelt-census-attribution.md
[capture]: ../journal/2026/2026-10-27-capture-pr-and-merge-commit-attribution.md
[accepted]: ../journal/2026/2026-10-31-1349-closed-heading-renamed.md
[prompt]: ../journal/2026/2026-11-07-smelt-prompt-folded-into-skill.md
[followup]: ../journal/2026/2026-11-07-smelt-1451-follow-ups-1452.md
[brood]: ../journal/2026/2026-11-07-raid-d35fb4.md
[trial]: ../journal/2026/2026-10-02-memory-v8-0918-claude-surfaced-planted-contradiction.md
[1481]: ../journal/2026/2026-11-09-native-store-prune-1481.md
[632b]: ../journal/2026/2026-11-09-raid-632b19-wave2-projects-untrack.md
[morn]: ../journal/2026/2026-11-10-roar-morning-landings-1369-1417-1465-1504-1505-1506.md
[2365]: ../journal/2026/2026-11-10-roar-pr2365-context-length-design-note.md
[2397]: ../journal/2026/2026-11-10-roar-pr2397-audit-names-runtimes-read.md
[2442]: ../journal/2026/2026-11-10-pr2442-gate-needs-author-on-conversation-ruling.md
[1231]: ../journal/2026/2026-12-04-1231-replay-corrects-1648-premise.md
[gui]: ../journal/2026/2026-11-12-guichet-1541-publish-notes-collection.md
[2f4a]: ../journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md
[purge]: ../journal/2026/2026-11-18-purge-auto-harness-refresh.md
[zero]: ../journal/2026/2026-11-30-zero-replication-review.md
[81bb]: ../journal/2026/2026-12-06-raid-81bb57-dev-infra-helper.md
[5b23]: ../journal/2026/2026-12-06-raid-5b2305-padme-host-probe.md
[1618]: ../journal/2026/2026-11-30-roar-t1618-replicate-findings-15-26.md
[doc]: ../journal/2026/2026-12-01-roar-replicate-doctor-1621.md
[053c]: ../journal/2026/2026-12-01-raid-053cf6-1619-extension-mandate.md
[f6eb]: ../journal/2026/2026-12-03-raid-f6eb95-replicate-data-forensics.md
[i4r]: ../journal/2026/2026-12-03-roar-i4r-comparison-rulings.md
[fc18]: ../journal/2026/2026-12-03-raid-fc18a7-replicate-makefile.md
[d24f]: ../journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md
[8484]: ../journal/2026/2026-11-26-raid-8484af-auto-disabled.md
[1575]: ../journal/2026/2026-11-27-raid1575-receiving.md
[2b68]: ../journal/2026/2026-11-13-roar-raid-2b6800-review-notes-deleted-base.md
[tri]: ../journal/2026/2026-11-12-guichet-triage-trial.md
- Off the page, in their episodes: native-store prune counts (265/354) [1481], merge-commit capture closure [capture], 1464/1465 [morn], capture's wrong `adopted:` flags [2365][2397], README memory summary (PR 2525, [roar](../journal/2026/2026-11-26-roar-molt-2525.md)), native-store audit figures [trial], audience-excluded native notes kept by the prune [1481], a history scrub voiding the `projects/` backup being the author's call [632b].
- Superseded identity limit, in its episode: [PR 2217](../journal/2026/2026-11-05-pr2217-attribution-capture.md).
- Current dispositions: [1350](../../tickets/closed/1350-settle-the-two-memory-stores-in-claude-c.erg), [1354](../../tickets/closed/1354-memory-outcome-trial-on-dreambench-swe-a.erg), [1377](../../tickets/closed/1377-forward-structured-review-constraints-th.erg), [1443](../../tickets/closed/1443-repenser-la-m-moire-statut-de-premier-ra.erg), [1465](../../tickets/closed/1465-evidence-structured-review-constraints-a.erg), [1480](../../tickets/closed/1480-stop-publishing-per-project-native-memor.erg), [1481](../../tickets/closed/1481-prune-the-native-claude-memory-stores-of.erg).

[source1]: user-rulings.md#on-memory-and-rules

## Fallback
