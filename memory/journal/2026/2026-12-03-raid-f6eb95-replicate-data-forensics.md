# Raid f6eb95: replicate data forensics from the I4R checklist (PR 2675)

Date: 2026-12-03 · ticket 1645 · merged 85e3857

Context: single-ticket raid adapting items 1-7 of the Institute for
Replication's audit checklist (AI-audit-protocol @ 00501a7, CC BY 4.0) into
`skills/replicate/references/data-forensics.md`, with item 5 gaps in
`published-arithmetic.md`. The orchestrator implemented inline; per-ticket
reimagine skipped, Blind-Spot pass run.

Events:
- The Blind-Spot pass (Sonnet) pointed out that `reproduce/`, `out/` and
  `report/` are committed while only `data/` is git-ignored, and that
  `data-audit.md` already required literal unmatched-key samples. The draft
  then routed row-level extracts to `data/` and added a carve-out for
  personal-identifier keys.
- Gaze round 1 returned FINDINGS: that carve-out still allowed key hashes in
  tracked evidence; a hash of a phone number, ID or birth date is recoverable
  by enumeration. Fixed in 31b62b9; round 2 REVIEWED with four considers,
  three adopted in 941a1e6; round 3 REVIEWED.
- `scripts/check-agnostic.sh` flagged the attribution link to github.com; it
  was kept behind a `harness-extension-point` marker because CC BY asks for a
  link to the licensed material.
- verify-gate APPROVED round 1 at 941a1e6; `raid_land.py` merged and synced.
- All three gaze runs' Sonnet seats ended with "seat consistency: model not
  observed" in `gaze_close.py` (exit 2); their reviewer lines are absent from
  the captured attribution record.

Outcome: merged; no follow-up ticket filed.
