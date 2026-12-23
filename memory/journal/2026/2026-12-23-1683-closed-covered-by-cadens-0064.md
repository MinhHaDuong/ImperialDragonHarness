# 1683 closed without code: a cadens alert already covered it

## Context

Ticket 1683 (a failed transcript push from doudou to padme goes unnoticed) was
filed during the 1681 raid from a remark the author made mid-run. PR #2796
carried it. Its `## Receiver review` was added in a later commit, abbd70167,
whose message says "required by landing check".

## Observables

- The receiver review found no duplicate, having searched `tickets/` and
  `tickets/closed/` of the harness only, and gave ownership to the harness
  because the push script and the drop-in live there.
- A raid on 1683 (raid log id 76f1a3) chose a `runtime.py notify` popup from
  the push script. Its Imagine phase read harness files and doudou's installed
  units; `cadens-collection-alert.timer` was in the timer list it printed and
  was not followed up. The author stopped the raid before any edit; the
  Blind-Spot agent was stopped before it reported.
- The author then asked whether 1682 and 1683 were sysadmin jobs belonging to
  the doudou project. Reading that project showed `doudou-alert@.service`
  (mail on a failed system unit; its script uses `runuser`, so a user unit
  cannot call it as is). The first answer recommended creating a ticket store
  in doudou and transferring 1683 there.
- The author asked to extend the case to 1681. Reading cadens for that showed
  cadens 0064 (cadens PR #85), whose timer was installed on doudou on
  2026-12-23 at 08:52: a daily per-host coverage check on padme, with a desktop
  notification when a host's archive has nothing newer than 7 days, or when
  padme could not be asked for 7 days. The transfer recommendation was
  withdrawn.
- 1681 and 1682 were judged correctly filed in the harness: 1681 changes the
  shared archive code; 1682 was opened by the harness's own after-merge gate.

## Outcome and decisions

- Author decision, 2026-12-23: close 1683 as covered by cadens 0064. PR #2797,
  ticket-only, merge commit 530914c7f; the review is corrected in the ticket.
- Limits recorded in the ticket: 7-day delay, partial pushes can pass unseen, a
  week without sessions is a false alarm. No stale case was triggered live.
- `ExecStartPost=-` and its test pin are unchanged. doudou still has no ticket
  store.
- The after-merge run on 530914c7f passed (4083 passed, 30 skipped). It took
  718 s for the tests while another session's suite ran on the same host, so
  the 600 s `wait-after` bound expired once before the record existed.
