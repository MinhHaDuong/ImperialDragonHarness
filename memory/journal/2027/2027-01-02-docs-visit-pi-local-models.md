# Docs visit: whole public doc set and the Pi/local-model trial

Date: 2027-01-02
Project: ImperialDragonHarness

Input: the whole doc set in `skills/harness-doctor/references/docs-visit.md`, pinned at commit `ffa55f52b24ef9a1a06377df9ec6d1f401844d91`. New author input: Pi plus local models will be tested for a few weeks, and `pi-acp-harness` is required. This is a trial boundary, not evidence that the extension is loaded, compatible, or exercised.

Scope and reading limits: 157 tracked public files: seven root docs, `design/README.md`, 21 rules files, 41 `SKILL.md`, and 87 skill-reference Markdown files. Root docs, rules and the design index were read closely. The reference set received a full mechanical scan and selected close reading, not an exhaustive line-by-line semantic reread; the second read-only worker explicitly reported that limit. Private symlinked skills (`directory`, `email`, `infrastructure`) are outside the tracked public set and were not audited.

Probes and controls:
- Git pinned the commit and the primary checkout was clean and equal to `origin/main`.
- Markdown relative-link sweep over the 157 files: 0 broken links after normalizing `..`; a synthetic missing-path control fired.
- Reference citation sweep: 85 references are directly cited by exact path or Markdown link in their owning `SKILL.md`; the two nested indexes, `skills/replicate/references/report-components/README.md` and `skills/replicate/references/templates/INDEX.md`, are cited indirectly by `cumulative-report.md` (the latter also points to the components README). No dead pointer retained.
- `uv run --frozen pytest -q tests/test_seat_clock.py tests/test_gaze_close.py`: 171 passed in 101.10 s, without model or network use. These tests cover requested versus observed identities and Pi `unconfirmed` family handling.
- ACP dispatch was unavailable because `codex-acp` was absent (`ENOENT`). No adapter was installed or bypassed. Headless `codex exec` was used only for read-only document review; it did not test Pi, ACP, or a local model.
- Ignore control: `git check-ignore --no-index` marked both `.pi-dispatch/probe` and the positive control `.venv` ignored. The existing `.pi-dispatch/` is therefore ignored by `.gitignore:2`; no dirty-tree finding.
- Health checkup was not run: it reads the keystore and appends to `health/journal.jsonl`. No spend-bearing runtime diagnostic was run.

Findings above the floor (`rules/workflow.md` severity floor): **none**. Tickets filed: **none**.

Below the floor, kept findings and priced proposals (author time; provider cost of the read-only document workers was not measured):

1. **Route default contradiction — recommended first.** `skills/route/SKILL.md:130-134` says implementation and ordinary review have no automatic model default, and `skills/route/grid.json:279-286` says select by task after ticket 1662. But `skills/route/routes-recommendations-claude-code.md:16-20` assigns `sonnet @high`, `haiku @high`, and `opus @medium` categorically, and lines 104-121 repeat those choices. This violates the checklist's contradiction/ownership check and leaves ticket 1689's recommendation to take choices from data incomplete. Smallest fix: make those cells explicitly conditional options and point to the grid selection; alternatively, the author must explicitly retain defaults and amend the general rule and data. About 10 author-minutes; 95% chance the first option removes the contradiction without reopening 1662. No wrong launch was observed, so this is below the floor.
2. **Pi subagent family overstatement.** `skills/route/references/decorrelation.md:36` says a runtime's own subagents stay in its family without an exception, while `skills/route/routes-recommendations-pi.md:12` allows a Pi agent file to pin another model. Qualify the statement as the default and require the observed served model for lineage. About 10 author-minutes; 95% chance of removing the false assumption. The identity tests show `unconfirmed`, not a demonstrated bad verdict.
3. **ACP trial boundary is not in the durable runtime guidance.** `STATE.md:11` and `memory/journal/2026/2026-12-31-pi-acp-harness-installed-padme-doudou.md:16` record an unexercised extension that starts new sessions outside the route/review trail, while `skills/route/routes-recommendations-pi.md:4-12` documents only the ordinary Pi launch forms and `skills/harness-doctor/references/runtime-diagnostics.md:61-84` omits ACP. Keep the current trial and requirement in `STATE.md` (lair/author), and add one durable Pi-routing note linking ACP sessions to observed session/model/family attribution before counting them as review evidence. About 25 author-minutes; 90% chance of closing the gap. No ACP run was available to test.
4. **Dated provider inventory duplicated.** `skills/route/references/decorrelation.md:52-54` repeats the padme inventory in `skills/route/routes-recommendations-pi.md:8`; the lists are not identical, so they must not become competing sources. Keep the detailed inventory in the Pi recommendation and replace the decorrelation copy with a pointer. About 10 author-minutes; 95% chance of one-home compliance. This is duplication, not a demonstrated model-list contradiction.
5. **Git/Roar restatement remains open.** `rules/git.md:30` restates `skills/roar/SKILL.md:248-250` step 10. Replace it with a pointer or remove the duplicate, as proposed in the 2026-10-29 visit. About 5 author-minutes; 95% chance of reducing resident drift without changing cleanup ownership.

Dismissed findings:
- Requested model versus observed model is not a defect: `scripts/gaze_seat.py:18-21` labels the header as requested, `scripts/seat_clock.py:35-54,419-460` masks it and derives served evidence, and the 171 targeted tests passed.
- The old installation journal's `.pi-dispatch/` wording does not establish a dirty-tree defect: `.gitignore:2` ignores that path. Do not edit the historical journal to falsify its wording; this visit records the clarification.
- `rules/authoring-skills.md` is explicitly an edit-time stub pointing to the full guide, so its short restatement is not a second home.
- `RTK.md` is explicitly about Claude Code hook-based usage and `INSTALL.md:57` makes RTK optional; the worker's overbroad-wording suggestion was not retained as a finding.
- The nested replicate template index is an indirect citation, not a dead pointer.

Revisit of 2026-10-29: the workflow now points to `skills/hunt/references/session-start.md`, and the North star is in `ROADMAP.md`; the Git/Roar restatement above remains open. Revisit condition: next docs visit around 2027-02-01 or before the Pi/local-model trial ends, and at the first real ACP launch check session id, requested and served model, family, and route/review-trail membership. If the served model is unobserved, record `model=not observed` and do not claim an independent family. Rerun the link sweep and the targeted identity tests after any route/attribution edit.

## State after PR #2830 (same day)

Ticket 1694 merged at `28e61ea09`, after the commit this visit pinned. It removed the four `skills/route/routes-recommendations-*.md` files and added `skills/route/model-descriptions.md`.

- Proposal 1 is settled: the files holding the categorical choices are gone, and the catalog states no default.
- Proposal 2 stays open: `skills/route/references/decorrelation.md` § Independent means another family still says a runtime's own subagents stay in its family. The Pi exception is now only in `skills/route/routes.json`, `launch_doors.pi.subagent`.
- Proposal 3 stays open with a new home: the ACP note would go in `launch_doors.pi` of `routes.json`.
- Proposal 4 stays open with a new home: the padme inventory is in `launch_doors.pi.headless.note` and still repeated in `decorrelation.md`.
- Proposal 5 is unchanged.

## Proposals 2 to 5 applied (same day)

On the author's request. The ACP note is in `launch_doors.pi.acp` of `routes.json`. `tests/test_branch_cleanup_recipes.py` pins the words "Roar's step 10" in `rules/git.md`, so that line became a bare pointer and was not removed.
