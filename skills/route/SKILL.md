---
metadata:
  category: runtime-review
name: route
description: "Model routing: performance grid, route cache, triage, clusters. The single home for which model serves which work."
disable-model-invocation: false
user-invocable: false
---

# Route — routage des modèles

`[Grid → Triage → Choice]`

This skill owns three things, and they live nowhere else: the performance
grid (which model is worth what, at explicit effort levels), the route-state
cache (`routes.json` beside this file — which doors are alive, at what caps
and prices, plus how each runtime launches a worker), and the guidance an
orchestrator uses to choose a worker before any expensive model touches the
work.

For molt, mark each concrete model choice once beside its recommendation in
`routes-recommendations-*.md` with `<!-- route: current MODEL_ID -->` or
`<!-- route: provisional MODEL_ID -->`. Update the marker when the choice
changes. Exclude aliases, examples, and retired candidates. The comparison
ignores provider and effort.

For LLM-adjacent work, including arena, padme and git-erg, remind the author
to avoid Anthropic models before routing unless the harness already did so
this session. Prefer non-Anthropic models across providers for workers,
reviewers, advisors and fallbacks unless the author explicitly chooses otherwise.

## Update discipline

- The grid changes ONLY from cycle data from the independent arena repository or an explicit
  author-run test — never from vibes, provider marketing, or bench claims.
- Mid-cycle: the grid may show a cycle's provisional numbers marked
  `provisional`; they are not routing-grade until the cycle closes.
- After each cycle: refresh the grid AND `routes.json` (status, prices, caps,
  `last_verified`), in the same pass as the cycle verdict.
- Arena 1224–1227 measured Sol 6.2 at low and medium, replacing the Sol 6.1
  proxy rows and retiring ticket 1626. Integrate new series from their pinned
  readouts. Use the historical refresh in the integration contract only for
  October data, with its scratch grid and coverage inputs.
- Standing exception (author rulings 2026-12-11, ticket 1660): Terra
  (`gpt-6.1-terra` @medium) is routed for cheap judgment work and gaze review
  seats before it has a grid row, despite the two "never route" rules below.
  It stays provisional, with no grid row, until the arena Terra bench reports;
  that readout confirms or revises the Terra routes.

- Standing exception (author choice 2026-12-23, ticket 1684): route Opus and
  Sonnet 5.6 at the existing efforts. The grid records these pairs as
  unmeasured on its scale. Arena 1313 registered undecided on code quality.

Arena protocol, runner, analysis and reports live in the independent repository.
See [the integration contract](../../design/arena-integration.md) for locations,
transferred tickets and the explicit grid refresh command.

## Performance grid

The grid lives in `grid.json` beside this file (data, not portable
instructions; model names live in data and in the per-runtime
recommendation files). Read it for quality/speed/cost per identity and the
provisional marks; per-arm coverage counts and evidence notes live in
`grid-coverage.json` (keyed by arm, not needed to choose); update both ONLY
from arena cycle data.

Effort labels are model-relative, NOT transportable across generations
(Sol 6.1 @medium does more work than Sol 6.0 @medium at the same label).
Therefore the EFFORT LEVEL IS A TRAIT OF THE MODEL'S IDENTITY: the routable
unit is the pair (model @effort), measured as one atomic identity — the
grid rows are identities, not knobs. Consequences:

- Never route to an unbenched (model, effort) pair. Changing the effort
  creates a NEW identity that needs at least a smoke + spot check before
  it enters the grid.
- Always name the effort explicitly; resolve defaults from session evidence.
- The identity's verified level comes from session evidence
  (`thinking_level_change` events), never from the label it was launched
  with.

## Difficulty triage (before routing)

Difficulty is an intrinsic, SEMANTIC property of the ticket: strong models
agree on which tickets are hard, while mechanical metadata (size, files,
stratum) predicts nothing. Judgment and consistency tickets are the killers;
concrete fixes and trivial swaps are not.

- Triage is an LLM read of title + body + exit criteria, priced in the value
  class (~0.01 $). Mechanical features (stratum, size, files) do NOT
  separate difficulty — do not use them alone.
- The 230K context guard (`rules/guards.md`) is a hard floor and stays: oversize context is a
  split-the-work ticket, never a bigger-window ticket.

## Interface session context ceiling

