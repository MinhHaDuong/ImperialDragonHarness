# Causal identification review

Adapted from replicator's `doc/identification-method.md`, developed on one
exposed case (`gavard-schoch-mapping.md` § Other exposed worked examples, read
only after the skill's § Validation exposure and calibration). The source note
attributes its prompts to Pearl
(2009), *Causality*; Pearl, Glymour, and Jewell (2016), *Causal Inference in
Statistics: A Primer*; and Cinelli, Forney, and Pearl (2022), “A crash course
in good and bad controls.” This adaptation retains its DAG conventions and
eleven prompts, generalizes the RDD examples, and replaces its probability-based
verdict definitions. The case's causal judgment supplies no verdict for
another paper.

## Scope and evidence

Draft an **Identification** section within `report/` during identify, before
rerun and without empirical estimates. Its place in the report, partial
reports included, follows `cumulative-report.md` § Reading order. Compile and reread them after every stage. Preserve dated pre-output
questions and objections, the original identify freeze, and a separate
append-only after-checks note; later placement changes no execution stage
or historical frozen record. Declare the exact causal claim and estimand: the
treatment or exposure, outcome, population, comparison, and time horizon.
Reuse a selected-target scope ID when applicable and state any difference
between that numerical target and the causal claim reviewed.

Work sequentially: establish the claim, map the design, appraise the prompts,
then argue the judgment; each step supplies the next step's evidence. Use the
paper, supplements, published critiques, and reported tests with page, table,
or figure anchors. Distinguish what the authors claim, what critics claim,
and what the reviewers infer. Unavailable sources remain evidence gaps.

This review runs no new estimates. Put proposed empirical checks, including
sensitivity analyses or bounds, into the existing `challenge` plan for
[approval](probe-approval.md) before execution. Keep causal identification distinct from
statistical significance and estimator robustness: a precise estimate or
stability across specifications alone cannot establish a causal interpretation.
ACRe and all six Reproducibility Table rows assess computation only; never
feed these judgments into their categories, criteria, or statuses.

This causal review is one part of `scientific-appraisal.md`, which connects
argument/model, source facts, and implementation evidence. Descriptive,
predictive, and meta-analysis claims use that generic appraisal without a forced
causal DAG or identification label. Preserve any material noncausal premises
alongside the causal argument.

## Fidelity and credibility

Keep two argued judgments distinct: does the reported estimation implement the
sourced graph/estimand faithfully, and is that graph scientifically credible
against relevant other studies and common sense? Before rerun, execution remains
unavailable; inspect the reported specification and source/code evidence without
claiming it ran. Use targeted verified primary-source checks for material links,
retaining inspected passages, contradictions, and missing evidence. Work
unattended within the source boundary; pass blind exclusions to every advisor
before retrieval. When saying a study supports a graph link, inspect its
primary evidence, actual claim, context, and limits. Association alone is not
causal evidence; a result in one context is not universal. Retain unresolved
links as evidence gaps. Saturated literature review of the causal model and
ontology is an optional additional report section only on explicit request,
not a default identify requirement, workflow stage, or blocker. Targeted
primary spot checks remain required. No new estimates are authorized by this
source appraisal.

## Map the design with a DAG

Open the causal Identification section with the graph in the report body,
captioned with the exact claim and estimand (exposure, outcome, population,
comparison, and horizon). Before any appraisal table, write a paragraph explaining
the material weaknesses in plain language: how each could change the comparison
and which part of the causal claim remains uncertain. Then present the threats
table and explain what the available checks actually found, with their limits. Use stable labels for
both and refer to them throughout the argument. The source-based prose
supplies the explanation behind the table rather than hiding threats in prose.

| Path or identifying assumption | Status | Source-anchored evidence and limits | What would rule out the threat |
|---|---|---|---|
| Name the graph path or absent-arrow assumption | Use one of the six threat statuses below | Distinguish author, critic, and reviewer inference; retain unknowns | Specify discriminating evidence and assumptions; if untestable, say so |

Cover every material threat and tie it to the declared claim. A reported test
alone cannot rule a threat out. Distinguish existing evidence from a proposed
new check requiring challenge approval. This presentation retains the verdict
scale below and the separate noncausal scientific-appraisal route.

A directed acyclic graph (DAG) maps the assumed causal relationships. An
arrow A → B says that A can change B; a missing arrow excludes a direct
causal effect in this model, while indirect paths may remain.

| Mark | Meaning |
|---|---|
| Rectangle | Observed variable |
| Dashed rectangle | Unobserved variable |
| Bold arrow | Causal path claimed by the paper |
| Grey arrow | Path threatening that claim |
| Double border | Variable conditioned on through a control, sample restriction, or fixed effect |

Draw the design actually estimated, including treatment timing, selection,
and conditioning. For an RDD, include the running variable and threshold;
other designs need their own assignment mechanism. Use temporally distinct
nodes when feedback would otherwise create a cycle, explaining the time
ordering rather than silently deleting a relationship.

Give every node and arrow a source anchor and identify whose claim it is
(author, critic, or reviewer inference). Record the absent-arrow assumptions
that identification relies on, with their rationale and evidence limits;
an omitted arrow is an assumption, not evidence of absence. Keep competing
source-supported graphs visible when they imply different conclusions.

## Adapt the eleven prompts

These prompts guide appraisal; they are neither exhaustive nor a universal
test of identification. For each, record applicability and its reason, the
source-anchored evidence, whose claim is assessed, a reasoned finding, and
remaining uncertainty. For every applicable item, write two plain-language
explanatory sentences: first the economic story, then why the evidence or
assumption matters for the stated causal claim. Introduce technical terms
after that explanation.

Use exactly one of these threat statuses for each item, with its reason and
source evidence. The status describes this threat for the declared claim, not
an overall reviewer judgment or a computational category.

| Threat status | Meaning and required reason |
|---|---|
| **Unresolved, not yet tested** | A relevant concern has no adequate completed check in the available evidence; identify the missing check or source. |
| **Unresolved, not testable with these data** | The available data cannot discriminate the concern; name the assumption and the evidence that would be needed elsewhere. |
| **Unresolved, tested but inconclusive** | A completed check leaves the concern unresolved; report its result, detectable alternatives, and precision or power where available. |
| **Confirmed problem** | Source evidence establishes a specific failure for this claim; identify the failed condition and its consequence, without extending it to other claims. |
| **Not a concern here (reason)** | An applicable concern is ruled out by a claim-specific argument and adequate evidence; state the reason and scope. A passed diagnostic alone cannot establish an untestable assumption. |
| **Does not apply (reason)** | The concern does not arise under this design or claim; give the design-based reason rather than treating missing evidence as inapplicability. |

A reported test describes what was examined; its existence alone does not
resolve the threat. State its observable implication, result, detectable
alternatives, and power or precision where reported; unavailable power stays
unknown.

Core identifying assumptions can be untestable. Separate source evidence
about testable implications from argued support for untestable assumptions.
A passed diagnostic or failure to reject its null cannot establish those
assumptions; a favorable test result remains evidence within its limits.

1. A common cause of treatment and outcome can make their association look
   causal (confounding). Name that cause, the open path, and the design feature
   or assumption that would block it, including relevant unobserved causes.
2. A difference between treatment groups threatens the claim only if it also
   affects the outcome through an open path (confounding versus association
   with treatment). Adapt this to the actual comparison: an RDD needs
   continuity arguments at its cutoff, while a geographic border can coincide
   with an administrative change. Smoothness of one variable alone establishes
   neither continuity of all potential outcomes nor absorption of other causes.
3. Evidence that a factor predicts treatment does not establish that it also
   changes the outcome, or conversely (the two arms of a confounding path).
   Assess both links and whether the design leaves that path open. A
   pre-treatment factor can affect an outcome measured later; the outcome's
   measurement date does not make the factor post-treatment. A difference
   caused by treatment itself needs a different causal account.
4. Adjusting for something treatment changes can remove part of the effect or
   introduce bias (bad controls). Explain whether the target is a total or
   direct effect and which assumptions justify adjustment, rather than
   treating every mediator adjustment alike.
5. Restricting attention to people who survive, respond, or enter the sample
   can create an association between otherwise separate causes (colliders and
   sample selection). Show the causes of selection and the conditioning
   actually performed, rather than inferring bias from selection alone.
6. Adjusting for a pre-treatment variable can connect separate causes of
   treatment and outcome and create bias (M-bias). Timing alone does not make
   a safe control; locate the proposed path and establish whether adjustment occurs.
7. A control variable's reported coefficient need not measure its causal
   effect (Table 2 fallacy). Each such interpretation needs its own estimand
   and identification argument; an adjustment set for the treatment effect
   need not identify the effect of a control.
8. Finding that treatment changes both an intermediate variable and the outcome
   does not establish that the former caused the latter (mechanism from two
   total effects). Consider other channels and the additional assumptions
   needed to identify mediation from those separate effects.
9. The recorded treatment can combine several changes, so its effect may not
   isolate the intervention named in the claim (compound treatment and exclusion).
   Distinguish a bundle effect from its components; where an instrument is
   used, appraise its exclusion restriction and other required assumptions.
10. Errors in who received or was assigned treatment can change the comparison
    (treatment misclassification). In an RDD examine coding near the cutoff
    where relevant; elsewhere trace the error through the design's assignment
    and measurement process without assuming a direction or size of bias.
11. Treatment can affect comparison units, and people can choose which group
    they enter (interference and sorting). Appraise these separately with
    design-specific implications: sorting around an RDD cutoff is one example,
    not a requirement for every design. State the resulting limits on the
    treatment definition, comparison, and population.

Add design-specific assumptions these prompts do not cover; for example,
parallel trends in a difference-in-differences design or instrument relevance
in an instrumental-variables design. Cite any existing sensitivity evidence,
state what it bounds under which assumptions, and leave a proposed new
calculation to the approved `challenge` plan.

## Trace IV exclusion paths

For instrumental-variable and shift-share designs, state the intended
instrument-to-treatment-to-outcome path. Enumerate credible paths from the
instrument to the outcome that bypass the treatment as defined by the
estimand. For shift-share instruments, state which variation the design
claims as exogenous and examine the relevant shares, shocks, and links to
the outcome. Use the existing threat table to record each bypass, the
evidence bearing on it, and what remains unresolved. Record one of these
evidence dispositions alongside its separate threat status:

- **Tested** — cite the diagnostic, explain the implication it tests, and
  give its result and limits.
- **Argued** — cite the design restriction or substantive argument and state
  which assumptions it needs.
- **Open** — name the unresolved bypass and what evidence could resolve it.

A path can remain a material threat after a reported test or argument.
Appraise instrument relevance, shared causes of the instrument and outcome
(exogeneity), and possible mechanical dependence from a shared input as
distinct issues. Where one also creates a bypass, specify the path.
Propose new diagnostics through the approved challenge workflow.

## Appraise claimed mechanisms

Record the **effect verdict** on the declared effect. Separately, record a
**mechanism appraisal** for each claimed channel, including claims that a
channel accounts for most of the effect. Identify the source wording, the
intermediate variable or process, and the strength and scope of the claim.
Trace the source evidence for each link and ask whether the design identifies
the channel or its contribution, including any assumptions required for
mediation or decomposition. Compare the wording with what the evidence can
support. Evidence of treatment effects on both an intermediate variable and
the outcome leaves the causal link between them to be established.

Use the same [reviewer judgment scale](#give-an-argued-reviewer-judgment)
separately for each causal claim. Record **not claimed** when the paper makes
no causal mechanism claim. Use **underdetermined** when the paper claims a
mechanism but evidence is insufficient to judge it. The effect verdict
follows the design and assumptions for the effect, independently of the
mechanism appraisal. Freeze both assessments before rerun and put later
evidence in the separate after-checks note.

For a worked application, consult the
[exposed mechanism and IV example](berkes-gaetani-identification-example.md)
only after applying § Validation exposure and calibration in the skill.

## Give an argued reviewer judgment

Before the judgment, explain which unresolved assumptions and threats matter
most for the declared claim, which source evidence supports them, and which
remain untestable or undocumented. Seek a different-family perspective for
substantive causal reasoning through the route skill. Preserve disagreements
and disclose an unavailable perspective; another same-family pass provides
replication of review, not lineage independence.

This table is the canonical definition of the qualitative labels for the skill's
effect verdicts and mechanism appraisals. Apply each label only with a
claim-specific argument. Reports and components refer here for definitions.

| Reviewer judgment | Meaning |
|---|---|
| **Well identified** | The design supplies a coherent identification argument, the main assumptions have argued support, and the available evidence leaves no material unresolved threat. State any untestable assumptions and the limits of reported diagnostics. |
| **Plausibly identified** | The causal interpretation has an argued basis, but a material unresolved assumption or threat keeps the conclusion provisional. Explain why the available support warrants that judgment despite the gap. |
| **Weakly identified** | The identification argument has material gaps or threats that substantially limit support for the claimed causal interpretation. Explain what remains defensible and what the evidence cannot settle. |
| **Not identified** | The stated design and assumptions do not identify the declared causal claim, or the evidence establishes a failure of a required identifying condition. Specify the failed argument; this does not establish that the true effect is zero. |

These are argued reviewer judgments, not standardized certifications,
reproducibility statuses, or technical weak-identification diagnostics such
as weak-instrument diagnostics. Record any such technical diagnostic
separately under its actual definition. When the sources cannot support a
label, say **underdetermined**, name the missing evidence, and explain what
would permit judgment. Do not force a label or generate model-invented subjective
probabilities or percentages of causal validity; traceable observed frequencies
remain allowed under the quantity rules below.

End with evidence that would strengthen or weaken the judgment and questions
for the original authors; do not send them. Apply the same evidential standard
to favorable and adverse conclusions, following rule 4 in `rules.md`. Preserve
the DAG, source map, checklist, and judgment with the report so that a reader
can trace each conclusion without rerunning an estimate.

## Quantities and later evidence

Never invent subjective probabilities or percentages of causal validity.
Traceable observed frequencies are allowed when their numerator, denominator,
units, and source are given; they do not measure causal confidence. Report
small samples as M / N (%) using the actual counts and relevant denominator,
with the source and unit (people, clusters, studies, or checks). Do not invent
a numeric cutoff for “small,” or reconstruct counts from rounded percentages.

Where valid, express an attrition or tipping sensitivity in absolute numbers
of respondents as well as the effect's units. First establish the estimator,
outcome bounds and scale, relevant denominator (often an arm, not the total
sample), and whether each person's contribution is linear. For a fixed-denominator,
unweighted mean on a unit-bounded outcome, changing one person's outcome across
the full range shifts that mean by 1 / N. Only under these conditions can
K ≈ |effect| × N illustrate the number of full-range individual changes needed
to offset that mean shift. Label it derived arithmetic, show and check the
calculation, and explain any rounding and feasibility limits; it is not a
universal tipping formula. A difference of arm means needs the affected arm's
denominator and contributions from each changed arm. A percentage-point effect
must first be expressed as a proportion. Other outcome ranges require the
corresponding rescaling.

Adding missing respondents changes the denominator, so attrition cannot in
general use that shortcut. Regression, weighting, clustering, nonlinear
estimators, and restrictions on feasible changes require a method justified
for that estimator and design. If the sources or approved analysis do not
support a conversion, state the gap without inventing a respondent count.
Any new empirical sensitivity calculation remains an approved challenge;
source appraisal authorizes no new estimate.

Preserve the original identify record and its freeze unchanged. Record later
checks in a separate dated after-checks note, mapping every finding to its
threat ID, check ID, and source or generated artifact. State the original
status and any revised assessment with reasons there, keeping the original
source/DAG assumptions and author, critic, or reviewer provenance traceable.
Keep threat status, overall reviewer judgment, and ACRe/computational categories
separate throughout.
