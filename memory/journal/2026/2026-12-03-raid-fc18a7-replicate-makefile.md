# Raid fc18a7: replicate Makefile entry points (ticket 1646) — 2026-12-03

Context: raid scoped to ticket 1646 (Makefile with one target per check in
every replication folder; `/external-peer-review` recommended at `complete`,
never launched). Executed inline by the lead (Opus), Blind-Spot pass by a
Sonnet agent; per-ticket reimagine skipped.

Events:
- First version (PR #2681, 466e731) added `references/makefile.md`: Stata
  example, exit 1 mismatch / exit 2 cannot-run, scratch path, comparator rules.
- Gaze round 1 FINDINGS: make exits 2 for any failed recipe, so the exit-code
  distinction never reached the caller (reproduced, GNU Make 4.4.1).
- Gaze round 2 (53cb7d8) FINDINGS: nothing printed `CANNOT RUN:`; "the
  coordinator" is a session role a Makefile cannot run; ID matching had no
  boundary; stale scratch rows. The doc-only second-round fix tripped the
  fix-and-regate breaker (no red test), PR parked.
- Author granted one extra round; gaze round 3 (3dd5e2d) FINDINGS: scratch
  folder never created; `STATA` override bypassed the `STATA_BIN` precheck.
  PR parked again without fixes, as ruled.
- Author ruling: "we are overspecifying; not everyone uses Stata. KISS and
  drop." Rewrite (db4d5a1) deleted `references/makefile.md` and stated the
  contract in one tool-agnostic paragraph of SKILL.md § The folder; exit
  criterion 2 narrowed accordingly (ticket log).
- Gaze on db4d5a1 REVIEWED; verify-gate APPROVED round 1 at b68400b;
  merged as 14b55b3.
- gaze_close.py exited 2 in all four rounds: consistency seat model not
  observed.
- Blind-Spot pass found seven omissions (zero-row passes, CRR cost, draws,
  stale `out/`, endorsement reading); most were folded into the version the
  author later dropped.

Outcome: ticket 1646 closed by PR #2681; three review rounds spent on
mechanics the final contract no longer states.
