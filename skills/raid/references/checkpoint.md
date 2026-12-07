# Raid and hunt — the 30-minute checkpoint

Loaded from `skills/raid/SKILL.md` § Checkpoint and `skills/hunt/SKILL.md`
§ Detach. Tracker 1649, ticket 1650; evidence: arena 1231's long-run replay.

An outside observer reads, classifies, and records a run still going 30 minutes
after launch. If the run is still active, apply the action
below. The existing circuit breakers retain their own windows and authority.

## Who observes

| Run | Observer | Self-check |
|---|---|---|
| Executor in a raid | the raid orchestrator, reading the state itself | no |
| Hunt detached from an interactive session | that launching session: one call to a cheap model per the route skill, the state in its prompt | no |
| Hunt started inline by the author's own message or a headless command, with no agent's launch brief | the run itself, at its first phase boundary past 30 minutes, or at its end if none came: one call to a cheap model per the route skill | yes |

An executor started by another agent's brief (a raid, a detached hunt) never
self-checks: its launcher observes. The executor never classes its own run: in
the self-check the model call is the reader, the executor only hands it the
state.

## The arm

At launch the observer arms its own wake, separate from the raid-breaker stall
arm, which fires early (`STALL`) and only once:

```bash
python3 "$IDH_ROOT/scripts/runtime.py" wake arm --after 1800 \
  --cmd "echo CHECKPOINT ticket=<id> launched=<epoch>"
```

Read the answer as `references/sitrep.md` § Wake sources says. The run is read
at whichever comes first:

- **The wake**, with the executor still running: read it now.
- **The executor's return**, on every runtime: a wake can be handled late (Pi
  delivers once the session is idle, Codex queues, a busy session reads it
  after its current call, a `NOOP` runtime has none). Compare the return time
  with the launch time. Within 30 minutes: nothing to record. Later and not yet
  read: read what it left (transcript, report, diff) and record it, with the
  run's true elapsed time, before the commit that closes or lands its ticket;
  with nothing left to read, record `class=missed` and `evidence=none`: the
  checkpoint was missed, not passed.

A wake for a run already recorded, or already returned within 30 minutes, is
dropped. A checkpoint wake is not a sitrep wake: the initial checkpoint does not repeat. No
disarm: in a raid `wake disarm` would also cancel the sitrep cadence. On a
`NOOP` runtime a run still going is also read at the observer's next boundary
past 30 minutes (wave boundary, sitrep, breaker event). Known limit: a
launcher whose session ends before the executor returns leaves no record.

## What the observer reads

Side effects alone (diff, commits) cannot separate loop, slow_model and
advancing: arena 1231 needed the session's turns. Read, in this order, what
exists:

- `transcript`: the run's transcript, where the runtime exposes it to the
  observer (turn count and spacing, repeated commands, the last turns);
- `state`: the short state the executor keeps at `$W/.tmp/hunt-state.md`
  (`skills/hunt/SKILL.md` § Carry out the plan): phase, exit criteria done and
  remaining, what blocks;
- `diff`: `git -C <worktree> diff --stat <base>...HEAD`, uncommitted changes
  included, and commits since the base;
- `report`: the executor's final report, for a run read after its return.

The executor's worktree is found with `git worktree list` (hunt names it
`t<id>-...`). Record which sources were read; a class from the diff alone is
weak and says so by its `evidence=diff`.

## Classes

One class per reading, from the author's ruling (2026-12-04):

| Class | Reading |
|---|---|
| `hang` | no new turn for 20 minutes or more |
| `loop` | turns continue, no edit; the same command, failure or file read repeats |
| `too_big` | real progress, but the exit criteria left would take another run |
| `overspecified` | the diff grows in edge cases: regexes, allowlists, classification tables, "except when" branches, tooling to settle what a crude rule plus a measurement would |
| `slow_model` | few turns, minutes apart, little done; the model is the bottleneck |
| `advancing` | progress toward the exit criteria, nearly done or plainly on course |

