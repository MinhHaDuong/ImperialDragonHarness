# Route recommendations: Claude Code

Read after `SKILL.md`. These are defaults for an orchestrator running inside
Claude Code; the grid and the task still decide. Launch forms are in
`routes.json` under `launch_doors.claude-code`.

## Launch table

This table suffices for routine choices unless the task is unusual (high risk,
oversize context, uncleared content, or a cross-family need).

| Work type | Token | Family | Note |
|---|---|---|---|
| Search, extraction, bulk reading | the identity the size rule of `tier_rule.bulk` gives (ÉCONOMIQUES, `grid.json`) | that of the identity | an Anthropic identity as an `Agent` child by its short token; an OpenAI one as a headless seat, `codex exec -m <id>`, with the effort the identity names set on every launch (`-c model_reasoning_effort`, ticket 1365) |
| Triage, mechanical checks, smoke runs | the Anthropic identity of `tier_rule.cheap_judgment` | Anthropic | `Agent` child by its short token; cheap to verify; the OpenAI identity only when a different family is wanted (below) |
| Ordinary implementation, interactive | `sonnet` @high | Anthropic | Sonnet 5.6 with effort pinned high <!-- route: current claude-sonnet-5-6 --> |
| Implementation run unattended | `haiku` @high | Anthropic | `Agent`-child option; provisional (arena 1098): Opus-level, ~1/8 cost, slow |
| Review seat of gaze | the Anthropic `default` of the `review_seat` entry of ÉCONOMIQUES (`grid.json`); raised by gaze's plan when the what needs it | Anthropic | `Agent` child by short token; same-family replication |
| Ordinary review outside gaze | by task; `sonnet` @medium is an option | Anthropic | `Agent`-child option; same-family replication |
| Hard implementation, cross-cutting judgment | `opus` @medium | Anthropic | Opus 5.6 <!-- route: current claude-opus-5-6 --> |
| Advisor call on a deep, well-defined problem | ASSURANCE advisor entry in the grid | OpenAI, with Anthropic fallback | for Astra, use the configured Pi OpenAI door described in the Pi recommendations |
| Adversarial judgment | `fable` | Anthropic | never orchestration or bulk |
| Independent review of a risky change | `codex exec -m` (OpenAI), `vibe` (Mistral) | other | headless seat from bash; check `pi --list-models` for the host's configured providers |
| Implementation by a Sol worker (other family from the session) | `codex exec -m gpt-6.2-sol` @low or @medium | OpenAI | headless worker from bash, eligible when selected for the task (1662) |
| Review seat of gaze, different family wanted | the OpenAI `default` of `review_seat` | OpenAI | headless seat, `codex exec -m <id>`; the effort the identity names, set on every launch (ticket 1365) |
| Cheap judgment, different family wanted | the OpenAI identity of `tier_rule.cheap_judgment` | OpenAI | headless seat, same form |
| Uncleared content | local model via `pi -p`, or Albert via `pi-albert` | local; Albert: Qwen (`openweight-code`), OpenAI lineage (`openweight-large`), DINUM-hosted | Albert is PRIVÉ by author ruling 2026-10-28, not yet in the grid: smoke and spot check (arena) before routing work to it; never another hosted door |
| Context over 230K | none | n/a | split the work |

## Launching

- Pin the model on every launch with the short token `haiku`, `sonnet`,
  `opus` or `fable`. A child never inherits a skill's frontmatter, an unpinned
  `Agent` child inherits the session model; harness agent definitions carry no
  `model:` line.
- Every `Agent` child is Anthropic. A cross-family worker is a headless CLI
  started from bash: `codex exec -m` for OpenAI, `vibe` for Mistral; `pi -p`
  reaches only the providers the host's Pi declares (on padme, its local
  seats, Anthropic, OpenAI, Mistral, OpenRouter and Albert; listed 2026-12-23).
- Before choosing a door, ask whether it is configured here:
  `python3 "$IDH_ROOT/scripts/runtime.py" can launch.subagent` or
  `can launch.headless.<door>` (a `launch_doors` key in `routes.json`). Exit 0
  means configured (the door is declared and its program is on PATH), not
  that a launch will succeed; exit 1 prints the NOOP reason (ticket 1313).

## Launching a Sol worker

Launch a Sol worker through headless `codex exec`. Select it by task at low
or medium effort, both measured in Arena 1224–1227. The author let the
automatic default lapse (1662). Opus stays routable. Smoke test
2026-12-02 on padme (ticket 1641): `codex exec -m gpt-6.2-sol -c
'model_reasoning_effort="low"' -s workspace-write -C <worktree> -o <outfile> -
< <promptfile>` exited 0, the header read `model: gpt-6.2-sol`, `reasoning
effort: low`, and the worker wrote the requested file.

