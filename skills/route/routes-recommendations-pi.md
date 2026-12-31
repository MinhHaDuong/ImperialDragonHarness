# Route recommendations: Pi

Read after `SKILL.md`. Defaults for an orchestrator running inside Pi.
Launch forms are in `routes.json` under `launch_doors.pi`.

## What Pi can reach

Run `pi --list-models` first: Pi reaches the providers configured on the host. On padme, the 2026-12-23 listing holds the local seats, Anthropic, OpenAI, Mistral, OpenRouter and Albert, and no huggingface. Albert (`albert/openweight-code`, `albert/openweight-large`) is reachable only through `pi-albert` (`scripts/pi-albert`), which loads its key into the Pi process; OpenRouter (`openrouter-deepseek`, `openrouter-minimax`) only through `pi-openrouter` (`scripts/pi-openrouter`), which requires a declared `--provider` and `--model` and bills `OPENROUTER_API_KEY_PI`; Anthropic is declared on padme through an OAuth login: `--model anthropic/claude-opus-5-6` and `anthropic/claude-sonnet-5-6` with `--thinking medium` each answered on 2026-12-23. `pi-haiku` (`scripts/pi-haiku`) remains the door that fixes Haiku 5.5 and refuses any other model.

- Pi names a model by provider and id: `pi --session-dir <spool> -p --model <provider>/<id> "<prompt>"` (the door fills the archive spool, ticket 1383).
- A gaze seat on the Pi door also names its thinking level, `<provider>/<id>:<level>`, a level the model supports (grid pins carry none: add it when planning the seat): `gaze_seat.py` refuses a bare id, so the host `defaultThinkingLevel` never sets it.
- A Pi subagent (the `subagent` extension, installed as standalone copies by `scripts/pi-subagent-link`) takes the model pinned by a `model:` line in its agent file in `~/.pi/agent/agents/`, else the dispatcher's. Since PR #2189 (ticket 1426) no Pi agent rendering pins one, so only a hand-written agent file does (verified on padme for the Haiku-pinned `haiku-scout`); the orchestrator picks which agent file to launch.

## Which model for which work

For an eligible ASSURANCE advisor call, use `pi --session-dir <spool> -p
--model openai/gpt-6.3-astra --thinking medium` on a host with authorized OpenAI
API access and the model declared. Arena 1247 ran this pin on Pi 1.8.0
on 2026-12-13 and records its catalogue entry in
`docs/1247-bench-astra63/pi-models-entry.json` in the Arena repository.
For a contested call by an OpenAI asker, use Opus 5.6 at medium <!-- route: current claude-opus-5-6 --> through a
reachable Anthropic door.

Follow the general recommendations in `SKILL.md` and the grid. Choose
implementation and ordinary review workers by task after the lapse of the
automatic default (1662). If you select Sol 6.2 at low or medium, use Pi
where it reaches an OpenAI door or launch it through Codex. For cheap work
follow the `tier_rule` of the ÉCONOMIQUES cluster in `grid.json`; review
seats of gaze start from the `review_seat` entry of the same cluster, the one
home of that default. Name the identity as `<provider>/<id>:<level>`; an
Anthropic identity needs the Anthropic credentials loaded. When a review of
Claude-produced work must be independent (high risk,
`references/decorrelation.md`), choose a non-Anthropic model.

## Albert seats stay out of the grid

Arena Albert smoke spot check, 2026-10-29 (arena repository,
`docs/2026-10-29-albert-smoke-spot-check.md`, "Readout for the route grid"):
0 of 4 legs OK, no quality or speed observation, so neither Albert identity
enters `grid.json` and the unbenched-identity rule in `SKILL.md` keeps both
off routed agent work.

- `qwen3-coder-30b-a3b-instruct @off · albert` (`albert/openweight-code`):
  not usable as a Pi agent; tool calls do not come back as tool calls when Pi
  omits `tool_choice`. Single-shot text use, without tools, is unaffected.
- `gpt-oss-120b @medium · albert` (`albert/openweight-large`): tool calls
  work, but the experimentation tier's 10 RPM ends a Pi agent leg within a
  minute. Use it for single-shot calls only (judging, probes), never agent
  work.

Re-bench conditions, all outside the arena; any one reopens the question:
Albert parsing Qwen3-Coder tool calls without `tool_choice` (or Pi sending
`tool_choice: "auto"` for the albert provider); a Pi retry policy that waits
out a 60 s rate window; or the Production Limitée tier (declined by the author
on 2026-10-23). Then make a fresh pin and run a smoke leg before any grid row.
