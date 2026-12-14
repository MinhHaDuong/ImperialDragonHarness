# Infra dashboard stack order — 2026-12-14

Context: the author asked for the infra dashboard (all views), then for the
development-infrastructure rows in stack order: padme, git-erg, .agents, arena.

Events, in order:
- PR #2740 put a list `STACK = ["padme", "git-erg", ".agents", "arena"]` in
  `skills/dashboard/dev-infra.py`. Author: the harness must not know the
  author's personal stack. Closed unmerged.
- A second design read the order from `IDH_DEV_INFRA_ROOTS`, set in
  `~/.profile` (first proposed in `~/.claude/settings.local.json`). Author: the
  dashboard must not depend on `.claude`; IDH is runtime-agnostic. The same
  remark applied to the existing `.claude/worktrees` path test in discovery,
  replaced by a `.git`-file test for linked worktrees.
- A third design put `idh-layer-N` keywords in each repository's
  CITATION.cff, sorted by code (padme #305, git-erg #417, arena #3 opened).
  Author: per-project descriptors exist to avoid a central file; the order
  should follow a known layered model (Tanenbaum, ISO), hardware at the
  bottom. Asked whether the numbers matched a known model, the agent answered
  that OSI/Tanenbaum do not fit and that Parnas's uses hierarchy (1979) does.
- Author ruling: each repository declares what it uses; no numbers; the
  reader (LLM) orders the rows, no sorting code; most fundamental first.
  Implemented as CFF `references` (harness: git-erg, padme; arena: harness,
  git-erg, padme; padme and git-erg declare none). #305 and #417 closed.
- Author ruling: the public harness CITATION.cff may reference the private
  padme repository (gaze open question).

Outcome: merged ImperialDragonHarness #2741 (head b5a5079b6f), arena #3
(ec4028ed33), padme #303 (SillyTavern probe row removed, 189a00cd75).
After-merge check on harness main 2588492ff4: pass.

Capture failure: `attribution_record.py --capture-unit pr:2741` and
`pr:303` printed `not derivable: reviewers` and wrote no record; the gaze
closes for both had exited 2 with "seat …: model not observed" (headless
sonnet seats). arena pr:3 captured.
