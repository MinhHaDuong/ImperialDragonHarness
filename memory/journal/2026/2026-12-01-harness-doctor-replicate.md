# Harness doctor visit: replicate (2026-12-01)

Date: 2026-12-01
Project: ImperialDragonHarness

Complaint or triage input: the author asked the harness and built-in skill doctors to look at `skills/replicate` (61 commits since 2026-11-20). Earlier visits: no ticket of theirs left open.

Probes and controls:
- Lint (`skill_text_lint.py`): control fired on the trace-doctor fixture (body_lines, date, history_phase, long_fence). 38 hits on 22 files. Kept: body_lines (SKILL.md 734, `assessment.md` 909), ticket_word 5 and the dated provenance notes (instance residue, ticket 1621). Dismissed: dates in example JSON and source retrieval dates; history_phase on "Phase 2" (a template name); history_used_to (ordinary verb).
- Reading probe (one Opus reader, read-only): control fired on the harness-doctor/test-doctor shared stance (`skills/test-doctor/SKILL.md:18`). Findings 1-3 re-read at source by the coordinator.
- Runtime diagnostics. `claude plugin validate` on a scratch copy of the skill: passed; control (yawn without `description:`) flagged. `claude doctor` headless (2.1.333): install health only, no per-skill section, so `references/runtime-diagnostics.md` overstates it. `codex debug prompt-input` (0.172.0): replicate listed with the same description; control `hunt` listed. `/skill-doctor`: unavailable (author form, not run).

Findings above the floor:
- Revision approval: `skills/replicate/SKILL.md:40-43` requires the author's reply for an updated release; `references/acquisition.md:53-55` sends a corrected release to an undefined "sensitivity-plan approval". Logged on ticket 1619, which rewrites that text.

Below the floor, ticketed together at the author's request (ticket 1621): Gavard and Carter case answers in required reading (exposed cases are declared, so no false blind claim today); unprefixed example `outcome_key`s against the `cra:`/`crr:` rule; two section pointers naming the wrong file; zotero `publish-notes` restated; instance residue; SKILL.md sections only some runs need; the guards rule restated as shell; the mapping file name misspelling Schoch.

Below the floor, not ticketed: `skill_text_lint.py` crashes on a directory argument (IsADirectoryError); pass files.

Revisit condition: once 1619 and 1621 close, rerun the lint and the reading probe on `skills/replicate` and check that the revision route is stated once and the case values are gone.
