# Raid 8c197a: ticket 1674, roar tracker detection by children list

Date: 2026-12-18. Received from arena (tracker 1117) as ticket-only PR 2769; implemented by PR 2770.

- Receiver review corrected the foreign framing: the harness wrote `Parent: NNNN` as a body line (valid erg) in 34 closed tickets, the last created 2026-11-12; arena put it in the header block, which `erg validate` rejects. Since 2026-11-12 trackers list children only under a children heading, so the `Parent:` path was dead in both stores.
- Blind-Spot pass (Opus 5.5) found the heading written ten ways across stores and prose ids (`arena 1231`, `PR 2702`) inside harness 1649's section; the executor brief took both in. PR 2770 reads any level-2 heading containing "children", takes as child only a list item whose first token is a 4-digit id, counts an id with no ticket file as open.
- Positive control on real trackers after the change: harness 1627 -> 1640 1641 1642; 1649 -> 1650-1653; arena 1117 -> no child, because its children are written as prose under `## Metrology core children (filed 2026-12-11)`. Step 8 fires there only once arena restates them as list items.
- Executor Sonnet 5.5, about 5 minutes; gaze self-only REVIEWED; verify-gate APPROVED round 1.
- `gh pr edit 2769` failed on the classic-projects GraphQL deprecation; the body was edited through `gh api -X PATCH repos/{owner}/{repo}/pulls/2769` and read back.
- `attribution_record.py --record-writer` refused the hand-written execute writer line ("missing or unexpected identity field"); the landing rendered attribution from notes and the capture recorded the session as writer.
