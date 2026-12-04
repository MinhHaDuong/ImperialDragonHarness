# Skill delegation inventory

Date: 2026-11-26
Baseline: `2ac71b23c`
Purpose: research appendix for the proposed session-role design, not a runtime
registry, permission matrix, or authorization to modify these skills.

Coverage: every local `skills/*/SKILL.md`, with relevant references and helper
paths followed. The [generated index](local-skill-screen.json) records the
entry-point roster, scanned Markdown hashes, and lexical evidence. Semantic
classification below comes from reading, not counting keyword matches.
External plugin skills and private installed skills are outside this census.
Shared-rule advisor requests remain applicable across skills; "no dedicated
launch found" does not mean a skill can never use such consultation.

A skill call can remain in the current session. A runtime fork, native child,
detached CLI, or helper-launched autonomous model stage creates a worker
boundary. Background shell jobs and application processes are not model
workers merely because they run separately. Line references below apply to
the recorded baseline, not to future revisions.

| Skill | Classification | Evidence and qualifications |
|---|---|---|
| [aap-annonce](../../../skills/aap-annonce/SKILL.md) | Conditional reviewers | Lines 73–77: review notes after validating angles, with route-selected reviewers. |
| [biblio-saturation](../../../skills/biblio-saturation/SKILL.md) | Direct conditional fan-out | Lines 39–55, 62, 101, 120: independent searches, cross-checker/judge/critic work; sequential fallback when capacity is unavailable. |
| [brood](../../../skills/brood/SKILL.md) | Project-review composition | Lines 91–94: ordinary project review; no dedicated child launcher found. |
| [choose-venue](../../../skills/choose-venue/SKILL.md) | Referrals | Lines 14–15 refer to later submission/publication workflows; referral itself launches nothing. |
| [conference-submission-prep](../../../skills/conference-submission-prep/SKILL.md) | Indirect review workers | Lines 54–58 invoke gaze, manuscript-review, or external-peer-review. Actual worker boundary depends on selected procedure/runtime. |
| [critical-lit-review](../../../skills/critical-lit-review/SKILL.md) | Conditional reader fan-out and composition | Lines 89–102: reading-note readers, sequential fallback; 147–153: saturation for novelty claims. |
| [cut-prose](../../../skills/cut-prose/SKILL.md) | No dedicated launch found | Current-session editorial procedure; shared advisor rules still apply. |
| [dashboard](../../../skills/dashboard/SKILL.md) | Explicit no-worker control | Line 13: never launches workers. Reading review evidence is not delegation. |
| [external-peer-review](../../../skills/external-peer-review/SKILL.md) | Indirect model stages and conditional fan-out | Lines 29–50: discovers readers and reuses complete manuscript-review runs, with capacity-dependent parallel collection. |
| [gaze](../../../skills/gaze/SKILL.md) | Runtime fork and conditional seats | Line 10: fork; lines 32–35: one pass/no recursion. [Plan](../../../skills/gaze/references/plan.md), lines 29–44, and [panel](../../../skills/gaze/references/panel.md), lines 14–65: native or detached review workers. |
| [harness-doctor](../../../skills/harness-doctor/SKILL.md) | Conditional model probes | Line 66 and [runtime diagnostics](../../../skills/harness-doctor/references/runtime-diagnostics.md), lines 38–40, 57, 82–83: native model CLI probes, not a standing panel. Costly probes retain author-agreement boundaries. |
| [hunt](../../../skills/hunt/SKILL.md) | Default coder child; inline alternative; indirect review | Lines 26–39: detached coder versus same-session inline. Lines 150, 173–181: adherence/gaze. Lines 52–56: consultation on reserved judgments. |
| [ingest-decision-letter](../../../skills/ingest-decision-letter/SKILL.md) | Explicit mechanical helper | Lines 23–25, 157: bundled helper is pure I/O; the current model supplies judgment. |
| [lair](../../../skills/lair/SKILL.md) | Indirect project workflow | Lines 23, 65–67 compose molt and review/landing. Lines 106, 117 prohibit turning suggestions into doctor/smelt launches. |
| [manuscript-review](../../../skills/manuscript-review/SKILL.md) | Helper-launched reader then verifier | Lines 40–50, 98–104; [runner](../../../skills/manuscript-review/manuscript_review.py), lines 474–492 and 581–586: separate model CLI stages. Resume-review reuses the reader and launches only verification. |
| [merge](../../../skills/merge/SKILL.md) | Tier-dependent indirect review/gate | Lines 33–34: bookkeeping excludes seats; 85–108: invocation responsibility. Background landing commands are shell execution, not model children. |
| [message-framing](../../../skills/message-framing/SKILL.md) | No dedicated launch found | Author-facing framing procedure; shared consultation remains possible. |
| [mission](../../../skills/mission/SKILL.md) | Skill composition | Lines 40–47 and stage references: Delegates headings assign procedures, not necessarily agents. Submission preparation can reach review workers transitively. |
| [molt](../../../skills/molt/SKILL.md) | Indirect project workflow | Lines 87–111, 290: yawn and ordinary landing/review routes. Housekeeping subprocesses are not themselves model workers. |
| [paper](../../../skills/paper/SKILL.md) | Composition with author-facing restriction | Lines 49–52: update-publist runs in the session speaking with the author, never in a delegated worker. |
| [pdf-finish](../../../skills/pdf-finish/SKILL.md) | No dedicated launch found | Lines 39–83: rendering, inspection, and isolated source variants do not establish model children. |
| [perch](../../../skills/perch/SKILL.md) | No dedicated launch found | Read-only session orientation. |
| [post](../../../skills/post/SKILL.md) | Skill composition | Lines 40–47 and stage Delegates sections: procedure ownership, not explicit child creation. |
| [raid](../../../skills/raid/SKILL.md) | Direct orchestration and recovery | Lines 133, 150, 213, 228, 278, 366–371, 408–409; detached-gaze and fix-and-regate references supply transport/recovery paths. One consumer of the common contract. |
| [reading-note](../../../skills/reading-note/SKILL.md) | Child workload and project-review composition | Lines 16, 98–102: reader workload under critical-lit-review; no prescribed fan-out of its own. Lines 87–89: ordinary project review. |
| [related-work-note](../../../skills/related-work-note/SKILL.md) | No dedicated launch found | Lines 23–48: scoped current-session research; Zotero composition is not a model spawn. |
| [release](../../../skills/release/SKILL.md) | Required parallel audit workers | Lines 49–83: security, UX, and coherence auditors. Human signing remains outside delegated authority. |
| [replicate](../../../skills/replicate/SKILL.md) | Sequential work and project-review composition | Lines 103–106 keep assessment batches sequential in one session; 213–216 require project review. Human-team references do not establish model delegation. |
| [reviewers](../../../skills/reviewers/SKILL.md) | Route-dependent reviewer execution | Lines 12–20 and [live route](../../../skills/reviewers/references/live-route.md), lines 3–27: discovery/assignment contract, not one fixed launcher. |
| [roar](../../../skills/roar/SKILL.md) | Project workflow and separate-session referral | No dedicated worker launch found; lines 128–130 keep later smelt in a separately invoked fresh session. |
| [route](../../../skills/route/SKILL.md) | Selection guidance | Lines 84–95, 122–131: chooses means and describes doors; does not automatically spawn. |
| [slides](../../../skills/slides/SKILL.md) | Explicit sequential control | Lines 35–36: page consistency requires one context. Headless soffice is not a model worker. |
| [smelt](../../../skills/smelt/SKILL.md) | No dedicated launch found | Lines 232–241: explicit fresh-session follow-up, no automatic periodic launch. |
| [test-doctor](../../../skills/test-doctor/SKILL.md) | No dedicated model launch found | Toolkit's parallel workers are test processes. Later project review can create workers through its own contracts. |
| [trace-doctor](../../../skills/trace-doctor/SKILL.md) | Diagnostic referrals | Trace analysis processes are not agents. Doctor visits are author-called; no dedicated child mechanism found. |
| [track-changes-pdf](../../../skills/track-changes-pdf/SKILL.md) | Explicit mechanical helper | Lines 103–106: no model call. Isolated builds are not child sessions. |
| [update-publist](../../../skills/update-publist/SKILL.md) | Author-facing restricted operation | Lines 126–143, 178–184: payload/outward gates; paper lines 49–52 exclude delegated execution. |
| [verify-adherence](../../../skills/verify-adherence/SKILL.md) | Runtime fork plus conditional semantic worker | Line 10: fork. Lines 194–246: distinct native or detached semantic worker, explicit missing/completion evidence. |
| [verify-gate](../../../skills/verify-gate/SKILL.md) | Runtime fork | Line 10: forked gate judgment. No further model launch established by its body; shell/test waits are not agents. |
| [yawn](../../../skills/yawn/SKILL.md) | No dedicated launch found | Lines 20, 183: read-only checks and proposals for later molt. |
| [zotero](../../../skills/zotero/SKILL.md) | Application helper, not model delegation | Lines 86–89: may launch Zotero desktop; that is not an agent. |

## Design consequences

The assignment belongs at the actual worker boundary. Inline composition
preserves the caller role; forked skill execution needs an explicit assignment
regardless of inherited history. A helper-launched model stage receives the
same contract as a native child, attributed through its existing run/stage
identity when no persistent runtime session ID exists.

A skill may be a child workload and also create a bounded specialist. An
executor running hunt inline can need semantic review; that does not promote
it to team leader. Conversely, gaze's reviewer seats remain leaves. Preserve
author-presence, independence, read-only, no-recursion, and sequential-work
restrictions rather than interpreting common assignment as permission to
parallelize everything.

The migration inventory should name creation boundaries and shared helpers,
not insert a new launch paragraph into every skill. For entries without a
dedicated path, shared advisor obligations use the same contract when they
actually create a worker. Existing runtime and skill restrictions still decide
whether that launch may occur.

## Inspection provenance

A read-only Codex advisor, `skill_delegation_inventory`, supplied the semantic
classification and evidence locations; exact model not exposed, family OpenAI.
The drafting session checked catalog membership, known positive lexical cases,
and the key helper/fork/containment distinctions. This is same-family research,
not an independent review or runtime integration test. No skill was executed
as part of this inventory, and no skill behavior was changed.
