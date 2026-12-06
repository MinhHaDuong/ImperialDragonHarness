# Raid 5b2305: padme 0121 received, dashboard hosting probe named (PRs 2712, 2714)

Date: 2026-12-06 · project: harness · tickets 1658 (from padme 0121)

## Context

padme filed ticket 0121 as harness 1658 (ticket-only PR 2712): name padme's
`tools/report-host-health.sh` in `skills/dashboard/SKILL.md` § Hosting
infrastructure. The author asked to receive it, then to raid it.

## Events

- Receiver checks read the probe from the forge (padme main, sha c624ae4) and
  logged "no padme checkout under ~ on this host" after `find ~ -maxdepth 4`
  and `find / -xdev -maxdepth 6` returned nothing. PR 2712 landed with that line.
- In the raid, `find ~/CNRS -maxdepth 5` found the checkout at
  `~/CNRS/projets/actifs/padme` (depth 5 under `~`, CITATION.cff keyword
  `idh-infrastructure`). The ticket log was corrected before execution; the
  probe ran there in 0.55 s, exit 2 (restore-drill `non vérifié`).
- Blind-Spot pass (Sonnet) returned three wording findings: host-local scope,
  exit 1/2 as valid results, literal French state tokens. All folded into the plan.
- Coder (claude-sonnet-5-5) ran hunt in about 2 minutes; gaze REVIEWED
  `seats: self-only`; verify-gate APPROVED round 1 at c427a03; merged, after-merge
  check set passed on ec32db2.
- The filing session's worktree held the PR branch; it was idle and clean, so
  2712 was fast-forwarded and landed from it.
- `attribution_record.py --capture-unit pr:2714` wrote nothing: "not derivable:
  reviewers" (self-only gaze carries no reviewer line).
- `raid_log.py` refused `QUEUE remaining=` and `PR pr=`; the forms are
  `QUEUE n=` and `PR n= ticket= step=`.

## Outcome

1658 closed by PR 2714. Total raid wall time about 7 minutes from RAID_START to MERGED.
