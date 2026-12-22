# After-merge red 1682: doudou's node lacks TypeScript support; seat consent gate on the padme door

## Context

Ticket 1682, opened by the after-merge runner on main tip f5c59ed8995f
(merge of PR #2792, ticket-only): pytest-guard failed 24 tests, all in
`tests/test_pi_bash_default_timeout.py`, which drives
`adapters/pi/extensions/idh-guard.ts` under `node --experimental-strip-types`.
The author's hypothesis in session: doudou's Node lacks TypeScript support,
not PR 2792; the author recalled a same problem on padme.

## Observables

- doudou's node is the Ubuntu package `nodejs 22.22.1+dfsg+~cs22.19.15-1ubuntu1`,
  `process.features.typescript=false`; a two-line `.ts` file reproduces
  `ERR_NO_TYPESCRIPT` under the flag. The after-merge gate record on
  f5c59ed8995f (host doudou, 2026-12-22T21:12Z) lists the same 24 tests.
- PR 2792's merge commit touched only `tickets/` (git show --stat), so it
  cannot have affected the tests.
- Gate-note history (`refs/notes/gate`, 2344 records): the failure occurs
  only on doudou (f5c59ed8995f 21:12Z and 1c2ea4b51 21:20Z), never on
  padme. padme has no system node; it runs an official tarball node
  v22.23.1 in `~/.local/bin` (`features.typescript="strip"`), and the
  after-merge hook prepends `$HOME/.local/bin` to the runner's PATH
  (`hooks/reference-transaction` lines 282-289). The last green after-merge
  record (3dc9a2665, 2026-12-21) ran on padme. The recalled padme incident
  is not in the record: padme's tarball predates the test (installed
  2026-09-02, test added 2026-12-04).

## Outcome and decisions

PR #2794 (branch t1682-node-ts-skip, merge commit 9c3305dff) extends the
file's existing `shutil.which("node") is None` skip to a capability probe
(`node -p process.features.typescript`, falsy set `"", "false",
"undefined"`). Evidence: doudou `make check-tests` on the candidate 4076
passed / 30 skipped; positive control on padme with the unfixed code 25
passed; probe truth table 5/5. Ticket 1682 closed by the merge. The host
asymmetry was left in place: doudou keeps the distro node and skips the 25
tests; giving doudou a capable node was offered to the author as an option.

## Review operations (same session)

- First gaze pass: the correctness seat on the padme door timed out at the
  240 s cap; the pass returned ESCALATE (missing seat). The verify-gate
  admission refuses an ESCALATE latest answer, so the remedy was a re-run,
  not a gate override. Re-run with cap raised to 480 s: the seat reported
  in 320 s (padme provider latency, not model size), verdict concerns,
  nothing blocking; pass result REVIEWED; verify-gate round 1 APPROVED.
- Cross-family seats were unavailable: the launcher refused the codex door
  (gpt-6.1-terra, routed for gaze seats by the standing exception of
  2026-12-11, ticket 1660) and the albert provider, both for lack of
  `cross_family_spend` consent — the host key is checked at launch and
  overrides the routing exception. The padme provider (the session's own)
  is the only door that launches without consent.
- Seat findings, recorded on notes and not adopted: the probe reads
  `process.features.typescript` without the flag the driver passes (a false
  skip is plausible on node 22.6-22.17 hosts; neither fleet host is in that
  range); a node hanging on `-p` raises TimeoutExpired at collection instead
  of skipping; the capability spawn runs per xdist worker at collection even
  in check-fast (~4x50 ms against a 55 s suite); no test pins the probe's
  own decision.
- Attribution: the seat's model was `not observed` at both gaze closes
  (headless CLI self-report absent), so the notes attribution field stayed
  empty; the reviewer lines were hand-completed for the capture record from
  the launcher-set `worker:` header, with durable evidence in
  `memory/evidence/2026-12-22-pr2794-seat-identities.md`.