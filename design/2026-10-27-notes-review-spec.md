# Git-native review storage

The author [accepted the design](../tickets/closed/1277-1252-design-git-notes-review-schema-ids.erg)
on 2026-10-27. This contract includes subsequent decisions. The
[transport trial](2026-10-27-notes-transport-trial.md) records the experiments.

IDH stores reviews of both PRs and branches in `refs/notes/review`. All writes
go through [review_notes.py](../scripts/review_notes.py). The normal route
combines local review with a forge PR merge. A repository without an upstream
can use a local gated merge. Mechanical checks have their own record on the
merge candidate in `refs/notes/gate`.

## 1. Rebase survival

One review owns one note. The anchor is the Git blob ID of the bytes
`idh-review <review_id>\n`, including the final newline. The helper computes
the ID without storing the blob. Rewriting branch commits leaves the anchor
unchanged. Never prune review notes. Git would treat those anchors as missing
objects and remove the reviews.

Each request retains its examined commit at
`refs/review-heads/<review_id>/<request_id>` so later rounds can compare
against it after a rebase or branch deletion. Keep these refs by default.
Explicit housekeeping may remove only heads already included in main.

Each entry records the range from the merge base to the head. Its
`range_patch_id` is the first field of
`git diff <merge_base>..<head> | git patch-id --verbatim`, or the empty string
for an empty diff. Whitespace matters in code such as Python. Context changes
can invalidate a match even after a clean rebase. Matching patches carry
review of the diff. Mechanical checks still test the merge candidate.

## 2. Transport

With no remote, operations stay local. Otherwise `setup` installs the fetch
patterns `+refs/notes/review*:refs/notes/origin/review*` and
`refs/review-heads/*:refs/review-heads/*` plus the `cat_sort_uniq` merge
strategy. The wildcard tolerates a remote with no reviews. Only the tracking
ref receives forced notes fetches. Pushes are explicit and never forced.

- `refresh` fetches, checks, and integrates remote notes, then checks the
  retained heads. It never pushes. The helper fast-forwards when possible
  and merges divergent histories by line union with `cat_sort_uniq`.
- `find` refreshes before lookup. If the remote notes are unreadable, a local
  match comes with a warning. Without a local match the lookup refuses.
  On a successful read, exit 1 with no diagnostic means no matching review.
- Gaze and verify-gate append answers and verdicts locally, then launch
  `sync --if-idle` in the background. A busy sync lock skips that attempt.
  `sync` retries rejected notes pushes up to five attempts in total, fetching
  and integrating again each time. It also attempts to push all retained heads.
- Before merge, `push-landing <branch>` synchronously refreshes, checks the
  latest review for conflicting rounds (§8), pushes the notes ref, and pushes
  the retained heads for requests naming that branch. It skips missing local
  refs from older reviews. For the landing review it tries to fetch a missing
  ref, then reconstructs it from the request if the commit survives. A missing
  commit or failed push stops the merge. Without a remote or a local request
  for that branch the command does nothing.
- For explicit delivery verification, `publish <entry-id>...` syncs, refetches,
  and checks that the remote tip matches the local tip, the named entries are
  readable, and each required remote head matches its request. Only
  `retrievable` exits zero. A host unable to push notes can relay a JSONL
  `export` to a host that can `import` and `publish`. The receiving host also
  needs the examined commits and their refs.

## 3. Storage layout and entry format

Each append adds one JSON object on one line. Readers skip blank separators
and order entries by `(ts, id)`. This lets concurrent appends to the same
review survive line sorting and deduplication. Corrections append new entries.

Common fields are `ts` (UTC), `id`, `v` (1), `kind`, `review_id`, `request_id`,
`author`, `publisher`, `head`, `base`, `base_ref`, `merge_base`, `range_patch_id`,
and `links` (entry IDs).