- Form: `codex exec -m gpt-6.2-sol -c 'model_reasoning_effort="<low|medium>"'
  -s workspace-write -C <worktree> -o <outfile> - < <promptfile>`. Effort is
  the `-c model_reasoning_effort` override; there is no `--effort` flag.
  Name the effort on every launch: an unpinned run takes the host
  `~/.codex/config.toml` value. Review seats keep the sealed form of
  `launch_doors.codex.headless` (`-s read-only`, `--ignore-user-config`).
- Read the served model from the `model:` and `reasoning effort:` lines of
  the session header (top of the run output), never from the model's own
  words: a self-report has been wrong. Record the header model in the launch
  line.
- What the worker does not inherit from an `Agent` child:
  - Tool grants: the coder profile's `tools:` grant does not apply. The
    worker has Codex's sandbox (`workspace-write` here), its own shell and
    edit tools. Covered by the sandbox; the brief states what it must not
    touch.
  - Worktree guard: the Claude Code hook that refuses git aimed at another
    worktree is not active. Gap: the brief names the one worktree and
    forbids git elsewhere.
  - Nesting: no `Agent` spawn depth; the worker may start Codex's own
    `spawn_agent`, not Claude subagents. Gap: a Sol worker cannot run hunt's
    detach or a gaze fork through Claude Code.
  - Attribution lines: the Claude Code commit and PR attribution reminder is
    not injected. Gap: the launcher records writer lines
    (`attribution_record.py --record-writer`) from the header model.
  - gh-agent credential: only the `codex` shell wrapper
    (shell-init, ticket 1284) sets `GH_CONFIG_DIR`. The smoke run
    used the plain binary, so push and PR rights of the worker are untested.
    Launch through the wrapper, or keep pushes with the launcher.
  - Model-transmission authorization: printed in Claude Code session start
    context (STATE.md); whether Codex's approval reviewer reads it is
    untested. Gap, open.
  - Sandbox and TMPDIR: `workspace-write` allows the workdir, `/tmp` and
    `$TMPDIR` only; the worker cannot write the primary checkout.

## Which model for which work

- Bulk: the `tier_rule` of the ÉCONOMIQUES cluster in `grid.json` names the
  identity and the 100K input bound, decided on a size measurable before the
  call (bytes / 4 plus output headroom). When neither tier fits, split the task, or promote to `sonnet` and state why in the launch line.
- Triage and mechanical checks (cheap judgment): the Anthropic identity of
  `tier_rule.cheap_judgment`; its OpenAI identity out of Claude Code, when a
  different family is wanted.
- Review seats of gaze: the `review_seat` entry of the same cluster, the one
  home of that default. Launch its Anthropic identity as an `Agent` child,
  its OpenAI one as a headless seat. Ordinary review outside gaze: by task.
- A short token (`haiku`, `sonnet`, `opus`, `fable`) launches the current
  model of that name; `launch_doors.claude-code` in `routes.json` records
  which id each served when last verified.
- Ordinary implementation: choose by task. Through an `Agent` child, use
  `sonnet` at high effort.
- Unattended implementation (batches, overnight), as an `Agent` child:
  `haiku` at effort high.
  On the arena 1098 sweep (ten coding tickets, one run per cell) it matched
  Opus 5.5 @medium (mean 22.6 vs 24.5/30, paired median difference 0) at
  about one eighth of the cost, but took about 6 minutes per ticket, half of
  it running tests.
- Pin high for Sonnet and Haiku code work and medium for Opus hard work.
  In Arena 1098, Haiku and Sonnet 5.5 lost about 4–5 points out of 30 at
  medium. For Haiku, xhigh added no gain over high at about 4x the cost.
- Setting effort from Claude Code: the `Agent` call has no effort parameter.
  Use an agent definition whose frontmatter pins `effort:`, or `Workflow`
  `agent()` with `opts.effort`. An unpinned child runs at the model's API
  default (medium for Haiku, Opus 5.6, and Sonnet 5.6). On 2026-12-23,
  padme headless probes observed medium for both 5.6 aliases with and without
  `--effort medium`, and one unpinned `Agent` child of each ran at medium.
- Hard implementation, cross-cutting judgment: `opus` at medium.
- One-shot deep problems and adversarial judgment: `fable`. Not for
  orchestration or bulk work: as a coding worker at @low it matched Opus 5.5
  @medium at 1.7x the cost (arena 1098).
- Out of Claude Code, when a different family is wanted: launch the OpenAI
  identity that `tier_rule` or `review_seat` gives with `codex exec -m <id>`.
  `gaze_seat.py launch` takes the seat's family as `--family`: the `family`
  of the identity's `grid` row or `unmeasured` entry.

## Reviews

A gaze review seat starts from the `review_seat` entry of the ÉCONOMIQUES
cluster in `grid.json` (`SKILL.md`, general recommendations).
The reviewer should come from a different family than the producer when the
risk justifies it. From Claude Code that means a headless seat, not an
`Agent` child. If no such seat is reachable, say so in the report.
