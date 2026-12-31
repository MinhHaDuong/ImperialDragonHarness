# pi-acp-harness installed in Pi on padme and doudou

Date: 2026-12-31
Project: ImperialDragonHarness

Context: after ticket 1689 merged, the author asked whether the Pi session on padme could contact the Claude session that had filed the arena request (PR 2815). It could not: the session had no ACP tool, and `scripts/runtime_wake.py` answers "no cross-process path into a Claude Code session has been probed" for a send to Claude. The author then asked to install "pi-acp-harness", on padme and then on doudou.

What was installed, same versions on both hosts:

- `pi install npm:@sirmacik/pi-acp-harness@0.2.1`, in the personal Pi settings (`~/.pi/agent/settings.json`, key `packages`). The bare name `pi-acp-harness` does not exist on npm; the package was found by an npm search.
- `npm install -g @agentclientprotocol/claude-agent-acp@0.120.1`, the adapter the extension starts for the `claude` agent. On padme the npm prefix is `~/.local/node-v22.23.1-linux-x64`, whose `bin` is not on PATH, so a symlink `~/.local/bin/claude-agent-acp` was added, as for `npm` and `node`. On doudou the prefix is `~/.local` and no symlink was needed. On padme the adapter directory measured 394 MB.
- `vibe-acp` was already on PATH on both hosts. `codex-acp` and `pi-acp` were absent on both and were not installed.

Read before installing (version 0.2.1, 18 files, 6271 lines of JavaScript): the README, `package.json`, and searches of the source for URLs, credential reads, environment reads and process spawns. The searches found no URL in the code and no read of credential files; the code spawns the ACP adapter commands, `direnv export json` for the `agy` agent, and check commands through a shell. The README states that builder and worker sessions approve tool permissions automatically, that the reviewer's write refusal is a soft policy, and that runs are logged under `.pi-dispatch/` in the project.

Observed limits: the source has no call that loads or resumes an existing ACP session; the extension starts new sessions. The extension was not loaded in the installing session (it loads at the next Pi start or `/reload`) and no agent was launched through it on either host. `.pi-dispatch/` is not in the harness `.gitignore`.

Undo: `pi remove npm:@sirmacik/pi-acp-harness@0.2.1`; `npm uninstall -g @agentclientprotocol/claude-agent-acp`; on padme, remove the symlink.
