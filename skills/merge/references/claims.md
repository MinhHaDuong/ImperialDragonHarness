# Close claims and edge cases

When merge reads this: step 0 (parsing the body), step 1 (closing), a
merge that skipped step 1, and the index of where each edge case lives.

## Ticket lines in the body

Close intent is read from the merge request **body** only — never the title:

- `**Ticket:** tickets/NNNN-...` or `**Ticket:** tickets/closed/NNNN-...`
  (bold or bare `Ticket:`) — a **close claim**: step 1 closes and archives
  the named ticket. An already closed and archived ticket is a clean no-op.
- `Ticket-ref: tickets/NNNN-...` — references a ticket **without closing it**
  (for annotating a deliberately-open ticket). Not a claim.
- A request that only files a ticket (every file it touches is under
  `tickets/`) names the new ticket with `Ticket-ref:`, never a close claim:
  the claim would close it at birth, exit criteria unmet. `raid_land.py`
  refuses such a claim on a ticket the request adds (ticket 1492); a request
  that also changes anything outside `tickets/` may file and close in one.
- `Ticket: NNNN` (short form) — a claim, once normalized: when exactly one
  `tickets/NNNN-*.erg` or `tickets/closed/NNNN-*.erg` matches, rewrite the
  body to the canonical path and read it back:
  `python3 "$IDH_ROOT/scripts/forge.py" normalize-claims N` does both and
  prints the claims read back, so the claim audit can see them; exit 1, zero
  or several matches: nothing is written, fix the line by hand. Only a
  4-digit ID alone after `Ticket:` qualifies — never `NNNN-slug`,
  `NNNN, MMMM` or `#NNNN`.
- `Ticket: none`, or no recognised `Ticket` line — the merge closes nothing.
  A malformed `Ticket: tickets/...` path is a stop, not a silent skip.
- Ticket lines inside Markdown code fences are examples and are ignored.
  The fence rules are the CommonMark subset implemented by `fence_map` in
  `$IDH_ROOT/skills/roar/check-close-claims.sh`: a fence closes only on a
  run of the opener's character at least as long as the opener, so a `~~~`
  line inside a backtick fence stays fenced.
- An **unclosed** fence whose remaining text holds a `Ticket:` or
  `Ticket-ref:` line with a `tickets/` path or a short ID: stop and close the
  fence first; the claim would otherwise be dropped or read from fenced text.
- Title prefixes like `chore(0216):` are subject references — they **never**
  close anything.

## Attribution block warning

The attribution block records who planned, wrote, reviewed and gated the
change. Its one record is the review's notes (ticket 1307), both modes:
`writer` entries hold the writer lines, each gaze answer's `attribution` field
the reviewer lines. Nothing on the review path edits a PR body. Check it once
at step 0:

```bash
python3 "$IDH_ROOT/scripts/attribution_record.py" --from-notes pr:N   # no forge: branch:<name>
```

It prints the block, or one `not derivable: <fact>` line per fact it could
not derive (no review, a refused finding or reviewer line, no reviewer left),
and exits 0 either way (ticket 1380). A review with no `step=execute` writer
(an interactive session never records one) gets the landing session as writer,
`route=landing`, at step 5a and in `raid_land.py`: pass `--session-model <your
verbatim id>` (default `$IDH_SESSION_MODEL`; runtime from `--session-runtime`,
`$IDH_SESSION_RUNTIME`, else detected). A raid or hunt writer is never
overwritten. A request opened before the switch, whose notes hold no block, is
checked from its body:
`printf '%s\n' "$body" | python3 "$IDH_ROOT/scripts/attribution_record.py" --pr-body`
(a strict check: it may exit 1).
On a forge, step 5a renders the salvaged notes block into the body, one
whole-block edit read back (`--render-pr N`); with no forge the block stays on
notes. `raid_land.py` runs both. `ok` is clean; `not derivable: <fact>` is a
warning; any other output or exit is `unchecked`, which is not an all-clear.
**Never refuse** on it: a lost fact costs the record, not the merge. Surface
the warning in your report and let the author decide whether to complete the
block first.

