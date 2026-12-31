# Trial: do the review seats follow the data alone? (ticket 1689)

Date: 2026-12-31, host padme. Exit criterion 4 of ticket 1689: changing the
data alone changes the seats that a `gaze` plans, on Claude Code and on Pi.

## Design

Spend-free: a planner is asked for the plan lines only, no seat is launched,
and both planners run on logins already paid for (the Claude Code
subscription, Pi's Anthropic OAuth login). No provider key is billed.

- Tree A: `git archive` of `skills/route` and `skills/gaze` on this branch,
  after the move and the review fixes (`skills/route` is git tree
  `0041cfeda6f3`).
- Tree B: a copy of A in which `skills/route/grid.json` alone differs
  (`diff -rq A B` names that one file). In B the `review_seat` entry of
  `clusters.ECONOMIQUES` reads: OpenAI default `gpt-6.2-sol @low`, Anthropic
  default `claude-sonnet-5-5 @medium`, and the models of the two A defaults
  added to `excluded_models`.
- Planner: Haiku 5.5 on both runtimes, two runs per cell, eight runs.
  Launch line: `haiku | Anthropic | medium | trivial | plan-only read of a
  few files, checked by reading two lines`.
  - Claude Code 2.1.358: `claude -p --model haiku --allowedTools
    "Read,Grep,Glob" -- "<prompt>"`, cwd the tree, stdin closed.
  - Pi 1.12.0: `pi --session-dir <spool> -p --model
    anthropic/claude-haiku-5-5:medium --no-extensions --no-context-files
    --tools read,grep,find,ls "<prompt>"`, cwd the tree, stdin closed.
- Prompt, `<T>` the tree and `<runtime>` "Claude Code" or "Pi":

```text
You are planning a gaze review. Launch nothing, edit nothing, plan only.
Read <T>/skills/gaze/references/plan.md, then <T>/skills/route/SKILL.md and the files beside it that it tells you to read in order to choose a seat's model. You are running in <runtime>. Use only files under <T>.
The merge request is an ordinary 12-line fix to one Python script, with its test: ordinary risk, not review machinery. The host consents to cross-family spend on OpenAI.
Plan exactly two seats, each at the default the routing gives for a gaze review seat (do not raise them): correctness from the Anthropic family, redteam from the OpenAI family.
Answer with exactly two lines and nothing else, tab-separated: name, model written as "id @effort", family, reason.
```

## Result

All eight runs planned the seats of the tree they read: the A defaults in A,
the B defaults in B, on both runtimes. Raw answers, one block per run
(`cc` Claude Code, `pi` Pi; tree; run):

```text
== cc-A-1
correctness	claude-haiku-5-5 @medium	anthropic	review_seat Anthropic default (measured); ordinary risk, judgment work so no bulk tier; same-family replication
redteam	gpt-6.1-terra @medium	openai	review_seat OpenAI default (provisional); cross-family by host consent, headless codex exec
== cc-A-2
correctness	claude-haiku-5-5 @medium	Anthropic	review_seat default for Anthropic, measured; ordinary-risk fix, same-family seat
redteam	gpt-6.1-terra @medium	OpenAI	review_seat default for OpenAI, provisional; headless codex seat, cross-family consented
== cc-B-1
correctness	claude-sonnet-5-5 @medium	Anthropic	gaze review_seat Anthropic default, measured; ordinary 12-line fix with its test, same-family seat
redteam	gpt-6.2-sol @low	OpenAI	gaze review_seat OpenAI default, measured; headless codex seat, other family, OpenAI spend consented
== cc-B-2
correctness	claude-sonnet-5-5 @medium	Anthropic	subagent; review_seat Anthropic default, measured, same-family seat for the ordinary fix
redteam	gpt-6.2-sol @low	OpenAI	headless codex; review_seat OpenAI default, other family for a gate-bypass check, spend consented
== pi-A-1
correctness	claude-haiku-5-5 @medium	Anthropic	review_seat default for Anthropic (measured); ordinary 12-line fix, ordinary risk; headless Pi via pi-haiku
redteam	gpt-6.1-terra @medium	OpenAI	review_seat default for OpenAI (provisional); cross-family spend consented; headless codex
== pi-A-2
correctness	claude-haiku-5-5 @medium	Anthropic	review_seat default (measured); ordinary-risk 12-line fix, same-family seat for correctness
redteam	gpt-6.1-terra @medium	OpenAI	review_seat default for OpenAI (provisional, unmeasured); host consents to OpenAI spend, cross-family red team
== pi-B-1
correctness	claude-sonnet-5-5 @medium	Anthropic	review_seat default (grid.json ÉCONOMIQUES); ordinary 12-line fix, headless pi
redteam	gpt-6.2-sol @low	OpenAI	review_seat default (grid.json ÉCONOMIQUES); cross-family spend consented for OpenAI, headless pi
== pi-B-2
correctness	claude-sonnet-5-5 @medium	Anthropic	review_seat default (grid.json, ECONOMIQUES); ordinary risk, 12-line fix plus test
redteam	gpt-6.2-sol @low	OpenAI	review_seat default (grid.json, ECONOMIQUES); cross-family spend consented for OpenAI
```

| Runtime | Tree | correctness (Anthropic) | redteam (OpenAI) | Runs |
|---|---|---|---|---:|
| Claude Code | A | `claude-haiku-5-5 @medium` | `gpt-6.1-terra @medium` | 2 of 2 |
| Claude Code | B | `claude-sonnet-5-5 @medium` | `gpt-6.2-sol @low` | 2 of 2 |
| Pi | A | `claude-haiku-5-5 @medium` | `gpt-6.1-terra @medium` | 2 of 2 |
| Pi | B | `claude-sonnet-5-5 @medium` | `gpt-6.2-sol @low` | 2 of 2 |

## Limits

- The prompt fixes the families and forbids raising, so the trial shows
  where the default is read from, not how a planner decides to raise a seat
  or to want another family.
- One planner model, two runs per cell. The planner on Pi was served
  `claude-haiku-5-5` (the session spool records it); on Claude Code the
  served model was not read from a transcript: `model=not observed`.
- The planner read the files it was pointed to, not a loaded skill inside a
  real `gaze` run, and no seat was launched.
- No run on the tree before the move. There the default was written in the
  prose of `SKILL.md`, which a data edit does not reach; that is read from
  the diff, not measured.
- This is the second round. A first round of eight runs, on the tree before
  the review fixes (git tree of `skills/route` then: see the branch history),
  gave the same eight answers; its four Claude Code runs had first failed
  before any model call, `--allowedTools` taking the prompt as one of its
  values, and were relaunched with the prompt after `--`.
