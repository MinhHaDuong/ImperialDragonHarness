# pi adapter — provider-assertion rule for `pi --print` drivers

Pi is a coding-agent runtime the harness can drive with
`pi --print --mode json`. Characterized on 0.87.1 (ticket 0979,
[design/2026-10-02-pi-reroute-openrouter-0979.md](../../design/2026-10-02-pi-reroute-openrouter-0979.md)),
on padme only, one machine configuration: with an empty or absent `--model`,
Pi silently discards the explicit `--provider` and serves the request through
the first provider with a valid key on the machine (huggingface in the
2026-10-02 reproduction). Exit 0, a normal-looking answer, no warning on
stderr or in the JSON stream. In the same tests an unknown provider name
errors visibly, and an unknown non-empty model id with an explicit provider
stays on that provider with a stderr warning. Upstream fixed the empty/absent
path in 1.0.0 (earendil-works/pi#10236).

Essai 0977 observed a silent reroute to openrouter with a **non-empty**
unresolvable id under `--provider ilaas`. That trigger is unreconciled with
the characterization above: ilaas was not tested (keys pending), and nothing
shows 0977's `--model` was empty. The rule below guards both cases, since it
checks the served provider whatever the trigger.

## Rule: assert the served provider, never the requested one

Every Pi run targeting a sovereign backend (padme, Albert, ILaaS, or any
backend declared in the live Pi config) must verify that `"provider"` in the
`--mode json` output equals the requested provider **before trusting the
answer**. Concretely:

- Run with `--mode json` and read the served provider from the `turn_end`
  event's message (`turn_end.message.provider`) — the requested provider and
  the exit code prove nothing.
- If the served provider differs from the requested one, treat the run as
  failed and assume the prompt content has egressed to the fallback provider —
  potentially uncleared material leaving the sovereign perimeter.
- Close stdin: `pi --print ... </dev/null`. With stdin open, `pi --print`
  (1.4.0, padme, 2026-11-01) waits indefinitely and prints nothing, which
  reads like a dead model.
- Always pass both flags together, non-empty: `--provider <sovereign> --model
  <id>`; an empty `--model` is the reroute trigger characterized on 0.87.1
  (Pi 1.0.0 rejects the combination visibly).

## Rule: keep declared model ids resolvable

Model ids declared in the live Pi config (`~/.pi/agent/models.json`; note
`~/.pi/agent/models-store.json` is only a catalog cache) must stay resolvable:
verify the id against the backend's own model listing (e.g. `GET /v1/models`)
when declaring it, and re-verify when the backend changes its catalog. An
unresolvable id leaves the sovereign backend usable only through warnings.

## Scope today

The Pi adapter ships the bash guard extension and the wake reader
(`extensions/idh-guard.ts`, ticket 0809; `extensions/idh-wake.ts`, ticket 1316),
and the harness agents for the subagent extension (`agents/`, ticket 1426): `idh
install` links each file into `~/.pi/agent/agents/`, beside the user's own
agents. The files are generated from the repo's `agents/*.md` by
`scripts/render-pi-agents.py`; edit the source and rerun it. Only `tools:`
changes, to Pi names: Pi drops an unknown tool name such as `Read` without a
word, so a verbatim copy would launch a child with no tools. They carry no
`model:`: the extension then passes the dispatcher's own model and thinking
level to the child, and a pinned provider would be absent on other hosts
(the arena's sealed HOME). A host that wants a role on a given model keeps
its own agent file under another name.

The `pi` headless door in `skills/route/routes.json` declares no
`local_providers` (decision, ticket 1426): `gaze_seat.py` runs its local-server
check only for a door whose template carries `<baseUrl>`, and the pi door
passes `--model <provider>/<id>` instead, so the key would do nothing there. A
padme seat goes through the `aider` door, which does run the check.

Apart from the agents, the adapter does not drive Pi. No
`pi --print` call sites exist in harness code today (grep-verified in the
raid log, 2026-10-02), so this rule is a documentation guard for the adapter
pilots (tickets 0923 and 0924): when a `pi --print` driver is wired, the
provider assertion above is part of its contract, not an optional check.

Relevant ticket: [0979](../../tickets/0979-pi-reroute-sans-avertissement-vers-openr.erg)
(silent reroute characterization, versions 0.87.1 and 1.0.0).

## Default bash timeout (ticket 1648)

Pi's bash tool applies no timeout unless the call sets `timeout` (seconds).
`extensions/idh-guard.ts` sets 600 s on a bash call that carries none; an
explicit `timeout` always wins. `IDH_PI_BASH_TIMEOUT_S` overrides the value
(positive and at most 2147483 s, Pi's maximum, else ignored). When the defaulted call ends in a timeout
error, the result carries a note saying the harness default fired and how to
ask for longer.

A command that starts with its own `timeout [options] N[s|m|h|d]`, after any
`cd DIR &&` prefixes and an opening `(` (ticket 1653),
is not cut at the default: when N (plus a `-k` delay) exceeds the default, the
tool timeout is set to N plus 5 s, capped at Pi's maximum, and no note is added
since the shell's own bound is the agent's. A shorter N keeps the default.
Forms the rule does not recognise keep the 600 s default: a `timeout` that is
not the first word after those prefixes (`make && timeout 900 ...`, `FOO=1 timeout ...`,
a `cd` target with quotes or spaces), a prefix
such as `env`, `sudo`, `nice` or `time`, a pipeline, `bash -c 'timeout ...'`,
a `timeout` inside a later subshell or `$(...)`, `gtimeout`, bounds set in the
program itself (pytest-timeout, `--timeout`), polling loops with their own
deadline, and an option that takes a value other than `-k`/`-s` and their long names
(flags such as `--foreground` are skipped and the command is still read).
