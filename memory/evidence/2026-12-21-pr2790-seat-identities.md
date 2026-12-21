# Gaze seat identities, PR 2790 (2026-12-21)

Review rv-20261221-pr-2790-2dfe (request rq-20261221T142747935Z-2d43,
run gz-20261221T142747983Z-a5d4), reviewed head
0152cc72dd1ee4fef74a8e9d836f3239f015e83c, verdict REVIEWED.

The gaze answer on notes records both worker seats as `model=not
observed`: the door pins are requested names, not observed ids, so the
affected reviewer lines are runtime-masked.

Sources (read 2026-12-21):
- notes answer 20261221T143148518Z-padme-72a235db on review
  rv-20261221-pr-2790-2dfe (`review_notes.py answers --unit pr:2790 --latest`).
- correctness seat: headless pi door, pin padme/qwen4-35b-a3b-nvfp4:medium,
  family padme; its report's first line (read before cleanup removed the
  review worktree) was `worker: model=padme/qwen4-35b-a3b-nvfp4:medium ·
  family=padme · runtime=pi · door=headless`.
- redteam seat: headless codex door, pin gpt-6.1-terra, family openai; its
  report's first line was `worker: model=gpt-6.1-terra · family=openai ·
  runtime=codex · door=headless`; codex thread
  01a29901-26fc-7a90-a8a1-d67a9aba41ef archived with verified backup by
  `codex_reviews.py --repo /home/haduong/.agents --review
  rv-20261221-pr-2790-2dfe --apply` (status archived, 2026-12-21).
- self item: session model padme/qwen4-35b-a3b-nvfp4, runtime pi.
