# merge — cases
Updated: 2026-12-21 · authority: current merge skill; cases remain dated observations

## Gated landing refused — 2026-11-09 to 2026-11-13
The classifier refused #2492 after same-session review and allowed #2402 under the same condition. A delegate’s attempt over NEEDS-AUTHOR also failed. The author named each refused PR before landing. Sources: memory/topics/raid-review-and-merge.md and memory/journal/2026/2026-11-09-roar-raid-5c2a37-landing-and-doudou-control.md.
Use: on refusal, park the reviewed tip for the author. Never delegate a retry.

## Post-review commit refused at the gate, PR 2492 — 2026-11-13
Context: gaze REVIEWED with three considers; one commit took two of them, a test among them. What happened: verify-gate refused without spending a round, since no gaze answer covered the new test code. Reaction: a narrow gaze on the new head mutated the code and saw the test fail; the gate approved in round 1. Source: memory/journal/2026/2026-11-13-roar-pr2492-doifetch-pin-v0-4-0.md.
Use: check the tier of the delta. New test code needed a narrow gaze. A bookkeeping-only update in #2716 landed on the mechanical record (memory/journal/2026/2026-12-13-roar-pr2716-ninth-smelt-landing.md).

## Sibling merge voided an APPROVED-bound gate, PR 2402 — 2026-11-10
Context: a sibling PR on the same script landed ten seconds after the gate wrote its record. What happened: the verdict write was refused as stale; no round was spent. Reaction: the executor merged main into the branch (no force-push), a narrow gaze reviewed the merge commit, the gate approved in round 1. Source: memory/journal/2026/2026-11-10-roar-pr2402-codex-reader-raid-3429da.md.
Use: rebase before each gate under current Git rules. Recheck review coverage when the range changes.

## Claims parsed literally, PRs 2223, 2628, 2650 — 2026-11-05/12-02
What happened: a filing PR's `**Ticket:** … (new; filed, not closed)` parsed as a close claim (2223); prose "Closes ticket 1618" parsed as no claim (2628); `raid_land.py` refused a short `**Ticket:** 1626` until it named the path (2650). Source: memory/journal/2026/2026-11-05-pr2223-filing-pr-ticket-line-parsed-as-close-claim.md; memory/journal/2026/2026-11-30-roar-t1618-replicate-findings-15-26.md; memory/journal/2026/2026-12-02-raid-5930f3-sol-6-2-relabel.md.
Use: filings name the ticket on a Refs line, closes on a `**Ticket:**` line with the path; check the parsed claims before landing.
