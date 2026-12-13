# Roar: ninth smelt PR 2716 reviewed, fixed and landed

Date: 2026-12-13. PR 2716 (smelt-2026-12-06), head f6c3e777b, merged at
ff12b8a86 on the author's "fix and merge"; after-merge record pass.

- Gaze rv-20261213-pr-2716-e598 (head 80e138949): REVIEWED with four
  considers (force-with-lease claim beyond its sources; "Merge Without
  Review" case missing sources for 2675/2714 and dropping 2402/2428/2436;
  ruling count five vs six listed; two lessons dropped: seat finding vs
  reviewed head, `writer:` before raid_land). Seats: tests, one Sonnet
  fidelity seat, self.
- `gaze_close.py` exited 2: "model not observed" for the Sonnet seat; the
  captured attribution for pr:2716 holds the self seat only.
- `git rebase origin/main` stopped on a conflict in memory/MEMORY.md; aborted
  and merged origin/main in instead (2cce9e3ba), clean.
- All four considers adopted in one commit (f6c3e777b). `merge-gate.py tier`
  read the full diff as bookkeeping (memory and ticket paths only), so it
  landed on the mechanical record with no narrow gaze or verify-gate on the
  post-review commit.
- `gh pr edit 2716 --body-file` exited 1 on the Projects (classic)
  deprecation GraphQL error; `gh api -X PATCH "repos/{owner}/{repo}/pulls/2716"
  -F body=@file` succeeded and read back. A PATCH spelling the repo as
  MinhHaDuong/.agents answered 404.
- `raid_land.py 2716 --ruled-head - --ruled-claims -` ran unrefused from an
  interface session after the author's "fix and merge"; read-back
  `MERGED f6c3e777b`.