An interface session is the one the author converses with. It may run past
230K, up to its model's ceiling (author ruling 2026-11-09):

[`ceilings.json`](ceilings.json) holds the numbers, the one source the audit
reads: one ceiling for Sol and Opus, a higher one for Astra and Fable, and
230K for any other model. Context length means the whole prompt: input, cache
read and cache creation tokens.

The audit lists dated `service_observations` separately. Each records the
context capacity served by one endpoint. Strata interfaces on padme keep
the default allowance, leaving a margin below the observed capacity.
The audit makes no inference about which endpoint served a session.

At the ceiling the guard applies as written: stop and hand the author a
proposed split. Launched workers, team leads and unattended runs keep 230K
whatever their model: for them the number measures the size of the task.

## Choosing a worker

The orchestrating model chooses, from the task and its context. No script
maps a level to a model. Inputs:

1. The task, after triage above: what it costs to be wrong, how cheap it is
   to verify, how much context it needs.
2. The grid (`grid.json`): quality, time and cost per (model @effort)
   identity, the `clusters` key as a starting shortlist, and the `family`
   label of each row.
3. The route cache (`routes.json`): which doors are alive, their caps, and
   how each runtime launches a worker (`launch_doors`).
4. The general recommendations below, then your runtime's file.

General recommendations:

- Choose workers for implementation and ordinary review of AI-related work
  (harness and Arena) by task. The author let the automatic Sol 6.2 default
  under 1627 lapse on 2026-12-13 (1662). Arena H1 required nonnegative
  paired medians with no added failures. Both full-panel medians were
  negative and both intervals spanned zero. Sol 6.2 remains eligible at
  low and medium, and Opus stays routable. This decision covers launched
  workers and review seats. The main conversation is outside its scope.
- Spend the least that the task tolerates. Smoke, routine, bulk and
  cheap-to-verify work goes to the ÉCONOMIQUES cluster, by vendor tier (author
  ruling, ticket 1660; arena 1116 showed Luna below Haiku, read as expected:
  Luna is the bulk tier, Terra is Haiku's peer). Bulk work (search,
  extraction, bulk reading): Haiku 5.5 when the input is measurably under
  100K tokens (bytes / 4 plus output headroom; price x5 above), Luna when
  larger or unmeasurable. Cheap work that needs judgment (triage, mechanical
  checks): Terra (`gpt-6.1-terra`, provisional until the arena Terra bench
  reads out) or Haiku, not Luna.
- Review seats of gaze (correctness and red team included) start in the
  ÉCONOMIQUES cluster as judgment work (author ruling 2026-12-11, ticket
  1660): Terra (`gpt-6.1-terra`, provisional until the arena Terra bench)
  for an OpenAI seat, Haiku 5.5 for an Anthropic one, never Luna; gaze's plan
  raises a seat when the what needs it (`skills/gaze/references/plan.md`), and
  that overrides the ASSURANCE rule for judgment work, below, for those seats.
- An advisor call (a one-shot question on a deep, well-defined problem: `raid`'s
  Advisor role, `rules/workflow.md` § Escalation protocol) uses the ASSURANCE
  `advisor` entry. Choose its preferred identity, then its fallback, among
  reachable doors and eligible families. Contested calls require a different
  family from the asker. Uncleared content forces LOCAL/PRIVÉ.
- Concrete implementation goes to MILIEU SOLIDE; judgment, consistency or
  monster work to ASSURANCE. Uncleared content forces LOCAL/PRIVÉ (Albert counts as PRIVÉ by author ruling 2026-10-28; its seats are not in the grid and serve single-shot calls only, `routes-recommendations-pi.md` § Albert seats stay out of the grid). Ambiguous
  tasks wait for a human before any spend; when `rules/workflow.md` batches
  decisions, the batched list wins: collect, ask once, with a recommended default. The 230K context guard outranks all of
  it: oversize context is a split-the-work ticket.
