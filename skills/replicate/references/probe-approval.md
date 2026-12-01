# Challenge-plan approval

The current command is challenge; this contractual reference path is retained.
Refusal, silence, or elapsed time never supplies approval. An explicit prior
bounded mandate may authorize the decision role to decide an unanswered plan
question after five minutes under `decision-delegation.md`; the role's actual
decision supplies approval under that grant, without a second author signature.
Outside that grant there is no signature timeout, including on a later request
to complete. Compile available evidence and retain pending plans while blocked.

Before any robustness execution, retain an approval record separate from the
empirical plan, for example `robustness/approvals.md`, identifying the exact
plan path, immutable version/content hash, and date. New startup, delegation,
question, and approval records go there (rerun-scope records may live beside
the scope proposal in README). Check dispositions go in a separate append-only
record such as `robustness/dispositions.md`, keyed by plan version/hash and
check ID. Never append these records to the frozen empirical-plan bytes.
An optional extension to new years, cohorts, or populations, and revision
sensitivity on a corrected release, have their own
[proposal and authority route](acquisition.md): the author's explicit reply or
an in-limits extension mandate. Neither approval mode below can substitute for
that route. Approval covers that identified challenge plan; a driver supplies scope and provenance and cannot grant itself authority. Use one of these two modes.

## Author approval

The author may approve the identified plan in a separate record or in
conversation. Existing source-bearing approvals in a shared plan container
remain valid when their approved empirical content/version is verifiably bound;
retain that historical container and its evidence without forced migration or
a second signature. Compare the approved empirical content separately from
appended records under `decision-delegation.md`.
Preserve an actual author-written `Signed-off-by: <name>, <YYYY-MM-DD>` line
as such; agents never write that line on the author's behalf. For approval in
conversation, or another author-written approval without that line, an agent
may record an explicitly labelled **approval transcription**. Retain the
approver's identity, approval date, exact plan/version, decision and conditions,
source conversation/message reference and relevant author words, and the
transcriber's identity and transcription date. Preserve the source or a durable
reference to it. A transcription reports an existing approval; it is neither
an author-written signature nor a means to infer approval from silence,
execution instructions for another plan, or an agent's paraphrase alone.
If the source does not identify which plan was approved, return to the author.

## Bounded campaign delegation

The author may explicitly delegate plan approval to a panel or decision role for a defined
campaign and fixed perimeter. Retain the actual author delegation or its
truthful, source-bearing transcription under the preceding provenance rules.
Record the campaign identifier, authorized panel/decision role or selection rule,
perimeter (covered work and permitted changes), duration or end condition,
approval decision rule, limits, revocation route/state, and author conditions. Unspecified authority remains
with the author; incomplete delegation cannot be filled in by a driver.

For each plan/version, retain the panel or decision-role opinions, disagreements, approval
decision under the delegated rule, conditions and evidence of their fulfilment,
and the delegated approval record with actual identities and date. A majority or unanimous
vote has authority only when the author delegated that decision rule. Unresolved
conditions block execution. The panel cannot extend its own perimeter, renew
its mandate, or turn campaign approval into permanent authority.

## Separate plans

Suppose `robustness/plan.md` holds plan A with its historical approval and
check dispositions. A new research question starts plan B. Leave A and its
dispositions intact. Put B's inventory, rationale, target evidence, and
proposed checks in `robustness/plans/B-v1.md`. In the paper README, identify
B as a separate plan, cite A's path/version for context, and give B's path,
version, and SHA-256. If the change instead revises a check under A's original
question, record an amendment to A under the next section.

Seek approval specifically for B-v1 under one of the modes above. In
`robustness/approvals.md` bind the actual decision and source to B-v1's path
and digest. Pending that decision, leave B pending. Key B's dispositions to
its own version/hash and check IDs, even if A used the same check numbers.

## Amendments and boundaries

Preserve each frozen empirical-plan version unchanged. Save amendments as a
new version, with their reasons and changed hashes in the separate record,
and retain approval before executing the changed plan. The author may approve
amendments directly. A delegated panel may approve them only within its existing perimeter
and mandate; changes outside it return to the author. Earlier approval never
silently transfers to a changed plan.

Both modes retain the inventory, fairness, scope, and reporting requirements
in `rules.md` and the skill's validation-exposure boundary. Record exposure of
panel approvers as well as author approvers; blind validation keeps answers out
of all approval contexts until results are frozen. Approval authorizes only
the identified empirical checks, subject to other applicable permissions. It
adds no pipeline, publication, author contact, paid-spend, comparison, or scoring
authority. Keep campaign names, drivers, projects, cohorts, and model choices
in the local plan and delegation record rather than in this generic policy.

For unanswered decisions, perform the startup and five-minute consultation
sequence in `decision-delegation.md`. Retain requested role and served identity
separately, question and input references, plan hash, grant source/date,
consultation and decision times, rationale, disagreements, and conditions.
Label it a decision under author delegation, never an author-written signature.
Recheck current grant/revocation, plan/version, fulfilled conditions, and later
author answers immediately before computation. A later author answer overrides
before execution where possible; if work already ran, preserve its decision
and execution record beside the later answer and stop/reconcile affected work.
