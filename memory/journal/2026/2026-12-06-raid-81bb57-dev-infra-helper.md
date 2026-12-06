# Raids 8de0eb and 81bb57: tracker 1649 tick, dev-infra helper 1657 — 2026-12-06

Context: "raid all open" found two open tickets. 1649 is a tracker and 1652 is
labelled deferred. Ticket 1657 was filed on 2026-12-05 and appeared after the
first raid had selected its targets.

Events:
- Raid 8de0eb landed PR 2710, ticket-only: it ticks 1649 exit criterion 1 (the
  arena 1231 replay, delivered on 2026-12-04). It also logs that the raid log
  held 0 CHECKPOINT records since 1650 merged (PR 2702), so 1652 has no data to
  calibrate on.
- Raid 81bb57 on ticket 1657:
  - Per-ticket reimagine: skipped.
  - Blind-Spot pass (Sonnet 5.5, read-only), WARN:
    - the fourth infrastructure repository, padme, lives under
      ~/CNRS/projets/actifs/, outside ~/CNRS/code/;
    - no stored repository inventory exists;
    - Python suits the harness toolkit rule better than bash;
    - forge.py must run with each repository as its cwd.
  - All four findings went into the coder's brief, and the exit criteria were
    unchanged.
  - Coder (claude-sonnet-5-5) delivered `skills/dashboard/dev-infra.py` in about
    5 minutes, inside the 30-minute checkpoint, so no checkpoint record. The real
    run covered 4 repositories in 1.4 s, and the gate's re-run took 1.54 s.
  - Gaze, two answers, both `result: REVIEWED`, `seats: panel`, `attribution: []`.
    - Round 1: plan "script check (script, none)", telemetry `agents=0`,
      38 s.
    - Round 2: plan "tests (script, none), read (self)".
  - `attribution_record.py --capture-unit pr:2711` captured nothing ("not
    derivable: reviewers").
  - Verify-gate round 1: APPROVED on fba90d9c8. The gate re-ran the script and
    the touched tests itself (10 passed).
  - PR 2711 merged at e1c0ae1ad, and the after-merge record passes.

Outcome: 1657 closed. Tracker 1649 stays open on criterion 2, which 1652 owns
(deferred).

References: PR 2710, PR 2711, review rv-20261206-pr-2711-3527 on refs/notes/review,
memory/journal entries on Sonnet gaze forks (project_gaze_on_sonnet_no_notes).
