# Imperial Dragon Harness — State

Last updated: 2027-01-02T19:41Z

Live counts: `erg ready tickets/` · `erg list` · `/dashboard`.

## Handoff
Choose implementation and ordinary review workers for AI-related work by task. The author let the 1627 Sol 6.2 default lapse after Arena 1224 (1662). Sol 6.2 remains eligible at measured low and medium effort, and Opus stays routable. The decision covers launched workers and review seats. One-shot advisor calls prefer Astra 6.3 at medium effort, subject to clearance and family constraints (1663).
Opus and Sonnet are routed at 5.6 by author choice of 2026-12-23, not yet measured on the grid (1684). Terra 6.1 is routed provisionally until its arena bench reports (1660).
The default gaze review seats and the tier rule live in `skills/route/grid.json` (`clusters.ECONOMIQUES`), and the route prose only points to them (1689). Arena is told through MinhHaDuong/arena#7, which arena had not merged on 2026-12-31.
Pi on padme and doudou carries the third-party extension `@sirmacik/pi-acp-harness` 0.2.1 with the Claude, Codex and Vibe ACP adapters. `dispatch` answered for all three on doudou on 2027-01-02; `pair` and padme are untried. Its sessions run outside the route and review trail; limits are in `launch_doors.pi.acp` of `skills/route/routes.json`.
Review records link writers and seats to their sessions (1685) and carry the served model where the log proves it: headless Claude seats, and Pi seats on Anthropic or padme; Codex and Vibe stay "not observed" (1686, 1687).
The author ruled out a Google connection on 2026-12-03 (1636).
On padme, the after-merge hook adds `~/.local/bin` to PATH so non-interactive shells can find uv (1625).
The revised replication reports and missing-source guidance apply to future runs. The frozen batch keeps its recorded revision and scientific delegation stays OFF. The author waived the real delegation trial for that freeze alone. A future delegated decision requires a new mandate and a record of the decision when made. See closed tickets 1589 and 1599.
Main-update guard (1045): enforce on padme and doudou since 2026-10-27 16:20Z (1268 whitelists git's pack-refs). Watch window closed 2026-11-03: no refused row on doudou; padme's journal not read. Back out with `git config --unset idh.mainGuard`.
Merging: the before-merge record is the cheap set; the main-update hook starts the full after-merge run (1226, 1265).
Review flows (design/2026-10-27-review-merge-flows.md): F1 default, gaze answers and verify-gate verdicts on `refs/notes/review`, pushed at landing, the PR comment a pointer; F2 (local gated merge) only for repositories with no origin remote. Web sessions read and relay-publish (outcome B).
DOIfetch: not installed by `idh install` (1343); the zotero skill runs it on demand with `uvx` at the pinned tag `v0.4.0` (unsigned, author ruling 2026-10-29), with open sources first and shadow sources as fallback.
Agent credential (1196): Claude Code shells use a fine-grained PAT through `~/.config/gh-agent` (no admin; owner login for the author's acts). Codex and Pi get it through the `codex`/`pi` wrappers in `scripts/shell-init.sh` (1284); launches outside them stay on the owner login. `refs/notes/*` is not protected by the forge ruleset.
Resident rules (ruleset review 2026-11-01): the budget counts loaded text, HTML comments stripped (cap 15186); they reach Codex and Pi via generated `~/.codex/AGENTS.md` / `~/.pi/agent/AGENTS.md` (1424); `pi --print` needs stdin closed.
Model-service transmission authorization prints in every session's start context (PR #1783); whether Codex's managed approval reviewer reads it is untested.

