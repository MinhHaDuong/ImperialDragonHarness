Project: ImperialDragonHarness (`/home/haduong/.agents`).

# Ninth smelt: proposed consolidation

Date: 2026-12-06. Status: **proposed, awaiting author review**; this report
counts as processing only after acceptance. Branch: `smelt-2026-12-06`.
Start: `a2982b33f` (origin/main). Previous accepted state: `a758d5408`
(eighth smelt, PR #2445, merged 2026-11-12; the index still read "proposed",
corrected here). Skill revision: `571da5a0cac10475f7eeb7081c61dd944ce6e8e7`;
`references/consolidation.md` read. Runtime: Claude Code, interface session in
a fresh `/clear` context, model claude-opus-5-5. No subagent, advisor or
external provider was used: a single-seat pass.

## Migration and read states

Preflight (`smelt_migrate.py --reference AGENTS.md --dry-run`) answered
`0 moves, 0 active reference edits, 0 retired prompts`; nothing to apply.

Read in full: the eight previous pages, the three case notes, the index, the
eighth report, and the 45 journal entries added since the eighth smelt's
acceptance (attribution records excluded). Older episodes linked by the pages
were not re-read; their claims were carried from the accepted pages and checked
against the new episodes and current files (`skills/hunt/SKILL.md:141`,
`tests/test_resident_census.py:65`, `skills/route/SKILL.md` § Safeguard
fallback and lines 30, 71-85, `scripts/gaze_close.py:387,437`,
`skills/replicate/SKILL.md:78`, `skills/gaze/references/prose-panel.md:22`,
`tickets/closed/`). Encrypted entries: 0 found, 0 skipped. Native store:
available, 52 notes, inventoried read-only; the 7 new or changed notes read in full.

## Ledger

Blob ids at the start ref (pages, index and case notes are the pre-smelt revisions).

