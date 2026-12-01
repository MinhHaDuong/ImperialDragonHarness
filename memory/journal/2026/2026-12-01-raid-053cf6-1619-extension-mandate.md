# Raid 053cf6: ticket 1619, bounded extension mandate (2026-12-01)

Date: 2026-12-01
Project: ImperialDragonHarness

Context: cross-project request from replicator (ticket 1619): let a bounded prior author mandate pre-approve an optional new-data extension in `/replicate`. The author ruled in the interface session, after the conflict with 1613's "sans réponse il fait pas" was explained, by "raid it": a bounded prior mandate counts as the explicit prior reply. Scope also carried the harness-doctor finding of the same morning (revision sensitivity routed to an undefined approval).

Events:
- Per-ticket reimagine skipped; premise checks done by the lead. Blind-Spot pass (Opus) returned ten omissions, among them a sixth restatement of the 1613 rule (`references/rules.md`), no actor for the in-limits judgment (the helper `replicate_decision.py` cannot judge semantic bounds), undefined limits, and the reporter's quoted mandate naming no limits. The lead set reversible defaults for each and briefed the coder with them.
- One Opus coder ran hunt: PR 2635. Gaze two rounds (round 1 with a Codex red-team seat, no loophole found); one addition beyond the defaults: a run stops when actual bytes or CPU-hours would exceed a cap. verify-gate APPROVED round 1 (1m30s). Landed by `raid_land.py --cleanup`.
- `gaze_close.py` exited 2 in both rounds (seat model not observed), as in PR 2633 the same morning.

Outcome: the rule lives in `skills/replicate/references/acquisition.md` § Extension mandate; seven other files point to it. A note on 1619 tells the reporter what MANDATE.md must state. Open, not ticketed: after a cap stop, whether a re-estimated version may resume on a new routed confirmation or only on the author's reply; whether caps are per version or per campaign, projected or measured.
