# Raid 1691 integration catch

- Context: raid `f30ddf` worked parent ticket 1691 through children 1692 and 1693 to remove Claude Code-only command recommendations while preserving author-typed command examples and ruling 1222.
- Observable event: after the child merges, the combined integration review found that `skills/smelt/SKILL.md:13` still recommended `/smelt`; the reviewer returned `INTEGRATION: FINDINGS` and kept the parent open.
- Follow-up: PR #2828 changed that line to runtime-neutral wording while preserving `[<project-repository>] [--dry-run]`. Its first gaze returned `ESCALATE` because an ad-hoc comparison script exited before its assertions; a fresh gaze returned `REVIEWED`, and verify-gate round 1 returned `APPROVED`.
- Outcome: PRs #2826, #2827, and #2828 merged, and parent 1691 was autoclosed by #2828. The combined child tree passed `make check` with 4,141 passed and 30 skipped before the one-line follow-up; the final after-merge record for merge commit `c5f88d925c11e8c4fc9cc99c7e823e17e15a8116` passed.
- Non-blocking environment observation: Codex ACP dispatch could not spawn `codex-acp` (`ENOENT`); headless `codex exec` completed the requested work. No adapter was installed or bypassed.
- References: tickets/1691-audit-claudisms-such-as-clear-in-user-fa.erg (now under `tickets/closed/`); PRs #2826, #2827, and #2828; `memory/evidence/attribution/` records for those PRs.