- memory/journal/2026/2026-11-12-guichet-1541-publish-notes-collection.md blob 55a416e7162bd2ae81a2966f1a3edd537224361c
- memory/journal/2026/2026-11-12-guichet-design-red-team-to-c1.md blob cd4c02c8badd4226c5b15259b50b61a6b80f0d36
- memory/journal/2026/2026-11-12-guichet-triage-trial.md blob 63a84d30a557df8a613beecc7643ce1aacd2c6ae
- memory/journal/2026/2026-11-13-cross-repository-observation.md blob d4d0d7f706ef672b3e16a6b3d50013c27398dc3b
- memory/journal/2026/2026-11-13-roar-pr2492-doifetch-pin-v0-4-0.md blob 0240618d0aa3495b47e207b0b72f678d140b076a
- memory/journal/2026/2026-11-13-roar-raid-004d93-test-popups-opt-out.md blob d7e409175d3d8c7ce5a0847661d72a46cdd6a65d
- memory/journal/2026/2026-11-13-roar-raid-2b6800-review-notes-deleted-base.md blob 30b7df657e45e2a56235d4d7650e404849136058
- memory/journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md blob cfdf41daba397c9ca7613699e213c575f75bd874
- memory/journal/2026/2026-11-18-purge-auto-harness-refresh.md blob 3c4177bbebd935eb6fd1b3476826c74d5895a5de
- memory/journal/2026/2026-11-25-roar-1552-replicate-decomposition.md blob e2e602e3e2ff269987dc7a915cc35ea26b88da65
- memory/journal/2026/2026-11-26-raid-1567-selected-target.md blob 87f0a52912dcb3679a8a43bda2137aac1ac2e7d1
- memory/journal/2026/2026-11-26-raid-5f403d-replicate-evidence.md blob e337839fd20d860d56c17a116f610f800d7a67ce
- memory/journal/2026/2026-11-26-raid-8484af-auto-disabled.md blob 57cd942c66460725c65e5913abcb7c63370b34b2
- memory/journal/2026/2026-11-26-raid-9b9a7a-replicate.md blob cd54d325fef76bff8f60a238fe7e8a81ccb177de
- memory/journal/2026/2026-11-26-raid-ebfa91-confirmation-identification.md blob fdeb99f6395077e82707fc9638fa82779000b9d8
- memory/journal/2026/2026-11-26-roar-molt-2525.md blob 8bf7c7739afbc4408dc3b80221d6519bec23f124
- memory/journal/2026/2026-11-27-raid-ebfa91-probe-menus.md blob 6946702e9fdfa03170cd38a94d30754a3dfae65d
- memory/journal/2026/2026-11-27-raid1575-receiving.md blob e5f7e4437d54cc3bba8abe8e041abb6b440366a9
- memory/journal/2026/2026-11-27-raid1580-report-contracts.md blob b6a668e4125784ddb32d30aeacd65dc08a1cbef3
- memory/journal/2026/2026-11-27-raid542dcd-pilot-findings.md blob 3d128a315ed2b971e5283e25da17f2474ec35c5f
- memory/journal/2026/2026-11-27-roar-1575-author-rulings.md blob 39efee5d3169e55c8d4a8cedf98ca3896d710951
- memory/journal/2026/2026-11-27-roar-raid96ff36-cumulative-replication.md blob 48115d3af154de3467e7185e181105a5082979f3
- memory/journal/2026/2026-11-29-roar-raid1600-parallel-handoffs.md blob 128fc68d1e16f73c46dae95da67cbdf616e14c79
- memory/journal/2026/2026-11-30-raid1593-1599-delivery.md blob da3e22119152cba5d01c1916881c802724f2173e
- memory/journal/2026/2026-11-30-roar-t1618-replicate-findings-15-26.md blob 4addfd7f39a810176a93c37ccd0181ce21a3c415
- memory/journal/2026/2026-11-30-zero-replication-review.md blob b7d21d90eca89252bf0ab1c6d63d6875d809802c
- memory/journal/2026/2026-12-01-harness-doctor-replicate.md blob 98e1e60e049b144a7666f1f04914ff871b30b0d6
- memory/journal/2026/2026-12-01-raid-053cf6-1619-extension-mandate.md blob a4e876a0d4bfedb0330c2284bdcaca3139da853e
- memory/journal/2026/2026-12-01-roar-replicate-doctor-1621.md blob 4d28c8f486b44d1286180ad564b475149f01498c
- memory/journal/2026/2026-12-02-raid-5930f3-sol-6-2-relabel.md blob 94a75ea9cba794ec9413ef944d14f073bf430cd3
- memory/journal/2026/2026-12-02-raid-adb67b-padme-day.md blob ddae2b00a61041d37dd38559d9f5f3a6d34342fa
- memory/journal/2026/2026-12-02-replication-review-record.md blob 557032036de08ae9fc7d120a300f1a696332a4b9
- memory/journal/2026/2026-12-02-sol-workhorse-ruling-and-price-refresh.md blob 01cde01e960dfb9e1b01e522000bb8d492276d6f
- memory/journal/2026/2026-12-03-raid-f6eb95-replicate-data-forensics.md blob 3e36cf2858dda3335195b16b2187b951ac024018
- memory/journal/2026/2026-12-03-raid-fc18a7-replicate-makefile.md blob ef0ba7b959fe8ad49a90bd34a65287ff5b97fe26
- memory/journal/2026/2026-12-03-roar-i4r-comparison-rulings.md blob 56418715a59084b38fc405b87b770cd671608cc6
- memory/journal/2026/2026-12-04-1231-replay-corrects-1648-premise.md blob 4b2b9a25259d40dc012597ae89c3ced603b0ecba
- memory/journal/2026/2026-12-04-raid-6a5c99-1653-inline-timeout.md blob 61cc434b6e0b4e848e7e308eb931d6e7af591743
- memory/journal/2026/2026-12-04-raid-6a5c99-receive-three-tickets.md blob 4a81213d3ca9fdf003f15d5ca7d5b149380e1ac7
- memory/journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md blob 3bddbd68fada18b8cfeb93120647e1a4d9719a80
- memory/journal/2026/2026-12-04-roar-1624-check-staging-sqlite.md blob 3e3ecf197bbc2eb29e238d653d600b04695a8c5b
- memory/journal/2026/2026-12-04-roar-housekeeping-sweep.md blob 2ae4dd4db79c246ae9d31a6f9821c5ba3e7c8926
- memory/journal/2026/2026-12-05-dashboard-views.md blob 2e797e7cebd229ce1b9ba437868301cb04f1d1e7
- memory/journal/2026/2026-12-06-raid-5b2305-padme-host-probe.md blob 384dad0df29417e21ce76a296ff6378b15406a27
- memory/journal/2026/2026-12-06-raid-81bb57-dev-infra-helper.md blob 04eaa050c469ff25963c776b0baa1a5274f83e6e
- memory/MEMORY.md blob d3bab6ef2126675f23c23f8558fc67b3625de96d
- memory/topics/ci-and-test-suite.md blob c19bd0d627cb00458aa47380ab7b4469c549123b
- memory/topics/git-worktree-session-guards.md blob 4dda37d5e0de4236bdbcbc5e4cb0d97d55b253dd
- memory/topics/host-environment.md blob 52cddd03cabd63efa4eac91c52e8ebbf53857948
- memory/topics/memory-v8-governance.md blob 983b7ee291e0bd9a8f8d190fb13197b35d4ef50d
- memory/topics/raid-review-and-merge.md blob c7dbac35a7bc5911f01cee8bc2370d10fcef7004
- memory/topics/runtime-observations.md blob c479ed1c83cb440d52b422fb8823237cd72bcf5c
- memory/topics/skills-docs-and-hooks.md blob dd45b58a1cdb9b50bc7d54ed997440cc77bd7a89
- memory/topics/user-rulings.md blob 88593d28284a55ff668572a3b241db47e4597a86
- memory/skills/gaze.md blob 43491f50bc01d441e8f49b2db8292223349d6564
- memory/skills/merge.md blob b1e94d397d0d0f1d0f7cbaa89c32b314636dcf55
- memory/skills/raid.md blob 35e57becf44c8e91166030528bde95428c3ccb00

