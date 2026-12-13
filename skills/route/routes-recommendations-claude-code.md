# Route recommendations: Claude Code

Read after `SKILL.md`. These are defaults for an orchestrator running inside
Claude Code; the grid and the task still decide. Launch forms are in
`routes.json` under `launch_doors.claude-code`.

## Launch table

This table suffices for routine choices unless the task is unusual (high risk,
oversize context, uncleared content, or a cross-family need).

| Work type | Token | Family | Note |
|---|---|---|---|
| Search, extraction, bulk reading | `haiku` | Anthropic | only when the input is measurably under 100K tokens (bytes / 4 plus output headroom); larger or unmeasurable goes to Luna below |
| Triage, mechanical checks, smoke runs | `haiku` | Anthropic | cheap to verify; judgment work, not Luna |
| Ordinary implementation, interactive | `sonnet` @high | Anthropic | the `Agent`-child coder when a Sol worker is not launched; never @medium for code |
| Implementation run unattended | `haiku` @high | Anthropic | when a Sol worker is not launched; provisional (arena 1098): Opus-level, ~1/8 cost, slow |
| Ordinary review | `sonnet` | Anthropic | when a Sol worker is not launched; same family: replication, not independence |
| Hard implementation, cross-cutting judgment | `opus` | Anthropic | |
| Advisor call on a deep, well-defined problem | ASSURANCE advisor entry in the grid | OpenAI, with Anthropic fallback | for Astra, use the configured Pi OpenAI door described in the Pi recommendations |
| Adversarial judgment | `fable` | Anthropic | never orchestration or bulk |
| Independent review of a risky change | `codex exec -m` (OpenAI), `vibe` (Mistral) | other | headless seat from bash; check `pi --list-models` for the host's configured providers |
| Implementation by a Sol worker (other family from the session) | `codex exec -m gpt-6.2-sol` @low or @medium | OpenAI | headless worker from bash; see Launching a Sol worker; default worker for AI-related work (harness, Arena) by ruling 1627; basis and revisit below |
| Cheap work needing judgment, different family wanted | `codex exec -m gpt-6.1-terra` | OpenAI | headless seat; provisional until the arena Terra bench; effort pinned medium (ticket 1365) |
| Bulk over 100K input tokens, or size unmeasurable | `codex exec -m gpt-6-luna` | OpenAI | headless seat; the bulk tier, not for judgment |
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
  seats and huggingface).
- Before choosing a door, ask whether it is configured here:
  `python3 "$IDH_ROOT/scripts/runtime.py" can launch.subagent` or
  `can launch.headless.<door>` (a `launch_doors` key in `routes.json`). Exit 0
  means configured (the door is declared and its program is on PATH), not
  that a launch will succeed; exit 1 prints the NOOP reason (ticket 1313).

## Launching a Sol worker

A Sol worker is a headless `codex exec` run, not an `Agent` child. Author
ruling 1627 (2026-12-02: "Sol becomes the new workhorse, Opus remains on the
list") makes it the default worker for implementation and ordinary review of
AI-related work (harness and Arena); Opus stays listed with its rows. Basis:
Sol 6.1 numbers under the dated exception of ticket 1626 (`measured_as`).
Revisit: when Arena 1224 reports, the default is re-confirmed or lapses.
Only @low and @medium are routed, the efforts the grid carries. Smoke test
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

- Search, extraction, bulk reading: `haiku`
  (Haiku 5.5), only when the input is confidently under 100K prompt tokens,
  decided on a size measurable before the call (bytes / 4 plus output
  headroom), because the price multiplies by 5 above that. Larger or
  unmeasurable bulk goes to Luna (`codex exec -m gpt-6-luna`); otherwise
  split the task, or promote to `sonnet` and state why in the launch line.
  Arena 1116 ranked Luna below Haiku: Luna is the bulk tier, not a peer.
- Triage and mechanical checks (cheap judgment): `haiku`, or Terra out of
  Claude Code (below); never Luna.
- Ordinary implementation and review: a Sol worker by default (ruling 1627,
  above); as an `Agent` child, `sonnet` at effort high.
- Unattended implementation (batches, overnight), as an `Agent` child:
  `haiku` at effort high.
  On the arena 1098 sweep (ten coding tickets, one run per cell) it matched
  `opus` @medium (mean 22.6 vs 24.5/30, paired median difference 0) at
  about one eighth of the cost, but took about 6 minutes per ticket, half of
  it running tests.
- Effort for code: high, not medium. Haiku and Sonnet both lost about 4-5
  points out of 30 at medium (they stop verifying); xhigh added nothing over
  high for Haiku at about 4x the cost. Opus defaults to medium: keep it there.
- Setting effort from Claude Code: the `Agent` call has no effort parameter.
  Use an agent definition whose frontmatter pins `effort:`, or `Workflow`
  `agent()` with `opts.effort`. An unpinned child runs at the model's API
  default (medium for Haiku and Opus, high for Sonnet).
- Hard implementation, cross-cutting judgment: `opus`.
- One-shot deep problems and adversarial judgment: `fable`. Not for
  orchestration or bulk work: as a coding worker at @low it matched `opus`
  @medium at 1.7x the cost (arena 1098).
- Out of Claude Code, when a different family is wanted: Terra
  (`codex exec -m gpt-6.1-terra`, Haiku's peer, provisional until the arena
  Terra bench) for cheap work that needs judgment; Luna
  (`codex exec -m gpt-6-luna`) for bulk only. Terra has no grid row, so
  `gaze_seat.py` answers `unknown` for its family: pass `--family OpenAI`
  when launching a Terra seat.

## Reviews

The reviewer should come from a different family than the producer when the
risk justifies it. From Claude Code that means a headless seat, not an
`Agent` child. If no such seat is reachable, say so in the report.