- Choose the lineage on purpose. A reviewer that shares the producer's
  `family` adds replication, not independence. When the risk calls for an
  independent view, take a worker of another family, and say in the report
  when none was reachable. The doctrine (sections "Three axes", "Scale the review to
  the risk", "Independent means another family") is `references/decorrelation.md`.
- Never route to a (model, effort) pair that is not in the grid.
- **Say the choice out loud, with the reason.** Before launching a worker,
  write the launch line (`references/decorrelation.md`, "The launch line"):
  worker, family, effort, risk row, reason. Writing the reason forces the
  proportionality: a trivial task gets a cheap same-family worker, a
  high-risk one the stronger or other-family worker.

Launch doors. A worker is reached in one of two ways: a subagent inside the
current CLI, or a headless CLI started from bash with a given model. The
exact forms, and which were verified, are in `routes.json` under
`launch_doors`. Pin the model on every launch.

Runtime recommendations. Read the file for the runtime you are running in:

- If you are Claude Code, read `routes-recommendations-claude-code.md`.
- If you are Codex, read `routes-recommendations-codex.md`.
- If you are Pi, read `routes-recommendations-pi.md`.
- If you are Vibe, read `routes-recommendations-vibe.md`.

Within-cluster selection keys: cost per leg (grid above), latency, and
environment: privacy/clearance (forces LOCAL/PRIVÉ), offline, GPU idle vs
the local lane busy, provider rate limits. Within LOCAL/PRIVÉ, IQ3_S for
quality, Q2_0 for speed on non-judgment tickets, 27B for vision.

## Escalation: advisor first

The procedure behind `rules/workflow.md` § Escalation protocol, for a decision
or a judgment outside your domain docs. The author's calls by right (scope,
money, irreversible) are never branched or delegated; they wait, bar the
night-mode cap. In night mode (the author declared away and the run
autonomous) the advisor may take a scope or money call: up to $10 of spend
per night beyond what the task agreed, and scope up to filing, never
executing, new tickets in the same project. Irreversible calls always wait.

1. **Ask up first**: use the ASSURANCE advisor route in Choosing a worker.
   If no eligible advisor is reachable, take step 2. If the advisor agrees
   with your pick and the call is reversible, act and report.
2. **Otherwise ask the author** and keep working. Include the advisor's view
   beside your pick when available. Reversible options worth building → build
   each on its own branch in ≤5 min, gaze it (merge § Gating tiers); no merge.
3. **Author back within 5 minutes** → their pick; delete the other branch.
   Still away, or no author in the loop → the advisor picks on the built
   evidence (a cross-family seat if stakes are high); keep the loser
   until the author sees the report. If no eligible advisor is reachable,
   defer the decision and continue unrelated work.

## Safeguard fallback

[Anthropic's 5.6 announcement](https://www.anthropic.com/news/claude-opus-5-6)
(2026-12-21) says users are notified when flagged requests fall back. Opus
5.6 biology requests can go to Opus 5, and some mathematics and cryptography
requests to Opus 5.5. For Sonnet 5.6, both go to Sonnet 5.5. Opus-only LLM
pretraining research can go to Opus 5.5 (summary only). Cybersecurity
classifiers cover both models, and the page names no fallback for them.

### Historical guidance for Opus 5.5 and Fable 5.x

Read first-hand on 2026-12-02: Anthropic's Opus 5.5 page
(https://www.anthropic.com/news/claude-opus-5-5, dated 2026-09-22).

- It says Opus 5.5 launches with safeguards like Fable 5.1's, for
  cybersecurity, biology and distillation, "all of which fall back to another
  model transparently". Cybersecurity work (routine bug-fixing exempt) is
  re-routed to Opus 4.8.
- Its only mention of frontier LLM development is a benchmark footnote:
  when safeguards intervened, "biology and frontier LLM development tasks
  were completed by Claude Opus 5". The page defines no trigger for that
  category and says nothing about telling the user.
- Not read: the help articles and any Fable 5.2 page. That Fable 5.x runs the
  same classifier, and that a Claude Code subagent falls back silently, are
  unverified here (third-party summary only).

For Opus 5.5 and Fable 5.x, work on LLM development (training, evaluation or serving of
frontier models, as in Arena) may be served by Opus 5, or Opus 4.8 for security
work, while the request names `fable` or `opus`.

The served model is read from
the transcript or session header, never from the request (ticket 1630). A seat
whose served model cannot be observed records `model=not observed`.

## routes.json

Cache of the doors: provider, endpoint, key name (names only, never values),
status (live / dead / capped, or the hosts where it is live), price notes, caps, last_verified. Update
routes.json whenever a door changes state.