## Editorial changes

**Refreshed or corrected by newer episodes**

- Git page and index: the eighth page said `git push --force-with-lease` passed alone in its call. It was refused alone on 2026-11-12 and twice on 2026-12-04 (guichet design, raid d24f16). The page now gives the recoveries that worked: merge `origin/main` and push plain, or land unrebased. The index hook "force-push alone in its call" is replaced.
- Raid page and merge case note: the eighth page said landings ran unrefused when gaze and gate ran in the same session. PRs 2464 and 2492 were refused in exactly that setting, and 2633 landed with no "Land" at all. The pattern is now recorded as irregular, with "land <PR>" as the observed unblock.
- Runtime page: the aggregator's "frontier-LLM-development classifier" (sol-workhorse episode) is corrected by the first-hand page read in raid adb67b, now in route § Safeguard fallback; the page points there.
- Skills page: the 230K hazard is narrowed, since route now states the interface exception (line 77) after its "hard floor" sentence. The `design/ or conception/` check date passed: the prose panel still names `conception/` for unrenamed projects.
- Memory page: eighth smelt accepted; native store 47 → 52 notes; the 2026-11-23 regrowth check has no recorded outcome (grep of journal and design).

**Merged**

- Attribution loss now has one statement on the memory page: "not derivable: reviewers" for self-only, script-only or line-less answers (6 PRs), and `gaze_close.py` exit 2 for unobserved seat models (7 PRs). The raid page points to it instead of keeping its own copy.
- The TMPDIR hazard now covers three forms (fail, false red, hang) and its recurrence.

**New claims (from journal episodes)**

