# Unanswered decisions under bounded delegation

This sequence applies only to rerun scope and challenge-plan decisions.
Optional temporal and population extensions, and revision sensitivity on a
corrected release, require the author's explicit reply to the versioned
proposal or an extension mandate confirmed in limits, both under
[acquisition](acquisition.md) § Extension mandate. This sequence's five-minute
fallback never decides them: an ON grant for rerun scope or challenge plans
leaves an unanswered extension pending unless it also meets that section.
Perform
it sequentially; consultation depends on verified authority, and computation
depends on the recorded decision. The source-bearing approval/delegation
record under `probe-approval.md` is the source of truth; keep new records
separate from immutable empirical-plan bytes. Plain prose remains sufficient;
no new authority store or machine-readable mandate is required. Model choices belong in that
local mandate and are resolved through route, not fixed by this generic skill.

1. **At START**, establish ON/OFF/UNSPECIFIED before dependent work. For ON,
   read the actual author grant or source-bearing transcription and its source.
   Verify campaign, decision maker or selection rule, covered decisions and
   permitted changes, limits, decision rule, conditions, duration/end, and
   revocation mechanism/current state. Resolve the mandated role through route
   and verify actual availability now, recording requested alias separately
   from served identity and observed effort (unavailable when masked). Missing
   or conflicting authority is not ON. OFF surfaces all human stops upfront;
   UNSPECIFIED asks early. An existing plan approval is not automatically a
   grant for future unanswered questions.
2. Disclose wake/resumption capability at START. Ask the actual bounded question
   with exact plan path/version or hash, inputs, alternatives, and the author
   decision needed; retain its asking session/message source and UTC time.
   For a relay retain the original source, recorded precision, and relay time
   separately. Unknown or date-only question times cannot establish elapsed
   seconds; recover source timing or keep the question pending. Before 300
   elapsed seconds, wait. If the runtime cannot resume automatically, wait for explicit resume
   and measure elapsed time then. A queued message is not evidence of a wake.
3. When at least five minutes have elapsed unanswered, reread the source record
   and current conversation for revocation, changed plan, and author response.
   Under a still-effective ON grant, consult the actual mandated decision role
   with the question, exact plan, evidence, relevant exposure, grant source and
   limits, and existing disagreements. Obtain a deliberated decision and
   rationale under the delegated rule. Resolve any plan-review requirement in
   the mandate before this decision. If the route is unavailable, retain a
   human stop; do not silently substitute another role or infer an answer.
4. Retain the decision in the separate approval/delegation record as
   “Decision under author delegation of <date>”, with grant/source reference, exact plan/hash, question,
   input references, requested role/alias, actual served identity and effort
   evidence, question/consultation/decision times, rationale, disagreements,
   decision rule, and conditions. A refusal, request for clarification, or
   unmet condition remains a stop. Never transcribe the decision as an author
   signature. When it approves the covered exact plan under the grant, no extra
   human signature is needed.
5. Immediately before computation, the executor independently verifies the
   exact plan/version, semantic perimeter, all conditions, current grant/end
   condition and revocation, and any later author answer against their sources.
   A consultation result or helper output alone never authorizes execution.
   A changed plan needs its own approval. The later author answer overrides
   before execution where possible; retain it beside the delegated decision.
   If execution preceded the answer, preserve that history and reconcile
   affected work before continuing. Do not rewrite what already happened.

Merges, outward acts, spending, and batch freeze are excluded even when ON.
No silence can create, renew, or extend a mandate. OFF, UNSPECIFIED, incomplete,
expired, revoked, or out-of-perimeter grants retain the author decision route.
Without a valid grant, no default main-result scope and no challenge
signature timeout applies.

## Optional consultation check and manual route

The standard-library helper `$IDH_ROOT/scripts/replicate_decision.py` accepts a derived
JSON snapshot, the assigned project `--root`, an observed UTC epoch `--now`
(default: current clock), and `--output`. It never launches a model or timer.
It returns ASK_EARLY, HUMAN_STOP, WAIT, CONSULT, or AUTHOR_ANSWER; CONSULT is
eligibility for step 3, never approval or execution permission. Do not put the
helper or a harness path into the replication folder's portable instructions.

For rerun scope, bind the question to its actual README/scope proposal and
hash; no challenge plan needs to exist yet. The helper's `plan_path` and
`plan_sha256` names mean that decision input for scope, and the exact real
challenge plan for challenge approval. Do not create a challenge plan to pass
the helper. `record_path` identifies the existing approval/delegation record;
a snapshot copies evidence from it and creates no authority. For historical
shared containers where the empirical plan and append-only approval record share `plan.md`, a record-only append does
not amend the identified empirical content. Preserve that valid binding without
retroactive migration or a second signature; place new records separately.
Keep its identified version/content binding and compare that content separately on the manual route; refresh the record hash.
The helper compares whole-file bytes only and cannot distinguish these sections.
A helper hash refusal calls for source reconciliation, not automatic withdrawal
of an unchanged plan's approval.

Snapshot inputs: `state`; project-relative `record_path`/`record_sha256` and
`plan_path`/`plan_sha256`; `question` with `id`, `kind` (`rerun_scope` or
`challenge_plan`), `text`, `asked_at`, and `plan_sha256`; `grant` with `source`,
`date`, `campaign`, `decision_maker`, `selection_rule`, `perimeter`, `limits`,
`decision_rule`, `conditions`, `end_condition`, `starts_at`, `expires_at`,
`revocation_source`, and boolean `revoked`; `route` with boolean `available`,
`requested_role`, and `evidence`. Optional `author_answer` retains `source`,
`received_at`, `question_id`, and `text`. Times are UTC epoch seconds. Derive
any conservative expiry bound from the actual duration/end condition; if an
end condition has no numeric expiry, use the manual route and verify from its
source that it remains active. Such a valid mandate needs no new expiry or
author confirmation. Never invent
a duration to make the helper accept the snapshot.

The helper measures file hashes and reads the clock; elapsed seconds are
calculated as now minus question time. It checks structural completeness,
matching question/plan hashes, expiry, revocation flags, and route evidence
presence. It cannot authenticate the author, judge semantic bounds or opaque
end conditions, or certify a live route from a snapshot assertion. The executor
must do those source-based checks and refresh the snapshot at every use.

Without the helper, perform steps 1–5 directly: read the same source evidence,
compare exact file hashes and question binding, check the clock and authority,
choose the same next consultation step, and retain the evidence. The extra
cost is manual comparison and arithmetic; authority and execution requirements
are identical. No periodic wake or automatic resumption is commissioned here.
