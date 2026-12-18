# PR 2772: short-claim normalization moves behind forge.py

Date: 2026-12-18. Interface session, no ticket (`Ticket: none`).

- `gh pr edit` failed on padme's gh 2.46.0 (Ubuntu archive; `apt install gh` reports it as the newest) with the GraphQL error on the classic-projects field `projectCards`. Reproduced read-only: `gh pr view 2771 --json number,projectCards` errors, `--json number,title` does not. Journal records failures on 2026-07-24, 2026-09-04, 2026-12-13 (PR 2716), 2026-12-18 (PR 2769) and successful edits on 2026-10-21, 2026-10-23, 2026-11-05; cause of the intermittence not established.
- The only prescribed `gh pr edit` was `skills/merge/references/claims.md` (short `Ticket: NNNN` normalization). First head replaced it with `gh api -X PATCH`; the author objected that a harness skill must not depend on GitHub at all. The landed head adds `forge.py normalize-claims <ref>` (rewrite, write through `append_body_line`, read back; exit 1 zero/several matches, 2 unreadable, 3 no forge) and claims.md names no forge CLI.
- Gaze: three rounds (first head, new head, narrow since c1330ab2d), each self plus an OpenAI red-team seat via headless codex; all REVIEWED. Considers adopted: read refusal exit 2 instead of 1, `claims_error` passed through. The first round's own suggestion was a `forge.py set-body` verb. Verify-gate APPROVED round 1; after-merge run on c39fbcf6d passed.
- `gaze_close.py` exited 2 in every round on "seat redteam: model not observed"; the captured attribution has no red-team reviewer line.
- Updating the PR's own title and body used `gh api -X PATCH ... --input <json>` by hand, since `gh pr edit` is broken and forge.py has no title verb.
