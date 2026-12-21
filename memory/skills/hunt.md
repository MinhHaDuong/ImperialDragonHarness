# Hunt cases

## A worktree left half removed on 2026-12-13 and 2026-12-14

The lander reported skipped cleanup while a measurement was running. The worktree had lost its registration and tracked files. A separate trial reproduced partial removal with unreadable scratch and no worker. In another trial tracked files survived the error. The file sets differed. Sources: memory/journal/2026/2026-12-13-roar-raid-e18451-health-actor-and-tmpdir.md and memory/journal/2026/2026-12-14-raid-5bf4d1-cleanup-and-test-scratch.md.
Use: after a removal error, check registration and surviving files separately before resuming work.

## A suite stalled near completion on 2026-12-13

With TMPDIR in the worktree, a worker spun for more than four minutes at 99%. The default completed in about 50 seconds. The author approved the scratch policy on December 17. Sources: memory/topics/ci-and-test-suite.md and memory/journal/2026/2026-12-17-scratch-review.md.
Use: distinguish agent scratch from tool-managed temporary files when briefing a worker.
