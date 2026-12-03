# I4R audit protocol comparison and replicate follow-ups — 2026-12-03

Context: the author asked to compare `skills/replicate` with I4R's public
`i4r-audit` skill (AI-audit-protocol, commit 00501a7, CC BY 4.0).

Events:
- Comparison found I4R strong on data forensics, privacy and cross-family
  critique; it has no causal-identification review. Published as a private
  artifact page (owner-only).
- The session first proposed borrowing "cross-family review" and marking the
  replication report high-risk; the author pointed out that the report is not
  high-risk under decorrelation.md and asked about a finalisation panel. Grep
  showed replicate's finalisation calls no panel; `external-peer-review`
  provides one but only on explicit request.
- Tickets filed: 1645 (data forensics, PR #2674), 1646 (Makefile with one
  target per check and one for all; recommend /external-peer-review at
  complete without launching it; PR #2676).
- Raid on 1645 (Opus) merged PR #2675; wrap-up PR #2677.
- Author rulings logged on 1645: per-paper p-value distribution test stays
  out; I4R cited as plain text, no harness-extension-point marker.
- check-agnostic.sh refuses `github.com` even as non-clickable text, so the
  citation names the GitHub repository and commit instead (PR #2678, gaze
  REVIEWED, verify-gate APPROVED round 1).
- gaze_close.py exited 2 on PR #2678: seat model not observed
  (`--masked-evidence` not passed).

Outcome: 1645 closed; 1646 open and unblocked.