| Kind | Content |
|---|---|
| `request` | Branch, optional PR unit, intent, range description, and any delta (§4) |
| `answer` | Gaze’s `run_id`, `result` (REVIEWED, FINDINGS, or ESCALATE), `seats`, `text`, `attribution`, and forge read status |
| `writer` | One `writer:` attribution line |
| `verdict` | Gate session UUID, round, verdict, evidence IDs, candidate if available, verdict text, and forge read time or `unread` |
| `abandon` | Explicit request and reason for local listing purposes |

The generic `add` interface also accepts `plan`, `report`, and `link`. Gaze
records its synthesis in an answer. Historical entries and fields remain
readable through `show` without migration.

## 4. Requests and findings

`open` creates the first request. A later `request` links the prior request
and its answers. The helper attempts to include `git request-pull` output as
`what` and a `git range-diff` as `delta` when the previous head is available.
The caller can supply `why`, `intent`, and `tickets`. Intent guides the review.
Gaze’s plan check assesses what the run covered.

**Every answer’s text counts.** Verify-gate reads the `text` of all answers
in `show <review_id>` and checks findings against subsequent changes and
responses. A later answer may focus on one fix and omit earlier findings.
IDH keeps no separate register of open findings. Legacy report fields,
dispositions, and scope labels do not determine admission. Human and Copilot
reviews on the forge still count independently.

## 5. Identifiers

- `review_id` identifies the whole review across runs, requests, and gate
  sessions. `find --unit pr:<n>` resolves a PR by number because branches can
  be reused. `find <branch>` excludes reviews that acquired a PR unit.
- A PR can adopt a branch review by adding a request with `unit: pr:<n>`.
  The latest branch answer must retain its range (§8), and the PR must carry
  that head or add only bookkeeping. Adoption preserves the review ID, answers,
  and gate rounds. Later requests inherit the PR unit.
- Gaze setup pins `review_id`, `request_id`, and a fresh `run_id`. Close binds
  its answer to that request even if a newer request arrived during the run.
  A head mismatch refuses the answer. Verdicts bind to the admitted head.
- `gate_session_id` identifies a gate session. All sessions share the same
  two-round budget for a review.

## 6. Protection and integrity

Local appends and merges share a lock in the Git common directory. Separate
clones reconcile through Git. The helper compares remote history and SHA-256
entry digests against the clone’s last sync and local entries. It warns on
rewritten history, missing entries, or moved heads and restores dropped entries
that survive locally. Conflicting contents under one ID stop integration.
These unsigned records cannot establish authorship or recover evidence lost
from every clone.

## 7. Reading the record

Use `python3 scripts/review_notes.py` with the following commands.

| Command | Result |
|---|---|
| `show <review_id>` | Local JSONL history including all answer texts, timestamps, and IDs |
| `answers --unit pr:<n>` | All answer texts, oldest first, after lookup |
| `answers --unit pr:<n> --latest --json` | Latest answer metadata for polling |
| `coverage <review_id> <head> --base-ref <base>` | Matching answer by head or patch |
| `gate <review_id> <head> --base-ref <base>` | Admission decision and next round |

Gaze and verify-gate may post one-line pointers on the PR after writing the
notes. A failed pointer leaves the record intact. Merge renders attribution
from the notes into the PR body before landing.

## 8. Gate admission and verdicts

`gate` refreshes and counts recorded verdicts across sessions. A failed
notes fetch leaves a `stale` warning. Verify-gate records the warning in
its verdict because the local count may be incomplete. Pass the current
base ref, especially after retargeting. An unresolved base blocks admission.

The helper searches answers newest first. An equal head matches when the
base ref or merge base is unchanged. An equal **nonempty** verbatim range
patch ID also matches. If no answer matches directly, either exception can
admit the head provided the prior range survives. A prior range survives
when the base ref, merge base, or nonempty range patch ID for that prior
head stays the same.

- `reroll-fix` applies in round two after REROLL. The fix descends from the
  ruled head or carries every distinct verbatim patch ID from its non-merge
  commits since their common ancestor. The latter requires a nonempty set
  and allows a rebase followed by a fix.
