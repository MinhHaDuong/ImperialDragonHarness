# Ticket 1689: route skill, named models moved from prose to data

Date: 2026-12-31
Project: ImperialDragonHarness

Context: arena 1326 filed a ticket-only request (PR 2815) asking that the route skill's prose stop naming default reviewers. The receiver review was recorded on ticket 1689 and the request landed on the bookkeeping tier. The author then asked for the implementation as one merge request ("go as one") after a first coder run stopped at Plan with a four-child split proposal (estimate about 3 hours). The author switched the Pi session to claude-fable-5-2 for the run. PR 2818 merged at head 013d614e7, merge commit a0f25897b.

Events, in order:

- The first gaze (head a61370b80) returned one blocking finding and seven lesser ones. The blocking one: the coder had widened author ruling 1660 from gaze review seats to ordinary review, and had written a "raise" identity that no ruling gives. Both were removed (727d4aa4f, b908ceb55). The second gaze returned REVIEWED on b908ceb55 with two considers.
- The author asked for the two considers to be fixed (c3e6234a0). The narrow gaze on that head returned REVIEWED and reported that the Claude Code recommendation file had become looser than main: main gave the Anthropic token for triage, mechanical checks and smoke runs, with the OpenAI peer "out of Claude Code"; the branch said "either identity". The loosening dated from the move to data at b908ceb55 or before; two gaze passes on earlier heads had not reported it. The author chose to restore the Anthropic-first default (54b7e3e40). A third narrow gaze, with an OpenAI red-team seat, returned REVIEWED.
- verify-gate approved in round 1 on 013d614e7. It ruled exit criterion 5 (arena told by a log line on its ticket 1326) addressed by the open ticket-only request MinhHaDuong/arena#7, citing rules/workflow.md § Cross-project work. At merge time arena#7 was open.
- The trial for exit criterion 4 was plan-only and spend-free: eight runs on Claude Code and Pi over two trees differing in grid.json alone (design/2026-12-31-route-seats-from-data-trial.md). Its tree id is skills/route at b908ceb55; the merged head differs from it by one description string in grid.json and 14 lines of the Claude Code recommendation file.
- The launching session ran `/home/haduong/.agents/scripts/model_freshness.py --routing` from the ticket worktree and read exit 1; that script path is the primary checkout on main. The worktree's own `scripts/model_freshness.py --routing` exited 0.
- A Pi subagent whose agent file pins no model took the session's model: the coder and the three team-lead runs reported claude-fable-5-2.
- Neither the coder nor the launching session ran the 30-minute checkpoint classification of skills/raid/references/checkpoint.md.

Left as merged: `routes-recommendations-codex.md` lines 23-24 and `routes-recommendations-claude-code.md` near "Which model for which work" say "the identity" for cheap judgment, where `tier_rule.cheap_judgment` lists two. The model names in scripts/trace-stopguard.py, scripts/gaze_wall_analysis.py and skills/lair/log-agent-metrics (audit item 5 of the ticket) were outside the exit criteria and are unchanged.

References: tickets/closed/1689-route-move-every-named-model-out-of-the.erg; review rv-20261231-pr-2818-1f05; memory/evidence/attribution/2026-12-31-review-attribution-pr2818.md.