## Line formats

The one home of the block's line shapes; raid, hunt and gaze cite it and do not
restate the fields. Facts come in order: `kind`, `pr`, writers, then reviewers.
The block assembled from notes keeps that order whenever a writer line was
recorded, so writers may be recorded at any time:

```bash
python3 "$IDH_ROOT/scripts/attribution_record.py" --record-writer '<line>' --unit pr:N   # or branch:<name>
```

writes a `writer` entry on the unit's review, locally, no network call (a unit
with no review yet gets one, opened on the current branch or `--branch`); the
latest line per `step=` wins. A no-forge unit's `pr:` line reads
`pr: branch:<name> · merged …`.

Pass `--writer-session <id>` for a Codex or Claude transcript with a verifiable repository,
`--writer-launch <seat-id>` for a recorded launch, or `--interactive-writer` when
the current interactive session wrote the change.

```text
writer: step=execute · runtime=claude · model=<provider>/<model-id> · effort=not-stated · route=<route> · independence=not-stated
reviewer: step=review · seat=correctness · runtime=codex · model=<provider>/<model-id> · effort=not-stated · route=<route> · independence=cross-family · status: ran
```

- Writer: `runtime`, `effort`, `model` (verbatim provider-qualified id), plus `step`
  (`plan`, `execute`; distinct per line), `route`, `independence`. `effort`, `route`
  and `independence` take `not-stated` when unknown.
- Reviewer: `seat`, `runtime`, `model`, `status: ran|failed|skipped`, plus `step`,
  `effort`, `route`, `independence`; `finding:` lines follow a `ran` reviewer.
- Writer and reviewer lines accept an optional script-generated `session=`.
  It holds an opaque session or launch ID, a Claude session ID followed by
  `.<agent-id>` for a child transcript, or `not-stated` when evidence is missing.
- A reviewer without an observed model uses `model-state=not-observed` in place
  of `model=` and includes `requested=<pin>` when available. The attempt and its
  findings are captured. Model scores omit the attempt and any labels reported
  only by reviewers with no observed model, whether adopted or confirmed later.
- Explicit masking replaces `model=` with `model-state=runtime-masked` and
  `model-evidence=<path:line>`.
- Gaze generates reviewer lines from the plan and launcher evidence
  (`gaze_close.py`, ticket 1303). A bare observed model id takes the seat's
  `family` as provider prefix. Every answer's lines join the block, one per attempt.
- Check with `--from-notes` (strict), or `--pr-body` for a body: the block, `missing` or `invalid: <reason>`.

## Repair

A merge that skipped step 1 lands the code and drops the claim with no
output; `erg check` passes either way. First confirm no close commit rode
the merge request; if one did, there is nothing to do. Otherwise, on a new
branch: `erg close <ID> <reason>` edits the ticket and moves it into
`closed/` but stages neither, so stage both sides before the commit,
`git add -u tickets/ && git add tickets/closed/<ID>-*.erg` — `add -u` alone
commits the deletion and silently drops the ticket.

## Where each case lives

| Case | Where |
|---|---|
| Body-claim grammar: fences, short ids, `Ticket-ref` is not a claim | above |
| Close-commit text `ticket(<ids>): close and archive — PR #N` | step 1 |
| Never arm auto-merge on a gated base; disarm a stray one | step 5 |
| Mark a draft ready | step 2 |
| No `--delete-branch` | step 6 |
| Re-recording after the base moves | step 4: spends no review round |
| Approval covers the head (bookkeeping delta at most); gate record on the same head | merge § Gating tiers and § Before merging; step 6 pins it |
| Body edited after approval | step 3: re-read and compare the claims with the ruled set |
| Attribution-block warning | § Attribution block warning |
