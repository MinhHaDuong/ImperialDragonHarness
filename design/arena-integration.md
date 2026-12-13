# Arena integration — 2026-10-13

Arena is an independent repository, currently checked out at
`~/CNRS/code/arena`. Set `ARENA_ROOT` to its checkout; there is no implicit
fallback to the harness. Its protocol is `conception/arena-protocol.md`, its analysis
is `scripts/tournament-analysis.py`, and its reports are `docs/tournament-graphs/`
and `docs/tournament-graphs-en/` relative to that repository.

The harness owns the worker routing skill, its grid, coverage and door cache.
It consumes reviewed arena evidence; it does not host the tournament runner,
protocol, reporting scripts, reports or their tests. Legacy grid numbers were not
changed during the separation and remain historical evidence rather than
corrected publication scores. The 2026-10-15 refresh adds two author-selected,
provisional cycle-3 candidates (f1x and f2m); their pinned readout, metric
definitions and coverage limits are recorded in the route grid and coverage
files. Existing legacy rows and role clusters remain unchanged.

Arena 1224–1227 replaced the Sol 6.1 proxy rows `e2` and `e3` with
`sol62l` and `sol62m`, retiring ticket 1626. It also added `ast62m`,
`fab52m`, `dsv4p`, and `qw4`. Arena commit `283909e`,
`docs/1224-1227-bench/tables.json` and `readout.md` §9 give the final arm
and leg data. For Qwen, drop seats flagged in each leg's `conflicted`
list before computing the score. Gemma and Nemoultra contribute their
mean scaled to 30. Compare against arms scored on those same seats.
DeepSeek's per-leg cost uses its peak rate. Carry forward the Astra 6.3
row, matching coverage, and the ASSURANCE advisor entry from Arena 1247
when integrating subsequent series.

To reproduce the **historical** October grid from an Arena checkout with
the old raw runs, set `ARENA_ROOT` and run from the harness worktree:

```bash
mkdir -p .tmp/arena-legacy &&
cp "$ARENA_ROOT/tests/fixtures/route/"{grid.json,grid-coverage.json} .tmp/arena-legacy/ &&
PYTHONDONTWRITEBYTECODE=1 python3 "$ARENA_ROOT/scripts/tournament-analysis.py" \
  --legacy --arena "$ARENA_ROOT" --grid .tmp/arena-legacy/grid.json \
  > .tmp/arena-legacy/analysis.json
```

The legacy reader joins every input row to its historical report by arm
and rewrites the scratch grid and its sibling coverage file. Use the
scratch output for historical checks. The archived tariff recomputation
at `archives/2026-10-13-arithmetic-correction/publication-impact/snapshot-recomputed.json`
gives e2 a corrected median of 20.25/30 for the October panel (the legacy
reported median was 23.25/30). Use the same-panel predecessor rescoring in
the December readout for Sol comparisons. Integrate current series from
their reviewed readouts into the live grid and coverage, and record
verified door changes in `routes.json` in the same pass.

Open tickets transferred with their original IDs and complete journals:
1048, 1049, 1050, 1051, 1058, 1061, 1087, 1093. Their current files live in
arena's `tickets/`; transfer does not mean completion. At the author’s request,
1048 and 1087 have historical copies closed as `wontdo` in the harness,
with explicit transfer reasons; their arena copies stay open. Closed harness tickets
and dated harness memories remain historical records. The independent repo
also holds copies of the closed tournament tracker/report/runner tickets.
Old harness-relative report paths resolve in arena with the same suffix;
use Git history for their pre-transfer harness versions.

The arena migration manifest `migration/from-harness-2026-10-13.json` records
original SHA-256 hashes and the source harness commit. Sources were compared
byte for byte before removal. Subsequent portability edits and frozen route
test fixtures are documented in arena's `migration/README.md`.