- CI: padme PATH in the detached runner (PR 2658); forge-timeout red; `IDH_NO_POPUP`; `LC_ALL=C` for git-output tests; check-fast missing `test_skill_reference_pointers`; sandbox socket fixtures; docs-only touched selection is not a pass.
- Git: children inherit the session worktree as cwd (adb67b, 2f4a88); yawn's ancestry-only removal list; molt's live-peer proof by process cwd; untracked author tickets blocking sync; landing a PR branch held by another tree.
- Hosts: padme checkout location; Arena local-only; refresh units purged; Zotero sqlite read path with its rulings and measurements; Zotero over ssh unresponsive; DOIfetch named-source refusal.
- Raids: claims parse literally; a post-review commit needs a narrow gaze; deleted-base `--base-ref`; receiving procedure and the five premise corrections at pickup; the 1648/1653 population and fixture lessons; the breaker and "KISS and drop".
- Runtimes: Sol 6.2 workhorse and grid relabel; Pi 600 s default and inline timeouts; native slot cap; automatic approval refusing transmission.
- Skills: census cap pressure (three trims); agnostic check on home paths and `github.com`; the generic-organization ruling; the replicate doctor visit's tool limits.
- Register: six rulings added (output path, "KISS and drop", refresh purge, guichet outcome, Zotero 1624 narrowing with "as little Google as possible", replication run limits), under a new "On cross-project work" heading for the guichet one.

