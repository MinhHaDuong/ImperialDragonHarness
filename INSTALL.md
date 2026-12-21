# Installation

The reference checkout is `~/.agents`; adapters connect each runtime to the
same skills, rules and tools.

Clone into an absent destination:

```bash
git clone https://github.com/MinhHaDuong/ImperialDragonHarness.git ~/.agents
cd ~/.agents
```

If `~/.agents` already exists, inspect it first. Other checkout locations are
supported: entry points resolve the checkout from their real location or an
explicit root argument.

Follow the [installation guide](design/idh-install-strategy.md) to register
resources with each runtime. `./bin/idh install` creates manifest links and
links every `bin/*` command into `~/.local/bin` (a name already taken is
refused and named; see `bin/README`), edits the shell loader, preserving
unrelated profile content and refusing same-name conflicts. Claude hooks come from the adapter plugin; Codex hooks
merge into its settings. Review these host-wide actions before running it:
there is no dry run or runtime selector, and shell integration is not opt-in.
Scheduling is left to the host.

The [operations runbook](design/adapter-operations.md) covers verification,
removal and recovery. The [adapter reference](adapters/README.md) records
loaded-skill paths and measured runtime behavior.

For an existing installation:

- `./bin/idh check [RUNTIME]` reports broken manifest entries.
- `./bin/idh status` reports installation and repository state.
- `./bin/idh sync` fast-forwards or names the changes preventing it.

## Dependencies

Required:

