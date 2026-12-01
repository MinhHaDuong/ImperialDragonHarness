# Acquisition code and replay evidence

At inventory, inspect the supplied package for acquisition producers: scrapers,
API clients, remote download commands, and wrappers or configuration that invoke
them. Record each located producer's code path/version and source anchor, its
role in the raw-to-analysis chain, source service or dataset, inputs and query
parameters, requested time window, and expected outputs. Record an uninspected
producer or inaccessible script as unknown; inability to inspect is not proof
of absent acquisition code. Keep credentials out of evidence and reports;
reference authentication requirements without copying secrets or signed URLs.

Use the existing README/coverage map to retain this evidence; no manifest or
assessment schema changes follow. Distinguish the team's `fetch.sh` for an
archived package or supplied local bytes from the authors' original data
collection. Successful archive ingestion alone establishes no replay of a
scraper or upstream API pipeline. Preserve the existing source/exposure boundary,
private-byte provenance, checksums, and licence/redistribution requirements.

## State what actually ran

For each acquisition producer, report one of: not replayed, attempted but
failed/blocked, replayed with observed outputs, or replay status unavailable.
These are prose evidence descriptions, not new canonical CSV statuses. Cite
actual command/version, execution date, source/query/time-window identifiers,
log and output/hash evidence where available, and coverage limitations.
Use only approved, nonsecret evidence; unavailable historical details stay
unavailable. A code file or README execution claim alone is not observed replay.

Separate executing the acquisition step from verifying its output. A successful
process exit without inspected output proves neither complete acquisition nor
equality with the historical data. State whether the expected scope was fetched,
whether bytes or relevant data content match the original archived input,
which checks were made, and which remain unavailable. Retain partial outputs,
failures, access restrictions, and missing periods. A changed upstream service
or data vintage can explain a proposed investigation but is not a diagnosed
cause without evidence. Preserve original files and first-run outcomes.

Carry the producer inventory and actual replay evidence into each cumulative
report, including not-replayed reasons and affected claims/coverage. Using
archived analysis inputs can permit a scoped analysis run while acquisition
remains unexecuted; state both facts. Derive canonical provision and execution
categories only under `assessment.md`; this evidence adds no score condition,
automatic failure, or success claim.

## Optional temporal or population extension

Original package intake under inventory’s `fetch.sh` contract keeps its existing scope.

To use the option, ask whether the original comparison can be repeated in a
named later period, cohort, or population. The executor may also flag a
candidate while inspecting the package. Start with the original frozen sample,
period, source release, estimand, specification, and comparison. Classify by
what observations change. A corrected release for the same observations and
period is **revision sensitivity**. Label it separately from the historical
replay. It needs new bytes, so it follows this procedure and its authority
route (step 3); challenge-plan approval and a delegated challenge decision never
cover it. Additional years, cohorts, or populations are an **extension**. If
one release both revises old observations and adds years, propose the two
comparisons separately. One extension mandate may cover both parts when each is
within its limits; otherwise each part follows its own route.
If the metadata leave sample membership unclear, record that uncertainty and
keep classification provisional.

1. **Check feasibility from metadata.** Use existing authorized evidence or
   read-only public catalog metadata. Cite the catalog record or documentation
   version and date. Check coverage, population, variables and units, definition
   or collection breaks, access conditions, licence and redistribution terms,
   quotas, cost, and expected compute and elapsed time. Explain which original
   comparisons remain meaningful. Mark unverified details unknown and name
   the dependency. Stop at metadata: obtaining observations, running a query
   that returns data, opening licensed access, and spending require separate
   authority. An inaccessible or unsuitable source can end the proposal here.
2. **Offer an exact plan.** In the existing project proposal or README, give
   the proposal version, source and release, original and proposed date ranges,
   population and inclusion rules, target comparison, assumptions and limits,
   required changes to acquisition and analysis, resource and time estimates
   with their basis, stopping conditions, and deliverables with output paths
   and types. Identify the original frozen paths and separate extension paths.
   Ask the author to approve that version and say exactly which acquisition
   and estimation steps, if any, the reply would authorize.
3. **Obtain authority for that version.** Two sources qualify: the author's
   explicit reply approving it, or a bounded prior **extension mandate** whose
   limits cover it, confirmed under § Extension mandate. A valid mandate is the
   author's explicit prior reply. Without either, keep the proposal **proposed,
   not executed**. Silence, elapsed time, the five-minute delegated decision
   under [decision-delegation](decision-delegation.md), and approval of a
   challenge plan cannot authorize this option. Continue the
   main report through complete when its own prerequisites are met. Record a
   refusal or withdrawal in the existing decision record and leave the original
   outputs in place.
