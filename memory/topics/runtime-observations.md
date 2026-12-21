# Environment: runtimes, models and routing

Dated observations on named versions; unprobed current behavior stays unknown. Routing belongs to `skills/route/`;
no grid here. Rules loading per runtime: `rules/README.md` § Loading per runtime.

## Current guidance
- Claude Code levers (v2.1.267): a skill's `model:` never reaches children; `Agent`/`Workflow` inherit the session model unless each launch passes a short token; `effort:` pins the child; `Workflow opts.effort` is per call [source1]. Codex `spawn_agent` honours `model`/`reasoning_effort`; read the session header, not the self-report.
- **Context ceilings** (author, 1497, 1499): `skills/route/ceilings.json`: 230K default, 450K for an interface session on Sol or Opus, 550K on Astra or Fable; workers, leads and unattended runs keep 230K [2358][1499]. The audit kept the same result at 240K after adding service context metadata [dec21]. Whether an attended raid counts as an interface session remains open [2365].
- **Routing** (author, 2026-12-02, option B): Sol 6.2 is the workhorse, Opus stays listed; the grid carries `gpt-6.2-sol` on Sol 6.1 measurements by the author's choice, with `measured_as` provenance, until arena benches 6.2 [sol][5930]. `codex exec -m gpt-6.2-sol` served gpt-6.2-sol [adb6]. The Opus 5.5/Fable 5.x safeguard fallback is in route § Safeguard fallback; the first-hand page read corrected an aggregator's "frontier-LLM-development classifier" [adb6][sol]. Trace cost tables were refreshed (1632): Haiku had been priced at ten times list [sol].
- **Context audit** reads Claude Code, Codex and Pi and names the runtimes it read [2402][2407][2397]; trace tools share `transcript_spool.py` roots [075f]. **Rules reach every runtime** (re-probe 2026-11-01, 1424) [source2].
- Pi: `pi --print` hangs on an open stdin (`</dev/null`). Pi 1.4.0 reads `~/.agents/skills`; unpinned children take the dispatcher's model [source4][source5]. Pi bash calls default to 600 s (1648); an inline `timeout N`, also after leading `cd x &&`, extends it to N+5 s (1653); an override above 2147483 s broke every call [6a5c][1653].
- Headless `vibe -p` works as a read-only seat with `</dev/null` [source6]. padme's local LLM service changes within days [source7][source8].
- In the #2749 archive run, all 17 eligible Codex threads matched both archive and decompressed backup by digest. A seat lacking a successful report stayed active [local].
- Codex supplies other-family seats; a usage limit leaves none [source9]; its headless door pins `medium` [source10]. Seats launched as Luna reported Sol (2026-11-10, 1600); that seat's one finding cited the lead's old-main worktree, not the PR head: check a finding against the reviewed head before adopting it (2423) [45e1][1600].
- Author rulings: design for all three runtimes (2026-10-21); the gaze orchestrator changes only from arena data (2026-10-29).
## Hazards
- A native answer can omit model and effort even when the archive records both [dec16]. requested pins are not observed identities [masked]. Native slots cap at four: a gaze seat could not start until a coder freed one (2594, 2541) [d471][menus].
- Automatic approval refused sending code to Anthropic or an external CLI when the child's context lacked the user's authorization (2527, 2582, 2594) [8484][rul][d471].
- Pi loads only the first of `AGENTS.override.md`/`AGENTS.md`/`CLAUDE.md`; an unknown model gets another's settings; padme's `~/.pi/agent/agents/code-reviewer.md` is a FOREIGN file. Wrappers do not unset a caller's OpenRouter key. Vibe cannot report a provider-qualified id.
- Reload a helper's `--help` in a long session (1307). A hook injected gaze notes into a Codex seat (2351) [2351].
## Open questions
- Pi's 195-minute gaze on a local 27B recurs? Untested. Faster gaze orchestrator: hypothesis. One `timeout 300` call ran 820 s, cause not established [1653].

## Sources

[dec16]: ../journal/2026/2026-12-16-raid-db72b7.md
[dec21]: ../journal/2026/2026-12-21-raid-181493.md
[local]: ../journal/2026/2026-12-15-roar-codex-history-and-local-pi.md

- Carried claims and adapted native provenance: [accepted sixth report](../smelts/2026-11-01-sixth-smelt.md), [fifth native annex](../smelts/2026-10-30-fifth-smelt-native-notes.md), and [sixth native annex](../smelts/2026-11-01-sixth-smelt-native-notes.md).