**Pruned to journal pointers** (still in their episodes, listed under each page's Sources): the reruns probe, act/`-j` detail, autosave prompt, GC lazy reads, uv link mode, suffix list, strata, `runtime.py wake`, Pi DEGRADED, the instruction-sweep rate, the November replicate raids' receipts and step clocks.

Not added: replicate-only rulings already integrated in `skills/replicate` (no subjective probabilities, bounded prior mandate, caller-named folder: the generic principle is kept), the "delete outright" branch ruling (scoped to one sweep), the route's Sol ruling text (integrated in route).

## Sizes

```text
ci-and-test-suite.md            3641 -> 2957   net -684
git-worktree-session-guards.md  4040 -> 3454   net -586
host-environment.md             3638 -> 3561   net  -77
memory-v8-governance.md         3028 -> 3035   net   +7
raid-review-and-merge.md        3917 -> 3590   net -327
runtime-observations.md         3826 -> 3434   net -392
skills-docs-and-hooks.md        3853 -> 3335   net -518
user-rulings.md                 6387 -> 8424   net +2037
total                                          net  -540
```

Measured by `memory_sizes.py memory/topics --before a758d5408` (values after
the second pass; host's "before" is the accepted page, which a later PR grew to
3782). All department pages are under 4096. Growth: the register gained six
reviewed rulings and stays over its byte budget (reported, not cut); the memory
page gained the merged attribution-loss statement (+7). Index: 36 lines.

## Unresolved questions and exposed contradictions

- **Hunt's `TMPDIR="$W/.tmp"` recipe vs the observed test failures** recorded on the CI page: [ticket 1659](../../tickets/closed/1659-hunt-tmpdir-recipe-against-observed-test.erg). It states the question and picks no side.
- Native regrowth check (R4) after 2026-11-23: no outcome recorded; the author's call whether to reopen.
- Whether an attended raid is an interface session (carried).

## Native-note triage

Store `/home/haduong/.claude/projects/-home-haduong--agents/memory`, 52 notes. 45 carry a sha already in an accepted report's table and are listed as unchanged without a new proposal. Still stale among them, as the eighth report said: `project_government_memo_cooldown` (1369 closed) and `project_main_guard_enforce` (watch ended 2026-11-03).

| File | Substance | Proposed disposition |
|---|---|---|
| feedback_arm_timers_from_session_worktree.md (`38078564`, changed from `87c44433`) | wakes and landing calls armed in a PR worktree die with it; a last after-merge waiter in the session tree reports exit 1 after roar removes it | **promote to repo memory**, git-worktree-session-guards (an experience; the 2026-11-13 addition is in no journal entry) |
| feedback_no_molt_with_live_session.md (`2a67209d`, new) | no /molt while another session is live on the repo; prove the peer by a session process's cwd | **nominate as a rule candidate for Brood**: it reads as a working rule for molt's preflight; the 2026-12-04 episode is on the git page |
| project_doifetch_shadow_extra_stays_optional.md (`6d44af46`, new) | one plain DOIfetch spec; never `doifetch[shadow]`; the author wants DOIfetch light | **promote to repo memory**, user-rulings (the author's quote on dependency weight is in no journal entry; the pin itself is on the host page) |
| project_gaze_on_sonnet_no_notes.md (`e34fcf2f`, new) | 14/367 Sonnet gaze forks claimed an unrecorded verdict vs 0/688 Opus; read notes, not the delegate's REVIEWED | **promote to repo memory**, raid-review-and-merge (the measurement is in no journal entry; the 2484 case is on the memory page and in the gaze case note) |
| project_gaze_reach_line_parser_miss.md (`9f426fd1`, new) | 20/20 reach refusals had a valid line; fixed by PR 2469; re-run the replay at the next test-doctor visit | **promote to repo memory**, ci-and-test-suite as a doctor revisit item (an experience with a measurement) |
| project_guichet_design_case.md (`6d53414c`, new) | the guichet case is projects reporting bugs in harness, git-erg and padme; in-repo lateral comms refused as scope creep | **promote to repo memory**, user-rulings § On cross-project work (author ruling 2026-11-12, not in the journal) |
| project_hunt_tmpdir_breaks_git_tests.md (`b055c693`, changed from `ae2bb16d`) | worktree TMPDIR: fail, false red, hang; brief workers with the default | **delete**: all three forms are on the CI page from journal episodes; the advice conflicts with hunt, now ticket 1659 |

Native notes used as sources in topics: none; every new claim cites a journal episode.

## Case notes

- merge.md: updated the "Merge Without Review" case with 2464/2492 (refused in the same session) and the unrefused landings; added PR 2492 (post-review commit refused at the gate); merged the claim-parsing cases (2223, 2628, 2650). Dropped the 1506 close-link case (on the memory and raid pages; native note proposed for deletion earlier).
- gaze.md: added PR 2702 (red-team seat lost at close, the case most likely to change a launch), PRs 2484/2711 (`panel` on a self read), PR 2473 (rounds converged on a state table, absorbing the PR 2054 case). Dropped PR 2423 (one occurrence; its model mismatch and its check-against-the-reviewed-head lesson now on the runtime page) and PR 2216 (illustrative). Kept PR 2399.
- raid.md: Blind-Spot case extended (2f4a88, d24f16); added 1648/1653 (plan figure population and invented fixtures); the coder-in-session-worktree case extended with adb67b; the annotation case gained d24f16's clean landing. Dropped the skipped `writer:` case (no recurrence since 2026-11-10).

## Second pass

Over the same revision set: nothing imported as new beyond the 45 ledgered entries. Corrections re-checked: `skills/hunt/SKILL.md:141` still prescribes `TMPDIR="$W/.tmp"`; `tests/test_resident_census.py:65` caps skills at 6300; route § Safeguard fallback exists and line 77 states the interface exception; `gaze_close.py:437` names `--session-model`/`--masked-evidence`; `tickets/closed/` holds 1544, 1552, 1640; `~/.claude/settings.json` holds the "Harness Gated Merge" rule. Each previous page was compared with its rebuild; these caveats were missing from the first draft and were restored: porcelain missing ignored files, pid-in-name liveness, `python3 -m pytest`, the snapper timer, reports-only Zotero writes, DOIfetch outside `idh install`, batch `.txt`, the retirement citation on rerun, audience-excluded notes, the history-scrub call, hunt adopting a tree, the annotation-commit conflict, `Workflow opts.effort`, Pi's unknown-model settings, user-invoked names and cards, `metadata.category`, the instruction-sweep rulings, the design-note template changes, skill-card size, the reruns probe, gaze wall time. The rest of the off-page items are historical detail listed under each page's Sources with their episode. No retirement record was written, so none can be duplicated.