4. **Before acquisition and again before estimation**, verify the authority
   against its source: for a reply, the author's identity, the reply's source
   and date, and the exact version it approves; under a mandate, the mandate's
   source, validity and end condition, and the recorded in-limits confirmation
   for this exact version. In both cases check conditions, current revocation
   status, any later author reply, and applicable access and spending
   permissions. Contacting a provider or publishing results requires its own
   authority. A metadata-only or acquisition-only answer covers only that
   activity. Stop at any unmet condition or material scope change and ask
   about the revised proposal. Under a mandate, also stop when actual bytes
   acquired or CPU-hours used would exceed a cap, even mid-run; keep the
   partial outputs, record the stop in the disposition record, and ask the
   author. After a cap stop only the author's explicit reply authorizes any
   further run under that mandate, re-estimated versions included; it covers
   what it names, and the mandate resumes only if the reply says so. Preserve
   the reply or confirmation separately from the plan.
5. **Report the comparison.** Keep new inputs and results separately
   versioned. Cite the executed scope, logs, output paths and comparison
   limitations, including null or adverse results. Preserve the original
   frozen evidence and its score. Place written extension results after
   Identification and before Conclusion. A requested account of the proposal
   may occupy that position if labelled **proposed, not executed**. Otherwise
   a brief status in the existing scope record suffices. Name the authority
   that ran it in that section and in AI Disclosure: under a mandate, a
   **decision under author delegation of <mandate date>**, never as the
   author's direct reply.

For example, after a catalog lists a possible later annual wave, the executor
can write: “Can I acquire release R2 for the two additional years Y3–Y4 and
repeat the baseline comparison for the original eligibility group under proposal
v1? The original Y1–Y2 comparison stays frozen. The codebook records a change
in coverage in Y4; I would report coverage by year and restrict the comparison
to common coverage. The proposal identifies time, cost, access conditions, and
the planned comparison in `extension/v1/comparison.csv` plus a written account
in `extension/v1/report.md`.” Fill in the actual source, version, years, costs,
and deliverables before asking. An example, or a proposal with neither an
author reply nor an in-limits mandate confirmation, triggers no acquisition or
computation. Under an extension mandate, that common-coverage restriction is outside the
limits unless the mandate names it.

### Extension mandate

The author may pre-approve optional extensions and revision sensitivity in a
prior written mandate, retained as the actual grant or a truthful
source-bearing transcription under [probe-approval](probe-approval.md). It is
valid only when it states every element below. A missing element means no
mandate: only the author's explicit reply to the version then authorizes it.

- **Delegation fields:** campaign and scope (papers or batch covered),
  duration or end condition, and revocation route.
- **Public data only:** obtainable without account, credential, or payment,
  under a licence that permits this use. New licensed access and spending
  stay excluded.
- **Caps in units:** maximum acquired size in bytes and maximum compute in
  CPU-hours. Caps bound the whole campaign, not each version: measure actual
  use, partial outputs of stopped runs included, and sum it across every
  version run under the mandate. The decision role below confirms a new
  version only if its estimate fits the remainder of both caps, citing the use
  so far as evidence.
- **Same estimator and specification** as the frozen original. A coverage
  restriction or specification change is outside the limits unless the mandate
  names it.
- **Named sources or source classes.**

A mandate for rerun scope or challenge plans under
[decision-delegation](decision-delegation.md) does not cover extensions
unless it also states these elements; both may share one document.

The executor never certifies its own proposal as within limits. Write and
present proposal vN to the author first, as in steps 1–2. A decision role
resolved through route, independent of the executor (the mandate's named role
or selection rule if any), then compares vN with each limit and the metadata
evidence, and decides within limits, outside limits, or unclear. Retain that
decision in the approval/delegation record as a decision under author delegation
of <mandate date>: mandate source, exact proposal path and version or hash,
each limit with its evidence, the role's requested alias and served identity,
time, rationale, and conditions. Outside, unclear, or with the route
unavailable, the proposal stays pending for the author's reply. No five-minute
wait applies: the mandate covers an in-limits version once presented. A later
author reply or revocation always overrides it; if execution preceded it,
preserve that history and reconcile affected work. A changed proposal is a new
version and needs its own confirmation. `replicate_decision.py` does not model
this question; use the manual route. Record each execution outcome in the
disposition record, citing the mandate as approval source.
