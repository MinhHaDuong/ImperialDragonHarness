# Raid 6a5c99: three received tickets, two landed, one split — 2026-12-04

Context: author's request "receive the tickets proposal, reimagine, raid all 3"
on three ticket-only PRs filed from other projects: #2669 (1644, replicate
typology, from toulouse-games-2026), #2684 (1648, Pi bash default timeout) and
#2685 (1649, long-run checkpoint policy), both from arena 1221. They had sat
open for 4 h to 1 day; until merged, `erg ready` showed 0 open tickets.

Events:
- Imagine: three Opus receiving reviews (accept with corrections; accept with
  corrections; decompose) and a Fable Blind-Spot pass reporting 5 material
  omissions. Two changed the plan: replaying series 1221's 2032 completed bash
  calls found none untimed past 300 s, and arena legs run with no orchestrator,
  so 1649's checkpoint cannot run where it would be calibrated.
- Receipts logged on each ticket branch; the three ticket PRs landed at their
  heads before any execution.
- Author rulings in one question round: the four 1644 corrections accepted
  (labels E/S/X, design change stays a separate proposal, E only when
  re-estimated, mechanism feeds the 1620 appraisal); typology for new plans
  only, worked example from paper 3 plan v1 (approved plans are hash-bound);
  1649 "replay first".
- 1648, PR #2690: Sonnet coder, gaze self-only REVIEWED. Opus gate round 1
  REROLL: the "default fired" note matched /timed out/i, so a curl rc 28 under a
  defaulted call blamed the harness; also an override above Pi's maximum
  (2147483 s) broke every bash call. Fixed (exact Pi message, cap); round 2
  APPROVED; merged at 82ab986. Live smokes with a 3 s override on Pi 1.4.0 and
  1.8.0 showed the note; the 600 s default was not observed firing in real time.
- 1644, PR #2691: Sonnet coder, gaze round 1 FINDINGS (new reference not
  named from SKILL.md, caught by test_skill_reference_pointers, missed by
  check-fast), round 2 REVIEWED; Opus gate APPROVED round 1; merged at acae57b.
  Gate notes, not acted on: C5 typed S3 without the design caveat given C11;
  type X shares its letter with the plan's extras X1-X4 (ruling 4 chose X).
- 1649 split by PR #2692: tracker; children 1650, 1651, 1652 deferred and
  blocked by arena 1231. Arena 1231 (replay) committed on arena branch
  `ticket-harness-1649-replay` (d6c7e79), not merged; the arena session was not
  reachable by message.
- No seat from another model family reviewed either code PR: gazes were
  self-only (Sonnet), gates Opus.

Outcome: 1644 and 1648 closed on main; 1649 open as tracker; handoff to arena
pending its receipt of 1231.
