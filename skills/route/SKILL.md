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
work. The guidance includes the descriptive catalog in
`model-descriptions.md`.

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
- Integrate new series from their pinned readouts. Use the historical refresh
  in the integration contract only for October data, with its scratch grid
  and coverage inputs.
- A pair routed before it is measured is an `unmeasured` entry of `grid.json`,
  with the author ruling or choice that admits it as its `basis`. It stays
  provisional until a cycle measures it; admitting one is the author's call.
- This file and `references/decorrelation.md` name no model as a choice. A new or
  withdrawn model changes the data files (`grid.json`, `grid-coverage.json`,
  `routes.json`, `ceilings.json`) and `model-descriptions.md`, which holds the
  descriptive catalog. Launch forms remain in `routes.json`. The
  rulings on particular models, with their dates, are kept in
  `references/model-history.md`, a record no launch reads.

Arena protocol, runner, analysis and reports live in the independent repository.
See [the integration contract](../../design/arena-integration.md) for locations,
transferred tickets and the explicit grid refresh command.

## Performance grid

The grid lives in `grid.json` beside this file (data, not portable
instructions; model names live in data and in the descriptive catalog).
Read it for quality/speed/cost per identity and the
provisional marks; per-arm coverage counts and evidence notes live in
`grid-coverage.json` (keyed by arm, not needed to choose); update both ONLY
from arena cycle data.

Effort labels are model-relative, NOT transportable across generations
(one generation's medium can do more work than its predecessor's medium).
Therefore the EFFORT LEVEL IS A TRAIT OF THE MODEL'S IDENTITY: the routable
unit is the pair (model @effort), measured as one atomic identity — the
grid rows are identities, not knobs. Consequences:

- Never route to a (model, effort) pair that `grid.json` does not list, as
  a measured `grid` row or as an `unmeasured` entry. Changing the effort
  creates a NEW identity: it needs at least a smoke + spot check before it
  enters the grid, or an author ruling to enter `unmeasured`.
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
reads: a ceiling for each model it lists, and 230K for any other model.
Context length means the whole prompt: input, cache read and cache creation
tokens.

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
4. The general recommendations below, then `model-descriptions.md` and the
   launch doors in `routes.json`.

General recommendations:

- Choose workers for implementation and ordinary review of AI-related work
  (harness and Arena) by task: no model is an automatic default (author
  ruling 2026-12-13, ticket 1662; the `selection` note of the MILIEU SOLIDE
  cluster). This covers launched workers and review seats. The main
  conversation is outside its scope.
- Spend the least that the task tolerates. Smoke, routine, bulk and
  cheap-to-verify work goes to the ÉCONOMIQUES cluster, by vendor tier (author
  ruling, ticket 1660). Its `tier_rule` in `grid.json` names the identities:
  bulk work (search, extraction, bulk reading) splits on an input size
  measured before the call; cheap work that needs judgment (triage,
  mechanical checks) never takes the bulk tier. When neither bulk tier fits,
  split the task, or promote it to MILIEU SOLIDE and say why in the launch line.
- Review seats of gaze (correctness and red team included) start from the
  `review_seat` entry of the ÉCONOMIQUES cluster in `grid.json`, the one home
  of that default (author ruling 2026-12-11, ticket 1660): the `default`
  identity of the family wanted, never a model the entry excludes. gaze's
  plan raises a seat when the what needs it
  (`skills/gaze/references/plan.md`), and that overrides the ASSURANCE rule
  for judgment work, below, for those seats. Ordinary review outside gaze has
  no default: it is chosen by task, as the first recommendation says.
- An advisor call (a one-shot question on a deep, well-defined problem: `raid`'s
  Advisor role, `rules/workflow.md` § Escalation protocol) uses the ASSURANCE
  `advisor` entry. Choose its preferred identity, then its fallback, among
  reachable doors and eligible families. Contested calls require a different
  family from the asker. Uncleared content forces LOCAL/PRIVÉ.
- Concrete implementation goes to MILIEU SOLIDE; judgment, consistency or
  monster work to ASSURANCE. Uncleared content forces LOCAL/PRIVÉ (Albert counts as PRIVÉ by author ruling 2026-10-28; its seats are not in the grid and serve single-shot calls only, `model-descriptions.md` § Door aliases outside the grid). Ambiguous
  tasks wait for a human before any spend; when `rules/workflow.md` batches
  decisions, the batched list wins: collect, ask once, with a recommended default. The 230K context guard outranks all of
  it: oversize context is a split-the-work ticket.
- Choose the lineage on purpose. A reviewer that shares the producer's
  `family` adds replication, not independence. When the risk calls for an
  independent view, take a worker of another family, and say in the report
  when none was reachable. The doctrine (sections "Three axes", "Scale the review to
  the risk", "Independent means another family") is `references/decorrelation.md`.
- Never route to a (model, effort) pair that `grid.json` lists neither as a
  `grid` row nor as an `unmeasured` entry.
- **Say the choice out loud, with the reason.** Before launching a worker,
  write the launch line (`references/decorrelation.md`, "The launch line"):
  worker, family, effort, risk row, reason. Writing the reason forces the
  proportionality: a trivial task gets a cheap same-family worker, a
  high-risk one the stronger or other-family worker.

Launch doors. A worker is reached in one of two ways: a subagent inside the
current CLI, or a headless CLI started from bash with a given model. The
exact forms, and which were verified, are in `routes.json` under
`launch_doors`. Pin the model on every launch. To ask whether a door is
configured on this host, run `python3 "$IDH_ROOT/scripts/runtime.py" can
launch.subagent` or `can launch.headless.<door>`: exit 0 means declared and on
PATH, not that a launch will succeed.

For helper commands, set `IDH_ROOT="${IDH_ROOT:-$(p="<loaded-SKILL.md>"; [ -d "$p" ] || p=$(dirname "$p"); cd -P "$p/../.." && pwd -P)}"` in the same shell call. Replace `<loaded-SKILL.md>` with the absolute path the runtime supplied for this skill, its SKILL.md or its directory; a pre-set `IDH_ROOT` wins. This follows a projected skill symlink to the canonical checkout; do not derive the helper root from the project cwd.

Model descriptions. Read `model-descriptions.md` for what each model is made
for and for the distinction between manufacturer claims and measurements.
Use it with the grid and `routes.json`; it does not define automatic defaults.
Launch forms and runtime door details are in `routes.json` under `launch_doors`.

Within-cluster selection keys: cost per leg (grid above), latency, and
environment: privacy/clearance (forces LOCAL/PRIVÉ), offline, GPU idle vs
the local lane busy, provider rate limits. Within LOCAL/PRIVÉ, the
cluster's `selection` note in `grid.json`.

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

A provider may serve a flagged request with another model of the same family
while the request still names the model asked for. Known triggers are
cybersecurity, biology and work on LLM development (training, evaluation or
serving of frontier models, as in Arena). Anthropic's pages describe such
fallbacks; no other provider's page read so far does. The readings, model by
model and dated, are recorded in `references/model-history.md`.

The served model is read from
the transcript or session header, never from the request (ticket 1630). A seat
whose served model cannot be observed records `model=not observed`.

## routes.json

Cache of the doors: provider, endpoint, key name (names only, never values),
status (live / dead / capped, or the hosts where it is live), price notes, caps, last_verified. Update
routes.json whenever a door changes state.