`missed` is not a class: it marks a record with no reading (§ The arm).

## Thresholds and actions

Record the classification before intervening. In a self-check, the outside
reader returns the class and the inline hunt carries out the corresponding
action at the phase boundary. For a late reading after the
executor returns, or for a missed checkpoint, record only.

| Class | Threshold or evidence | Observer action |
|---|---|---|
| `hang` | At least 20 minutes without a new transcript entry. Check whether a tool is still making progress before intervening. | Apply the existing stall and tool-timeout procedure. |
| `loop` | In the last 10 minutes, at least five turns, no edits, and the same command or result tail at least three times. Confirm that the attempts made no progress toward an exit criterion. | Stop the run, preserve its work, and re-ticket with the repeated failure and diagnosis. |
| `too_big` | Work is moving, and the remaining exit criteria need another run. | Preserve and verify a coherent first child for landing, then file the remainder under the tracker. |
| `overspecified` | The diff adds edge-case handling or tooling beyond what the core case requires. | Stop and re-scope around the simplest rule that covers the observed case. Record the cases it leaves and check whether they occur. |
| `slow_model` | Sparse turns with minutes between them and little progress. Check that model turnaround accounts for the delay. | Preserve the state and propose a route change through the existing relaunch procedure. |
| `advancing` | Recent progress and a concrete, bounded remainder. | Allow one 30-minute extension. If still running at expiry, review the remainder and decide through the existing escalation procedure. |

For an extension, schedule the follow-up for 30 minutes from the reading
using the observer's wake mechanism and a distinct
`CHECKPOINT_FOLLOWUP` marker with the same ticket and launch epoch. On receipt,
review the remainder rather than recording a second initial classification.
If the runtime cannot deliver a wake
while busy, check at the first observer boundary after expiry. Drop the
follow-up if the run has returned.

Arena 1231 fitted the 20-minute silence threshold on one hang. Its loop signal
caught all three labelled loops and also flagged one overspecified run. Tool
and edit counts did poorly on size and overspecification, so those classes
require the observer's judgment. Arena 1111 supplied two live advancing cases:
0452 Q3 was checking commit placement after implementation and testing, and
0673 Q3 was reviewing the final state after committing and cleaning up. Both
finished OK a few minutes after the checkpoint. These cases support allowing
bounded work to finish. The 30-minute extension is an operating choice.

## The record

Fixed keys, the same in the raid log and the ticket note, values without
spaces, so ticket 1652 parses both:

```
ticket=<id> elapsed=<minutes> class=<class> observer=<role>:<model-id> evidence=<transcript,state,diff,report|none> runtime=<executor runtime> model=<executor model-id>
```

`role` is `orchestrator`, `launcher` or `self`. The outcome (merged, escalated,
abandoned) is not recorded here: it joins by ticket id at close.

**Where it lands.** Never in the executor's worktree while the executor runs
(a commit there races its branch):

- At once, in the raid log: `python3 "$IDH_ROOT/scripts/raid_log.py" append
  CHECKPOINT raid=<id> <keys>`. A launcher outside a raid uses
  `raid=hunt-<ticket>`; the log is per repository and outlives the worktree.
- On the ticket, once the executor has returned:
  `${ERG:-tickets/erg} log <id> "note checkpoint <keys>"` on the PR branch, in
  its worktree (check `git rev-parse --show-toplevel` first, or `git -C <path>`).
  A raid folds it into the commit that closes the ticket on the branch before
  gating (`skills/raid/SKILL.md` § Phase 6); a launcher outside a raid commits
  it on the PR branch alone, a ticket-only bookkeeping delta. Without a forge,
  hunt has already closed and archived the ticket on the branch: log it there
  with `${ERG:-tickets/erg} log <id> "note checkpoint <keys>" tickets/closed`
  and commit before the local land. A self-check
  writes it on its own branch at once, before the branch's final push: that
  branch is its own.
- A parked or killed run: the main-repo `tickets/` directory, with the
  circuit-breaker note (`references/circuit-breakers.md`).
