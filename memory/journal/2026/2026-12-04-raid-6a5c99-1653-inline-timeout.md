# 1648 follow-up: the replay corrected the Imagine figure; a fixture-only fix matched no real case — 2026-12-04

Context: raid 6a5c99 had merged 1648 (Pi bash default 600 s) on an Imagine
figure from arena series 1221 alone ("0 of 2032 untimed calls past 300 s").
Arena 1231's replay of all 140 long Pi legs (arena 56eaa59,
`reports/1231-long-run-replay/README.md`) found 11 legitimate untimed calls of
601-1205 s that the default would cut; most bounded themselves with an inline
shell `timeout`. Another session filed 1653 minutes before this one filed
1654; 1654 closed as its duplicate (PR #2696).

Events:
- Author rulings after the replay: fix 1648 forward; release 1650 and 1651;
  add a fifth class, slow_model, to 1649 (PR #2695).
- PR #2697 first version read only a command that starts with `timeout N`;
  its tests passed on invented fixtures and listed `cd x && timeout 1200 make`
  as unrecognised. The orchestrator grepped the replay's legs.json: every real
  inline-bounded command starts `cd <worktree> && timeout N` (one with `(`), so
  the rule matched none. Fix: strip leading `cd <word> &&` segments and an
  opening `(`; real commands became test fixtures (3 red before, green after).
- Gaze script-only REVIEWED on 89c983e; Opus gate APPROVED round 1 after
  replaying all 19 bounded calls of legs.json through the handler (9 get N+5 s,
  the hang and other untimed calls keep 600 s); merged at f1189f9.
- Open, consider-level: no live Pi smoke for 1653; leg 0211-f1s has a
  `timeout 300 uv pip install …` call that ran 820 s and would still be cut
  (command truncated in legs.json; cause not established).

Outcome: 1653 closed; 1650 and 1651 ready; 1652 deferred behind 1650.
