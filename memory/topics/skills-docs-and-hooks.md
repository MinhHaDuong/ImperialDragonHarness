# Architecture: skills, catalog, docs, hooks and instructions

## Current guidance
- **Catalog is generated** from `SKILL.md` frontmatter (`scripts/gen_skills_catalog.py`); after a name/description/category/order change run `make skills-catalog`; routing hints stay in `description:`; a hand edit fails the drift check; category under `metadata.category` [source1][source2].
- **Skill names** ([rulings][source14]): lifecycle names stay dragon-themed; object skills carry their directory's name (`/paper`, `/mission`, `/post`); only user-invoked skills get a name and resident card; internal step = script, else runbook, else reference [source3]. Cards: budget 7000 chars [source4].
- **The tracked skills census caps at 6300 chars** (`tests/test_resident_census.py`) and is always nearly full: `/post`, `/replicate` (1555, then 2633) and `/dashboard` (6388, PR 2704) each forced trims of their own or other descriptions; the cap was never raised [source15][1552][doc][dash].
- **Skill case notes** (`memory/skills/<skill>.md`) are pushed at skill load and re-selected by smelt [source6][source7].
- **Rules loading** is measured in `rules/README.md` § Loading per runtime (1424) [source8]. **Resident budgets are composed**: `tests/test_rules_resident_budget.py` caps loaded rules at 15186 chars, raised only with a ticket [source16]; a budget can fail after a sibling merge: rebase, re-set, re-gate [source9].
- **Rules diet** (1410): procedure lives in hunt references, route § Escalation and harness-doctor's diagnosis discipline; tickets are the only channel into another project [source10]. No Imagine skill (1415/1417): raid Phase 2 covers it; the design-note template gained a status line, `needs-human` for a proposed note's ticket and "reproduce each number" [source17].
- **A skill defines generic organization; projects implement** (author, 1555): `/replicate` takes its folder from the caller [1552]. `/replicate` grew to 61 commits in two weeks of received tickets; the doctor visit cut SKILL.md 734 → 640 body lines (1621) [hd][doc].
- **Agnostic check** (`scripts/check-agnostic.sh`) refuses absolute home paths in ticket logs and committed evidence (REROLLs on PRs 2464, 2552, 2567, 2593) and `github.com` even as plain text: cite repository and commit [gui][1575][96ff][d471][i4r].
- **Docs.** `docs/` is git-ignored staging; design history in `design/` (1477); gaze's prose panel still names `conception/` for unrenamed projects [source18]. STATE capped at 40 lines; propagation enforced [source11].
- **Taxonomy (author, 2026-10-30).** Rules are law, skills/scripts apply them, configuration regulates, memory is jurisprudence; a skill cites another's contract rather than paraphrasing [rulings]. Wording pins in tests are removed on sight [source19]. Instruction-sweep rulings: no model names in instructions, no private memory store [source12]. Hooks output is declarative [source13].
- The infrastructure dashboard reads repository dependencies from CFF references. The reader orders dependencies first, without a central stack list or numeric ranks [infra].
- Roar recognizes tracker children under level-two headings containing “children” when list items start with four-digit IDs. A missing file counts as open. Arena 1117 used prose, so the scan found no children there [tracker].
- Short claim normalization goes through the forge adapter. The earlier direct edit failed on the classic projects field on padme. The intermittent failures remain unexplained [claims].

## Hazards
- Route says "hard floor" for 230K and states the interface exception lines later; `rules/guards.md` does not define "interface session" [source16].
- `claude doctor` (2.1.333) reports install health only, no per-skill section; `claude plugin validate` checks a skill copy; `skill_text_lint.py` crashes on a directory argument [hd].
## Open questions
- Stop-hook ship state unverified (1164 closed).

## Sources

[infra]: ../journal/2026/2026-12-14-roar-infra-dashboard-stack-order.md
[tracker]: ../journal/2026/2026-12-18-raid-8c197a-tracker-children-list.md
[claims]: ../journal/2026/2026-12-18-pr2772-normalize-claims-forge-verb.md

- Carried claims and adapted native provenance: [accepted sixth report](../smelts/2026-11-01-sixth-smelt.md), [fifth native annex](../smelts/2026-10-30-fifth-smelt-native-notes.md), and [sixth native annex](../smelts/2026-11-01-sixth-smelt-native-notes.md).