- `bookkeeping` applies when the delta since the latest answer’s head is
  empty or bookkeeping according to `merge-gate.py tier --since`.

No answer, an ESCALATE result on the latest or matching answer, a recorded
ESCALATE verdict, or a third round blocks admission. A refusal spends no
round. Admission allows verify-gate to evaluate the evidence and criteria.

`verdict` rechecks admission and derives the round before appending APPROVED,
REROLL, ESCALATE, or NEEDS-AUTHOR. Round two cannot REROLL. A concurrent
verdict detected for the same round requires escalation. After refresh,
`push-landing` refuses duplicate rounds or more than two recorded verdicts
for the landing review.

## Local request listing and abandonment (ticket 1450)

`python3 scripts/forge.py --forge none list --state open|merged|all` reads
one pinned local `refs/notes/review` snapshot without setup, fetch, or push.
Call the existing refresh operation separately when a remote update is wanted.
Each row is the latest request (chronological UTC timestamp, then entry ID) of one native review;
reviews that ever acquired a `pr:<n>` request are excluded in their entirety,
including their earlier native requests. Branch-name reuse preserves separate
review IDs. Rows are newest request first, then filtered by state/head and limit.
All native rows are classified before filtering so unreadable required evidence
cannot disappear behind a filter.

The gh row keys are preserved. For this backend `number` is the opaque review
ID, never a fabricated numeric PR number; rows add `state`, `review_id`, and
`request_id`. `title` comes from `why`, `body` from `intent`, `auto` is false,
and repository fields are false/null. `mergedAt` is null because ancestry
establishes inclusion, not a defensible landing date.

An explicit `abandon` event for the selected request makes its listing state
`ABANDONED`, taking precedence even if that head is subsequently included in
the base. Otherwise the request is `MERGED` when its pinned head is an ancestor
of the recorded `base_ref`'s current local tip, and `OPEN` otherwise. Deleted or
moved branches never imply abandonment. Missing required head/base objects or
an unsuccessful ancestry read are unavailable evidence. A negative ancestry
result in shallow history is conservatively unavailable; a positive proof of
inclusion remains usable. Abandonment preserves
the original binding and can be read without resolving the deleted branch.
A later request starts a new submission; an old abandonment event cannot close
it. This is listing state, not an additional merge or gate veto.

Use `python3 scripts/review_notes.py abandon --review <review-id> --request
<request-id> --reason <text>` to append the event locally under the existing
notes lock. The request is mandatory; generic `add` cannot write abandonment.
No lifecycle framework, branch-deletion inference, or implicit transport is added.

Exit 0 supplies rows (including `[]` for a readable store with no requests).
Exit 3 means the notes ref is absent; a present dangling symbolic ref is
unreadable evidence, not absence. Exit 2 with empty stdout means Git could
not inspect the store, a note/required field is malformed or undecodable, an
entry ID conflicts, a binding is invalid, or required ancestry is unavailable.
The listing's strict reader does not change the existing lenient history readers.

Manual route if the listing helper cannot run: read the local notes tree at a
pinned commit, parse every nonblank JSON line, group requests by review, exclude
all PR-adopted reviews, then apply the event and ancestry rules above before
filters. Preserve missing/unreadable distinctions and record the selected request
IDs and unavailable checks. This costs one note read per review and two commit
resolutions plus an ancestry check per non-abandoned native review; no remote
access is needed. To record abandonment without a working helper, preserve the
intended review/request/reason for later helper replay; never infer that the write
happened or silently edit notes around the helper's locking/binding requirements.

`project-state.py` can consume the rows. The current dashboard script still
fetches origin and reads origin/main before listing, so this capability does
not make that complete dashboard work in a remote-less repository. Notes
remain an evidence store, without a standalone forge interface, CI runner, or
access-control guarantee. Ticket 1445's documentation must state these limits.
