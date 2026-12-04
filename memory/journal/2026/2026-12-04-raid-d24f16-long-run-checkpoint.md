# Raid d24f16: 1651 and 1650, the long-run checkpoint — 2026-12-04

Context: raid d24f16 (team lead claude-opus-5-5) on two children of tracker
1649, after arena 1231's replay and the author's rulings of 2026-12-04.

Events:
- Annotations landed first as ticket-only PR 2699 (bookkeeping tier), then
  1651 (PR 2701) and 1650 (PR 2702) ran as sequential waves on
  skills/hunt/SKILL.md.
- The cross-ticket Blind-Spot reader (opus) returned five omissions for 1650:
  the record would conflict with the executor's branch; side effects cannot
  separate loop, slow_model and advancing; interactive /hunt detaches, so
  "inline under a raid" is no switch; raid-breaker --wait exits on the first
  STALL, before a 30-minute deadline; 1652 needs fixed record keys. All five
  went into the ticket log before execution and shaped
  skills/raid/references/checkpoint.md.
- PR 2702 took four gaze rounds with an OpenAI red-team seat (gpt-6.2-sol
  via codex). Above-bar findings per round: 1 blocking + 2 verifiable,
  1 blocking, 1 verifiable, 0. Each blocking finding was a record lost on a
  late-handled wake (Pi, Codex queue) or an archived ticket without a forge.
- gaze_close.py exited 2 in all four 2702 rounds: "seat line FAILED seat
  redteam: model not observed". The captured attribution for PR 2702 has
  only the self seat lines; the red-team seat lines are not derivable.
- The classifier refused `git push --force-with-lease` twice (lead after a
  rebase of 2701's branch; 1650's coder once). Both PRs landed without a
  rebase: 2701 two commits behind main (disjoint files), gate record built on
  the current base.
- The 1650 coder ran 23 minutes, the 1651 coder under 3: no run reached the
  30-minute checkpoint the raid was building.
- After-merge records: pass on b8dfca9 (2699), 06eca1b (2701), 0082316 (2702).

Outcome: both tickets closed; 1652 unblocked, still deferred; 1649 open.
References: PRs 2699, 2701, 2702; tickets 1649-1652; raid log raid=d24f16.
