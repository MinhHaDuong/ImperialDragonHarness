# Decorrelation doctrine

What "an independent review" means. Review skills, profiles and rules point here.

## Three axes

- **Angle**: seats look at different things (correctness, scope, red team). Buys coverage, not independence.
- **Lineage**: seats come from different model families (the `family` field of a grid row). Buys errors that are less likely to be shared with the producer.
- **Replication**: same model, same prompt, different sampling. Catches random slips, not systematic bias.

The arena judge panel is lineage-decorrelated and same-angle: one rubric, three families, none a candidate's. A multi-angle panel of one family is a thoroughness check, not an independent review.

## Scale the review to the risk

Most changes are small and cheap to verify; one cheaper reviewer from the producer's own family is the normal case.

| Change | Review |
|---|---|
| Trivial or mechanical (typo, ticket bookkeeping, data refresh, a rename with a green test) | One same-family reviewer. No cross-family seat. |
| Ordinary (a feature or fix with tests, a doc rewrite) | The usual angles; same family is fine. Report the family; do not call it independent. |
| High risk: a wrong approve would be hard to detect or reverse after merge (rules and guards, merge and release gates, credentials, deletion or migration), or the author asks | Prefer a seat from another family when the other criteria allow it (below). A gaze of gate, merge or review machinery plans one (`skills/gaze/references/plan.md`). |

The orchestrator picks the row. When unsure, take the lighter one.
A failed `plan check:` is for a planned seat that could not run, not for a same-family review.

## Family is a preference, not a gate

No gate refuses a review for want of another family. The benefit is plausible but unproven: the literature finds strong models' errors correlated across vendors (`design/research/ensemble-decorrelation-evidence.md`), and our own records show other-family seats adopting a few more findings per seat in mixed panels, confounded with seat angle and risk selection (`design/research/2026-10-31-cross-family-seat-measure.md`). Weigh family against the other criteria: spend, latency (an interactive session wants a fast answer; a night run can wait), local compute and clearance, the hour and the providers' load.

## Independent means another family

- A review is **independent** only when at least one seat comes from a different family than the producer. Take the producer's family from the grid `family` field of the model actually run, never from the provider or door (GLM served through Mistral is still GLM). A lineage twin counts as the same family.
- Replication substitutes for lineage only when no other-family seat is reachable; the report then says "same family, not independent".
- When a wanted other-family seat is unreachable, say so. Never simulate one.

A runtime's own subagents stay in its family by default, so a cross-family seat starts as a headless CLI from bash. The exception is a Pi agent file whose `model:` line pins another model (`launch_doors.pi.subagent`): take its family from the model observed, never from the pin. The headless door is the `headless` entry in `routes.json` `launch_doors` whose `families` excludes the producer's, through the cheapest live door, launched by `$IDH_ROOT/scripts/gaze_seat.py` with the full seat contract in the prompt (`skills/gaze/references/panel.md` § Launch and collection). If it cannot run, record `no report`; the plan check names the missing perspective. Cross-family seats cost real money (key caps, credit walls in `routes.json`): they launch only on the providers the author consented to once, in the host's `cross_family_spend` key (`gaze_seat.py consent`), and the plan states the spend before launch.

## The launch line

Before launching a worker, write one line: `worker | family | effort | risk row | reason`. Example: `<model as launched> | Anthropic | medium | trivial | ticket bookkeeping, cheapest adequate`. The reason is the point: writing it forces the proportionate choice.

## Finding the independent seat

A seat of the producer's own family supplies same-family replication, in any runtime: a session reviewing the work of its own subagent, or a headless worker of another family reviewed by a seat of that worker's family. Choose another lineage when the risk calls for independent review.

- **The independent seat is any family other than the producer's**, taken from the grid `family` of the model actually served. Where the risk row asks for one, take the cheapest reachable seat of another family; the choice among them is the grid's and `routes.json`'s, not this file's.
- **A seat needs both a report and an observed model to count.** A provider may serve another model of the same family than the one requested (`skills/route/SKILL.md` § Safeguard fallback): the family holds, so the seat still counts as another lineage, but read the served model from the transcript or session header and record it.
- **For AI-related work, prefer a seat whose provider is not known to substitute models, and that is not of the producer's family, when one is reachable**, so the seat does not depend on what was served. Otherwise take the seat and record what was served. Which providers are known to substitute (a silent page proves nothing either way): `skills/route/SKILL.md` § Safeguard fallback.
- **Reachable families, by door** (`routes.json` `launch_doors` and `routes`, re-probed 2026-12-02; a seat is launched from bash as in § Independent means another family, whatever the runtime's own subagents):
  - Claude Code: its subagents are Anthropic only. Every other family is a headless CLI through bash: `pi` (any provider the host's Pi declares), `vibe` (Mistral), `codex exec` (OpenAI, so never for an OpenAI producer).
  - Codex: its subagents run the OpenAI family by default (the door records no `families`). Anthropic through `claude -p`, Mistral through `vibe`, the rest through `pi`.
  - Pi: any provider the host's Pi declares. Run `pi --list-models`; padme's dated inventory is in `launch_doors.pi.headless.note`, and the OpenRouter seats in `routes.openrouter`.
  - Vibe: Mistral natively; the rest by bash as for Codex.
  - GLM (via OpenRouter or z.ai), Qwen (DashScope or the local padme arms), Mistral (`vibe`) and DeepSeek are other-family seats from any runtime that has the door and the key; a local Pi seat costs no provider spend but needs padme's GPUs.
- **Spend and consent are unchanged**: a paid cross-family seat launches only on a provider the host's `cross_family_spend` key lists. With no consenting door reachable, say "same family, not independent", never simulate.
