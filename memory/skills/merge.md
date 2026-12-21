# merge — cases
Updated: 2026-12-21 · authority: current merge skill; cases remain dated observations

## Gated landing refused as "Merge Without Review", PRs 2346-2492 — 2026-11-09/13
Context: gaze REVIEWED and verify-gate APPROVED on notes. What happened: the permission classifier refused `raid_land.py` in interface sessions (2346, 2367, 2378, 2397, 2441) and with gaze and gate run in the same session (2464, 2492); other landings ran unrefused, gaze and gate in the same session among them (2402, 2428, 2436, 2489, 2633, 2675, 2714). A delegate's merge over a NEEDS-AUTHOR verdict was refused (climate-finance-het 2429). Each refused call ran once the author typed "land <PR>". Source: memory/journal/2026/2026-11-09-roar-raid-5c2a37-landing-and-doudou-control.md; memory/journal/2026/2026-11-12-guichet-1541-publish-notes-collection.md; memory/journal/2026/2026-11-13-roar-pr2492-doifetch-pin-v0-4-0.md; memory/journal/2026/2026-11-10-roar-raid-ce1c5a-raid-land-nested-worktree.md; memory/journal/2026/2026-11-10-raid-61f50c.md; memory/journal/2026/2026-12-03-raid-f6eb95-replicate-data-forensics.md; memory/journal/2026/2026-12-06-raid-5b2305-padme-host-probe.md.
Use: try once; on a refusal, park merge-ready and hand the author `Land <PR>` with the ruled tip; never retry verbatim or delegate the retry.

## Post-review commit refused at the gate, PR 2492 — 2026-11-13
Context: gaze REVIEWED with three considers; one commit took two of them, a test among them. What happened: verify-gate refused without spending a round, since no gaze answer covered the new test code. Reaction: a narrow gaze on the new head mutated the code and saw the test fail; the gate approved in round 1. Source: memory/journal/2026/2026-11-13-roar-pr2492-doifetch-pin-v0-4-0.md.
Use: check the tier of the delta. New test code needed a narrow gaze. A bookkeeping-only update in #2716 landed on the mechanical record (memory/journal/2026/2026-12-13-roar-pr2716-ninth-smelt-landing.md).

## Sibling merge voided an APPROVED-bound gate, PR 2402 — 2026-11-10
Context: a sibling PR on the same script landed ten seconds after the gate wrote its record. What happened: the verdict write was refused as stale; no round was spent. Reaction: the executor merged main into the branch (no force-push), a narrow gaze reviewed the merge commit, the gate approved in round 1. Source: memory/journal/2026/2026-11-10-roar-pr2402-codex-reader-raid-3429da.md.
Use: rebase before each gate under current Git rules. Recheck review coverage when the range changes.

## Claims parsed literally, PRs 2223, 2628, 2650 — 2026-11-05/12-02
What happened: a filing PR's `**Ticket:** … (new; filed, not closed)` parsed as a close claim (2223); prose "Closes ticket 1618" parsed as no claim (2628); `raid_land.py` refused a short `**Ticket:** 1626` until it named the path (2650). Source: memory/journal/2026/2026-11-05-pr2223-filing-pr-ticket-line-parsed-as-close-claim.md; memory/journal/2026/2026-11-30-roar-t1618-replicate-findings-15-26.md; memory/journal/2026/2026-12-02-raid-5930f3-sol-6-2-relabel.md.
Use: filings name the ticket on a Refs line, closes on a `**Ticket:**` line with the path; check the parsed claims before landing.
