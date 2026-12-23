# Route recommendations: Codex

Read after `SKILL.md`. Defaults for an orchestrator running inside Codex.
Launch forms are in `routes.json` under `launch_doors.codex`.

## What Codex can reach

- Under a ChatGPT-account login only OpenAI models run. `codex exec -m
  claude-haiku-5-5` returns HTTP 400. Codex has no
  Anthropic door. A custom provider with an Anthropic key was not tested.
- Therefore this runtime has no cross-family door of its own. A review seat
  from another family is a headless CLI that is not Codex (`claude -p`,
  `vibe`, or `pi -p` for the providers the host's Pi declares), when one is
  reachable from bash. Otherwise record `no report`.
- Subagent model selection: `spawn_agent` honours `model` and
  `reasoning_effort` when `fork_turns` is not `all` (verified 2026-10-09,
  `routes.json`); under `all` it is unmeasured. For a headless seat, name the
  model through `codex exec -m` and read the `model:` line of the session
  header. The model's own answer to "which model are you" is not evidence.

## Which model for which work

- Bulk search, extraction and reading: Luna (`gpt-6-luna`), the bulk tier, <!-- route: current gpt-6-luna -->
  when the input exceeds 100K tokens or its size is unmeasurable (below
  that, Haiku 5.5 is better where the Anthropic credentials are loaded;
  arena 1116 ranked Luna below Haiku).
- Cheap work that needs judgment (triage, mechanical checks): Terra
  (`gpt-6.1-terra`), Haiku 5.5's peer; provisional until the arena Terra <!-- route: provisional gpt-6.1-terra -->
  bench reads out. Not Luna.
- Real implementation and ordinary review: choose by task using
  `SKILL.md` and the grid. Sol 6.2 at low or medium remains eligible <!-- route: current gpt-6.2-sol -->
  following the lapse of the automatic default (1662). Opus stays
  routable through an Anthropic door.
- One-shot advisor calls use the ASSURANCE advisor entry in the grid.
  For `gpt-6.3-astra` at medium, use a fresh-context subagent and supply the <!-- route: current gpt-6.3-astra -->
  question and its evidence in the brief. The 2026-12-13 Codex launch is
  recorded in `routes.json` under `launch_doors.codex.subagent`. For a
  contested call by an OpenAI asker, the fallback is Opus 5.6 at medium <!-- route: current claude-opus-5-6 -->
  through a reachable Anthropic door.
- Judgment-heavy work: Sol 6.2 at low or medium remains an option when it
  fits the task. Record a shared producer and reviewer family when it occurs.

## Which model a launch gets

The harness's `codex exec` launchers name the model: the review-seat door
passes `-m` with `--ignore-user-config` (`routes.json`, `launch_doors.codex`).
The machine config (`~/.codex/config.toml`) picks only the interactive parent
and any launcher that omits `-m`, so a stale config silently picks the model
there.
