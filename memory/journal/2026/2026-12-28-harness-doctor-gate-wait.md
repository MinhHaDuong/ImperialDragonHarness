# Harness doctor visit: an 80-minute gate (2026-12-28)

Date: 2026-12-28
Project: ImperialDragonHarness

Complaint: sulkoreur ticket 0106, PR 271: 80 minutes between the gaze verdict and the gate verdict on 2026-12-27.

Diagnosis (read from the session trace): the gate waited 77 min 28 s on one unanswered permission prompt; its own work took about 2 min 17 s (derived: 79 min 45 s less the wait). The prompt came from `sed -n '/Duration clock/,/^## /p' ~/.claude/skills/gaze/references/output.md`, recorded as `no-rule-match+safetyCheck`. The host and network were up.

Probes and controls:
- Permission waits in the traces of the last 14 days (964 files): three Bash prompts waited over 5 minutes (77, 13 and 7 min), all naming a path under `~/.claude`. The two shorter ones deleted native memory notes, from an arena worktree: the path triggers the prompt, not the cwd.
- Contrast on the same file: that `sed` form prompted 2 times out of 2; `cat`, `grep`, `sed` with line numbers, and the same form under `~/.agents` passed. Cause inferred, not reproduced.

Findings above the floor: none.

Below the floor, fixed in this visit's PR: `skills/verify-gate/SKILL.md` and `skills/merge/SKILL.md` sent the agent to `skills/gaze/references/output.md` for the step-clock command. The read raised the prompt, and the clock started after it, so the gate reported 1m40s.

Setting left to the author: `/config`, "Push when actions required" (`inputNeededNotifEnabled` was false).

Earlier visits: the 2026-12-01 revisit (tickets 1619 and 1621, `skills/replicate`) was not examined.

Revisit condition: about 2027-01-11, list again the permission waits over 5 minutes, and check that gate durations match the traces.
