# gaze — cases
Updated: 2026-12-21 · sources are observed review episodes, not new policy

## Other-family seat failed to start, PR 2399 — 2026-11-10
Context: receipts for the Zotero staging check. What happened: the codex seat failed to start and the run reported REVIEWED on a self seat alone. Reaction: the raid re-ran gaze for the other-family read. Outcome: that seat found a file-name-only receipt match, reproduced red before the fix. Source: memory/journal/2026/2026-11-10-raid-f7aac3-staging-recognition-and-receipts.md.
Use: a REVIEWED with a planned seat missing is not the planned review; rerun before gating.

## Red-team seat lost at close, PR 2702 — 2026-12-04
Context: four gaze rounds with an OpenAI red-team seat (gpt-6.2-sol via codex) found the blocking record-loss defects. What happened: `gaze_close.py` exited 2 every round ("seat redteam: model not observed"); the captured attribution kept only the self seats. The same exit recurred on PRs 2628, 2633, 2635, 2675, 2678 and 2681. Source: memory/journal/2026/2026-12-04-raid-d24f16-long-run-checkpoint.md; memory/journal/2026/2026-12-03-roar-i4r-comparison-rulings.md.
Use: pass `--session-model` or `--masked-evidence` for a seat whose served model is not observed, or its findings vanish from attribution.

## "panel" on a self read, PRs 2484 and 2711 — 2026-11-13, 2026-12-06
What happened: a coder's gaze answer read `seats: panel` while its plan line said "check plus self read", `agents=0`, `attribution: []`, written 38 s after the request; capture printed "not derivable: reviewers". Source: memory/journal/2026/2026-11-13-roar-raid-2f4a88-doifetch-named-shadow-source.md; memory/journal/2026/2026-12-06-raid-81bb57-dev-infra-helper.md.
Use: read the plan line, `agents=` and attribution before calling an answer a panel.

## Stale setup after a push, PRs 2767 and 2788 — 2026-12-17 and 2026-12-21
Setup returned the previous head for #2767. A fresh request bound the fix once local and forge heads agreed. In #2788 the second review verified the fix after stale setup was refused. Sources: memory/journal/2026/2026-12-17-scratch-review.md and memory/journal/2026/2026-12-21-raid-181493.md.
Use: compare the request head with the pushed commit before starting a seat.
