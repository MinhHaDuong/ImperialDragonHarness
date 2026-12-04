# Arena 1231 replay, harness side — 2026-12-04

Context: this session received arena 1231 (filed from harness tracker 1649),
ran the replay in arena at the author's request, and filed harness 1653.

Events:
- 1648's Imagine figure "0 of 2032 untimed bash calls past 300 s" covered
  series 1221 only. Across the arena store's 140 Pi legs past 30 min, 11
  untimed calls returned normally after 601–1205 s (10 OK legs), 8 of them
  bounded inline by a shell `timeout N` that idh-guard.ts does not read.
  Filed as 1653 (PR 2694, bookkeeping tier, landed by raid_land.py; after-merge
  record passed at 9edbe0b7).
- Replay result for 1649: loop and hang (20 min silence) are detectable from
  session events; too-big and overspecified counters are not; slow_model is a
  class outside 1649's four.
- The arena acceptance commit and the replay landed by local merge (arena has
  no remote); cross-session reports went to the live /molt session.
- `erg archive <id>` after `erg close` answered "no ticket found": close had
  already archived it.

Outcome: tracker 1649 logged the child's closure; 1650–1652 remain parked
until molt verifies and releases them.
