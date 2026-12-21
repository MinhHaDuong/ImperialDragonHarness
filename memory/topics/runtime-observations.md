# Runtimes and routing

## Current guidance

- Read `skills/route/ceilings.json` for model limits. Workers, leads, and unattended runs keep the 230K default. Only interface sessions qualify for model-specific ceilings. Endpoint capacity did not change the audit’s policy decision [2358], [1499], [dec21].
- The author accepted Sol 6.1 measurements as a proxy for 6.2 pending arena data. Check `measured_as` before comparing models. Route owns safeguard fallback [sol], [5930].
- The context audit names the runtimes read. Trace tools share `transcript_spool.py` roots [2402], [075f]. See [memory](memory-v8-governance.md) for missing review identity.
- In Claude Code 2.1.267, skill model selection stopped at the parent. Agent and Workflow children inherited the session model unless launched with a short token. Workflow effort was per call. Check Codex child settings in the session header [source1].
- Close stdin for headless Pi and Vibe. Pi bash defaults to 600 seconds. A recognized inline `timeout N`, including after `cd x &&`, extends the allowance to N+5. An override above 2147483 seconds broke all calls [source4], [source6], [1653].

## Hazards

- Pi took the first file per directory in this order [probe] — `AGENTS.override.md`, `AGENTS.md`, `AGENTS.MD`, `CLAUDE.md`. Unpinned children inherit the dispatcher. Unknown models can inherit unrelated settings. Padme’s local reviewer file was marked foreign. Wrappers can inherit the caller’s provider key [source5].
- A Codex finding cited a lead’s old checkout. Verify it against the reviewed head [45e1], [1600]. A usage limit or four occupied native slots can prevent a seat from starting [source9], [menus].
- Some child launches were refused when the child lacked the parent’s authorization context [8484], [rul]. A hook injected gaze notes into a review seat [2351].

## Open questions

Whether an attended raid qualifies as an interface session remains open [2365]. A timeout overrun remains unexplained [1653].

## Sources

[Tenth smelt retirements](../journal/2026/2026-12-21-tenth-smelt-retirements.md)

[probe]: ../journal/2026/2026-10-02-orchestrated-raid-closes-memory-v8-tracker.md
[2358]: ../journal/2026/2026-11-09-roar-pr2358-interface-context-ceiling.md
[1499]: ../journal/2026/2026-11-10-roar-pr2391-context-length-tokens-ticket-1499.md
[dec21]: ../journal/2026/2026-12-21-raid-181493.md
[sol]: ../journal/2026/2026-12-02-sol-workhorse-ruling-and-price-refresh.md
[5930]: ../journal/2026/2026-12-02-raid-5930f3-sol-6-2-relabel.md
[2402]: ../journal/2026/2026-11-10-roar-pr2402-codex-reader-raid-3429da.md
[075f]: ../journal/2026/2026-11-10-roar-raid-075fa8-one-roots-definition.md
[source1]: ../feedback_subagent_model_effort_levers.md
[source4]: ../journal/2026/2026-11-01-raid-1f0534-wave3-pi-agents.md
[source6]: ../journal/2026/2026-10-27-vibe-headless-seat-1279.md
[1653]: ../journal/2026/2026-12-04-raid-6a5c99-1653-inline-timeout.md
[source5]: ../journal/2026/2026-10-28-pi-padme-albert-route.md
[45e1]: ../journal/2026/2026-11-10-roar-raid-45e130-fleet-audit-trace-runtimes.md
[1600]: ../journal/2026/2026-11-29-roar-raid1600-parallel-handoffs.md
[source9]: ../journal/2026/2026-10-10-raid-1082-erg-pr-merge-pending-ci.md
[menus]: ../journal/2026/2026-11-27-raid-ebfa91-probe-menus.md
[8484]: ../journal/2026/2026-11-26-raid-8484af-auto-disabled.md
[rul]: ../journal/2026/2026-11-27-roar-1575-author-rulings.md
[2351]: ../journal/2026/2026-11-09-roar-pr2351-government-cooldown-review.md
[2365]: ../journal/2026/2026-11-10-roar-pr2365-context-length-design-note.md

## Fallback
