# ACP adapters for Codex, Claude and Vibe on doudou

Date: 2027-01-02
Project: ImperialDragonHarness

Context: the author asked to install ACP for Codex, Claude and Vibe. On doudou `claude-agent-acp` 0.120.1 and `vibe-acp` (Vibe 3.2.0) were present and `codex-acp` was absent. On padme all three commands were already on PATH.

Installed on doudou: `npm install -g @agentclientprotocol/codex-acp@2.18.0` (435 MB, no install script). It brings its own `@openai/codex`; the global `codex` stayed at 0.180.0. The older `@zed-industries/codex-acp` is deprecated in its favour.

Trial: five `dispatch` calls from a Pi session, in a throwaway repository holding a nonce. All five returned the nonce and changed no file.

| Agent | Requested | Served | Read from |
|---|---|---|---|
| claude | none | claude-fable-5-2 | Claude transcript |
| codex | none | gpt-6.3-astra, effort low | Codex `turn_context` |
| vibe | none | not observed | completion request names mistral-large-4-0 at high; session metadata names mistral-5-0-flash |
| claude | haiku | claude-haiku-5-5 | Claude transcript |
| codex | gpt-6.1-terra | gpt-6.1-terra, effort low | Codex `turn_context` |

Observed:

- The second Claude call and the second Codex call each continued the transcript of the first: one file per agent holds both prompts (Claude `55c0e783-f688-4b74-a8c9-c68398855df6`, Codex `01a2d7e6-7e89-7250-af1e-baa50c4c0b33`). Vibe was called once (`1c197d15-0bde-a8a1-0446-941b9dbdb2ec`). Another directory, and an unpinned call after a pinned one, were not tried.
- Unpinned calls took the host defaults in `~/.claude/settings.json` and `~/.codex/config.toml`.
- The Claude session opened Remote Control, as `remoteControlAtStartup` is true in `~/.claude/settings.json`.
- The Codex session ran with `workspace-write` and network access.

Not run: `pair`, `steer`, any trial on padme, any local model.

Undo: `npm uninstall -g @agentclientprotocol/codex-acp`.