- Linux with GNU coreutils and `flock` (§ Platform contract below).
- `git` and `make`; `bash` for the hooks and scripts.
- Python 3.11 or later (`pyproject.toml`), with [uv](https://docs.astral.sh/uv/):
  `make` runs Python through `uv run --frozen` against the locked `.venv`,
  unless a virtual environment is already active or `uv` is absent.
- At least one agent runtime: Claude Code, Codex or Pi. Each has a minimum
  version, checked by `./bin/idh check harness <name>`; the floors live in
  `adapters/pilot-support.json`, not here.

Optional, by feature:

| Tool | Needed for | Without it |
|---|---|---|
| `gh`, authenticated | the GitHub forge backend of `scripts/forge.py` | review and gate state go to git notes (the `none` backend); but on a repository with an `origin` remote, landing a merge waits for the forge and is refused |
| `age` and `age-keygen`, and an `origin` remote | journal entries not cleared for the repository's public audience, stored as age ciphertext (`scripts/memory-capture.sh`); the per-project key, `~/.config/keys/memory/<sha256(normalized origin URL)[:16]>.age`, is created on the first private capture | such captures are refused and reported as pending, never written in plaintext |
| `systemd-run --user` (systemd 254 or later) | arming a wake for a Codex session (`scripts/runtime.py wake arm`) | `wake arm` answers NOOP (`wake send` still works); a present but unusable user service manager makes `arm` fail with exit 2 |
| `act` and `podman` | running CI locally (`scripts/local-ci.sh`) | CI runs only on the forge |
| `rtk` | the token-saving command proxy ([RTK.md](RTK.md)) | commands run unproxied |
| Zotero desktop, running | the `zotero` skill (local API on 127.0.0.1:23119) | bibliography work is unavailable |

`tickets/erg`, the ticket tool, is committed as a Linux x86-64 binary.

## Platform contract

The harness targets Linux (systemd, `/proc`, GNU coreutils, `fcntl.flock`,
XDG paths); macOS and Windows are unsupported, and WSL2 is unverified.
Evidence: every CI job runs on `ubuntu-latest`, `ci-local/` runs podman, and
`tickets/erg` is a Linux x86-64 binary. Assumptions already committed:

- `/proc`: `scripts/worktree-gc.sh` snapshots live process cwds from
  `/proc/[0-9]*/cwd`, and some tests read `/proc` too.
- GNU-only flags: `readlink -f` (for example `scripts/bashrc-loader.sh`)
  and `sha256sum` (`scripts/memory-capture.sh`), plus `stat -c` in
  `tests/test_memory_capture.sh`, are used without a fallback.
- Hardcoded mounts: `scripts/tmp_report.py` reads disk headroom for `/tmp`
  and `/home` only.
- Inferred quota: `scripts/session_scratch.py` assumes systemd's default
  tmpfs `/tmp` and caps each user at 80% of it; the cap is inferred, never
  measured.

## Runtime support

The reference clone lives at `~/.agents`. The installation strategy uses
native registration to coexist with runtime-owned configuration.
Portability is measured, not presumed: `adapters/` currently has pilot
evidence for two skills (`perch`, `yawn`) and one guard across Claude
Code, Codex and Pi. Mistral Vibe has a version and skill-path probe but no
behavioral port yet. See `adapters/pilot-support.json` and
`design/adapter-operations.md` for the current evidence.

## Transcript archive (ticket 1383)

Runtimes delete transcripts by age (Claude Code: `cleanupPeriodDays`, 180 on
padme) and keep them on the host that ran them. `scripts/transcript_archive.py`
compresses each file untouched for a day into
`<root>/raw/<host>/<runtime>/` (zstd, original relative path, source
mtime stamped on the copy, so a grown file is copied again). Headless seats that
keep no session of their own (Pi seats and Pi subagents, aider, vibe) write to
`<root>/spool/<host>/<runtime>/`, which the archive reads too. `<root>` is the
`agent-sessions` store: `IDH_ARCHIVE_ROOT`, else `$DATASETS_DIR/ours/agent-sessions`, else
`DATASETS_DIR` parsed from `~/.config/environment.d/50-datasets.conf` (systemd user services
see environment.d, interactive shells, subagents and ssh do not, hence the file fallback),
else an error: no directory is probed and no hostname consulted (tickets 1391, 1402). Each host
declares `DATASETS_DIR` there; the data layout is in `<DATASETS_DIR>/README.md` and the store in
`<root>/README.md`. Path convention:
`scripts/transcript_spool.py`; store description: `scripts/agent-sessions-README.md`. No encryption: the archive stays on
the host disk with the permissions of the live tree; encrypt before it leaves
the host (memo `design/2026-10-31-monitoring-redesign.md` section 5).

Install per host (needs `zstd`; the checkout must be at `~/.agents`):

```bash
mkdir -p ~/.config/systemd/user
cp ~/.agents/scripts/systemd/transcript-archive.{service,timer} ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now transcript-archive.timer
systemctl --user start transcript-archive.service   # first run, backlog included
python3 ~/.agents/scripts/transcript_archive.py --verify   # eligible: and archived: lines must match
```

Install the store README on each host, once the root exists:

```bash
install -m 600 scripts/agent-sessions-README.md <root>/README.md
```

On managed Pi installations, `./bin/idh install` refreshes the subagent
extension. `pi-haiku` also refreshes it at startup. The helper
`scripts/pi-subagent-link` copies both modules so plain Pi can still load
them after an upgrade deletes the old release. Plain Pi uses the installed
copies until the next refresh.

The helper replaces `--no-session` with `--session-dir <spool>`. If the flag
changes, it installs an unpatched copy, warns, and exits nonzero. During
migration, `idh install` skips an unmarked local entry point that differs
from the generated copy. Inspect local edits before replacing it.

### doudou (author's step; nothing here installs on doudou)

doudou keeps its own transcripts. Run the install above on doudou, declare
`DATASETS_DIR` in its `50-datasets.conf`, then install the push drop-in. The script
`scripts/transcript-push-padme` takes the local source from `transcript_spool.py root` and
the destination from `ssh padme transcript_spool.py root`, so padme's declared location is
the only place its path is written; compressed files only, resumable, skips unchanged ones:

```bash
mkdir -p ~/.config/systemd/user/transcript-archive.service.d
cp ~/.agents/scripts/systemd/push-padme.conf ~/.config/systemd/user/transcript-archive.service.d/
systemctl --user daemon-reload
systemctl --user cat transcript-archive.service   # the drop-in must appear
```

The leading `-` keeps an absent padme from failing the archive run; `--update`
never overwrites a newer, longer copy on padme. Spool data for doudou stays
under `<root>/spool/doudou/` until archived. Not
part of the padme timer.

## Contributing

Run checks from the checkout:

```bash
make check-fast       # fast development loop
make lint             # adherence checks
make check            # full gate
make resident-budget  # report startup context cost
```

Setup: `uv sync` creates `.venv` from `pyproject.toml` and `uv.lock`
(development dependencies, `dev` group). Activate it, or let `make` call
`uv run --frozen` for you. Credentials
belong in the external keystore and are resolved by task-specific tools.

### Ticket management

The preferred ticket system is [git-erg](https://github.com/MinhHaDuong/git-erg), an offline `tickets/` directory that lives inside each project's git repo. Install it per-project following its README. When git-erg is available, use it. Fall back to GitHub issues or any other forge when needed (e.g., for cross-team coordination).

### Skills catalog

Categories, order and regeneration: `AGENTS.md` § Skills catalog.