- Provenance: [source inventory](../../design/memory-v8/source-inventory.md); revisions in [source-revisions.tsv](../../design/memory-v8/source-revisions.tsv).
- [First raid on pi](../journal/2026/2026-10-02-first-raid-on-pi-pr1153.md), [raid 0902](../journal/2026/2026-10-03-raid-0902-gaze-risk-band-pr1155.md), [raid 0938](../journal/2026/2026-10-03-raid-0938-profiles-subsystem.md)
- [Mistral 4 pi context](../journal/2026/2026-10-07-mistral4-pi-context-correction.md), [routing review](../journal/2026/2026-10-09-routing-review-round-and-host-hygiene.md), [round two](../journal/2026/2026-10-09-routing-review-round-two.md)
- [PR 1390](../journal/2026/2026-10-14-raids-1080-1089-wrap-up.md), [Arena separation](../journal/2026/2026-10-13-arena-separation-and-force-merge.md)
- [Raid under Vibe](../journal/2026/2026-10-02-raid-853-937-979-1014-vibe-runtime.md), [raid forge-less](../journal/2026/2026-10-27-raid-forge-less-and-guard.md)
- Off the page, in its episode: stale `routes.json:100` [source4].
[masked]: ../journal/2026/2026-11-07-raid-d35fb4.md
[2358]: ../journal/2026/2026-11-09-roar-pr2358-interface-context-ceiling.md
[1499]: ../journal/2026/2026-11-10-roar-pr2391-context-length-tokens-ticket-1499.md
[2365]: ../journal/2026/2026-11-10-roar-pr2365-context-length-design-note.md
[2402]: ../journal/2026/2026-11-10-roar-pr2402-codex-reader-raid-3429da.md
[2407]: ../journal/2026/2026-11-10-roar-pr2407-pi-reader-raid-626455.md
[2397]: ../journal/2026/2026-11-10-roar-pr2397-audit-names-runtimes-read.md
[075f]: ../journal/2026/2026-11-10-roar-raid-075fa8-one-roots-definition.md
[45e1]: ../journal/2026/2026-11-10-roar-raid-45e130-fleet-audit-trace-runtimes.md
[2351]: ../journal/2026/2026-11-09-roar-pr2351-government-cooldown-review.md
[sol]: ../journal/2026/2026-12-02-sol-workhorse-ruling-and-price-refresh.md
[5930]: ../journal/2026/2026-12-02-raid-5930f3-sol-6-2-relabel.md
[adb6]: ../journal/2026/2026-12-02-raid-adb67b-padme-day.md
[6a5c]: ../journal/2026/2026-12-04-raid-6a5c99-receive-three-tickets.md
[1653]: ../journal/2026/2026-12-04-raid-6a5c99-1653-inline-timeout.md
[1600]: ../journal/2026/2026-11-29-roar-raid1600-parallel-handoffs.md
[d471]: ../journal/2026/2026-11-30-raid1593-1599-delivery.md
[menus]: ../journal/2026/2026-11-27-raid-ebfa91-probe-menus.md
[8484]: ../journal/2026/2026-11-26-raid-8484af-auto-disabled.md
[rul]: ../journal/2026/2026-11-27-roar-1575-author-rulings.md
- Off the page, in their episodes: strata `xhigh`/`port` [source7], `runtime.py wake` and `CLAUDE_CODE_CHILD_SESSION` [source11], Pi DEGRADED raids and `pi-haiku`, Pi defaults drift (PR #1390), gaze in a coder self-only 5/5, the audit's session-count difference [1499], a Fable route smoke reporting `claude-fable-5-2` [d471].

[source1]: ../feedback_subagent_model_effort_levers.md
[source2]: ../journal/2026/2026-11-01-ruleset-review-and-diet.md
[source4]: ../journal/2026/2026-11-01-raid-1f0534-wave3-pi-agents.md
[source5]: ../journal/2026/2026-10-28-pi-padme-albert-route.md
[source6]: ../journal/2026/2026-10-27-vibe-headless-seat-1279.md
[source7]: ../journal/2026/2026-10-31-cross-family-gate-dropped.md
[source8]: ../journal/2026/2026-10-12-t1048-cycle3-speed-stage-and-production-switch.md
[source9]: ../journal/2026/2026-10-10-raid-1082-erg-pr-merge-pending-ci.md
[source10]: ../journal/2026/2026-10-30-raid-70b3bc-codex-seat-effort-1365.md
[source11]: ../journal/2026/2026-10-28-raid-6530fd-runtime-verbs.md

## Fallback