- Provenance: [source inventory](../../design/memory-v8/source-inventory.md); revisions in [source-revisions.tsv](../../design/memory-v8/source-revisions.tsv).
- [doc-refresh-final-merge](../journal/2026/2026-10-19-doc-refresh-final-merge.md), [skills-audit](../journal/2026/2026-10-20-raid-skills-audit-1128-1129-1130.md), [stopguard](../journal/2026/2026-10-21-stopguard-end-of-turn-hook-design.md), [raid-1298](../journal/2026/2026-10-28-raid-1298-f1-notes-evidence.md), [readme-pr1853](../journal/2026/2026-10-28-readme-pr1853-f1-notes-gap.md), [f642df](../journal/2026/2026-10-28-raid-f642df-1326-opt-out-not-refusal.md), [f7fa41](../journal/2026/2026-10-28-raid-f7fa41-forge-leaks.md), [1485 mission](../journal/2026/2026-11-09-1485-mission-skill-hunt.md), [1483 paper](../journal/2026/2026-11-09-raid-1483-paper-skill.md), [de-risk](../journal/2026/2026-11-09-derisk-imagine-tickets-pr2333.md)
- Off the page, in their episodes: instruction-sweep lens rates (delegation 2/5, git 5/5), end-of-turn hook dry run, the earlier 18000-char cap (superseded by the loaded-rules budget), the 1440/1445 memo items [memo], prose duties per skill and the docs-visit slug ([1945][source11]), the night cap living in route [rulings].
[rulings]: ../journal/2026/2026-11-07-rulings-1437-1439-batched-questions.md
[memo]: ../journal/2026/2026-11-07-raid-d35fb4.md

[source1]: ../journal/2026/2026-10-28-catalog-reverse-import-pr1861.md
[source2]: ../journal/2026/2026-10-19-catalog-grouping-and-merge-delay.md
[source3]: ../journal/2026/2026-10-27-test-doctor-rename-1228.md
[source4]: ../journal/2026/2026-10-20-raid-skills-audit-1128-1129-1130.md
[source6]: ../journal/2026/2026-10-31-skill-case-notes-design.md
[source7]: ../journal/2026/2026-10-31-raid-3d5ae7-skill-case-notes.md
[source8]: ../journal/2026/2026-11-01-ruleset-review-and-diet.md
[source9]: ../journal/2026/2026-10-29-raid-6958fe-resident-budget-composition.md
[source10]: ../journal/2026/2026-11-01-ruleset-review-and-diet.md
[source11]: ../journal/2026/2026-10-29-doc-propagation-pr1945.md
[source12]: ../journal/2026/2026-10-21-instruction-contradiction-sweep-pr1622.md
[source13]: ../journal/2026/2026-10-21-stopguard-end-of-turn-hook-design.md
[source14]: user-rulings.md#on-work-shape
[source15]: ../journal/2026/2026-11-09-raid-4afdb3-post-skill-gaze-close.md
[source16]: ../journal/2026/2026-11-09-roar-pr2358-interface-context-ceiling.md
[source17]: ../journal/2026/2026-11-10-roar-morning-landings-1369-1417-1465-1504-1505-1506.md
[source18]: ../journal/2026/2026-11-09-conception-to-design-rename-pr2310.md
[source19]: ../journal/2026/2026-11-10-roar-pr2367-housekeeping-notes-pins-removed.md
[1552]: ../journal/2026/2026-11-25-roar-1552-replicate-decomposition.md
[doc]: ../journal/2026/2026-12-01-roar-replicate-doctor-1621.md
[hd]: ../journal/2026/2026-12-01-harness-doctor-replicate.md
[dash]: ../journal/2026/2026-12-05-dashboard-views.md
[gui]: ../journal/2026/2026-11-12-guichet-1541-publish-notes-collection.md
[1575]: ../journal/2026/2026-11-27-raid1575-receiving.md
[96ff]: ../journal/2026/2026-11-27-roar-raid96ff36-cumulative-replication.md
[d471]: ../journal/2026/2026-11-30-raid1593-1599-delivery.md
[i4r]: ../journal/2026/2026-12-03-roar-i4r-comparison-rulings.md
- Off the page, in their episodes: the instruction sweep (24 of 94) [source12], `docs/` and `design/` renames, government memo triage (1369) [source17], `ticket_sweep` pins [source19], dashboard's dev-infra helper ([81bb](../journal/2026/2026-12-06-raid-81bb57-dev-infra-helper.md)), the replicate data-forensics and Makefile raids ([f6eb](../journal/2026/2026-12-03-raid-f6eb95-replicate-data-forensics.md), [fc18](../journal/2026/2026-12-03-raid-fc18a7-replicate-makefile.md)), [1619](../journal/2026/2026-12-01-raid-053cf6-1619-extension-mandate.md).

## Fallback
