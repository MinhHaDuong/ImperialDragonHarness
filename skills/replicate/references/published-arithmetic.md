# Printed-paper arithmetic in inventory

During inventory, before data or reruns, check the paper's internal arithmetic
using its printed numbers, equations, and stated definitions. This covers unit
conversions, derived magnitudes in text or abstract, and chains connecting
printed tables to reported quantities. It runs even without a replication
package. These are derived source-consistency calculations, not empirical
estimates or a judgment on the scientific validity of the paper. Data-based
statistics remain subject to rerun authority and
[independent-recomputation.md](independent-recomputation.md).

## Declare coverage and calculate sequentially

Inventory the paper's printed derived quantities, including applicable appendix
and footnote quantities, with stable identifiers and source locations. Under an
explicit selected-target scope, identify that scope and retain unexamined
whole-paper coverage. Account for each in-scope quantity as checked, unresolved,
or unexamined, with the missing source, ambiguity, or remaining work stated.
An inaccessible passage is a gap, not evidence of consistency. Reuse valid
existing calculations with their provenance rather than silently rerunning or
claiming a complete audit from a few favorable checks.

For each quantity, first retain the authoritative paper version, page/table/cell
or equation, literal inputs and output, units, printed precision, formula, and
input dependencies. Resolve the stated transformation and its assumptions before
calculating. Do not infer an unavailable baseline, variable scale, denominator,
model convention, or interpretation by choosing what matches the paper. Preserve
conflicting readings and calculate explicitly conditional alternatives when the
source permits them; unresolved meaning limits the conclusion.

Then recompute the derived quantity from the printed inputs, retaining the exact
decimal inputs, calculation steps or producer/command, and available computation
precision. Label the result derived. Show the printed and derived values in
compatible units and the signed difference (derived minus printed). Distinguish
substitution at printed point values from a bound allowing for rounding. No new
data, sample construction, estimation, simulation, or discretionary scientific
specification is authorized by this arithmetic step.

## Check conversions and conditional invariants

Check fractions versus percentages, percent changes versus percentage points,
unit prefixes, and time bases. A stock and a flow have different dimensions;
converting one to the other needs a sourced duration or accumulation rule.
Carry units through each intermediate expression instead of treating a familiar
factor as a sufficient explanation.

For a stated logit probability `p(x) = logistic(alpha + beta*x)` with other
covariates fixed, `dp/dx = beta*p*(1-p)` is a local probability derivative per
unit of `x`. Multiplying by 100 expresses percentage points per predictor unit;
`beta` itself is a log-odds coefficient, and `exp(beta*h)` is an odds ratio for
increment `h`. The absolute probability derivative is bounded by `abs(beta)/4`
under these assumptions. Check predictor scaling and the sourced evaluation
probability. For a finite increment use
`logistic(logit(p0) + beta*h) - p0` with `0 < p0 < 1`, the specified baseline,
and fixed other covariates; a derivative times `h` is a local approximation.
Interactions, transformed predictors, or averaged effects require their stated
formula and evaluation inputs. These identities supply no causal interpretation.

Apply model invariants only after identifying their conditions. Under the same
linear expression, coefficient, units, and evaluation conditions, an effect
scales with its increment. A ratio comparison also needs compatible estimands,
baselines, and nonzero denominators. Different fitted specifications need not
share coefficients or ratios. Record a violated conditional identity as an
internal inconsistency under those assumptions, preserving alternative readings;
it alone establishes neither the cause nor a scientific contradiction.

## Propagate printed rounding with its dependencies

Record each input's rounding rule and last printed unit. For rounding to nearest,
a half-unit interval can bound the unprinted value; record tie/end-point rules
or use a conservative closed enclosure when those are unknown. Truncation,
significant-digit notation, and source-stated bounds need their actual rule.
An assumed rounding convention remains explicit, not a verified source fact.

Build the feasible domain from distinct underlying inputs. Repeated appearances
of one rounded input share one unknown; totals, ratios, and other sourced
relationships can couple inputs. Treating dependent inputs as freely varying
can give misleading bounds. Retain domains, sign restrictions, and exclusions
such as zero denominators before evaluating the derived expression.

Checking corners establishes extrema only with a justified property, such as
multi-affinity on a rectangular domain or proven coordinate monotonicity over
that domain. General nonlinear expressions may have interior extrema;
dependence constraints, singularities, and domain restrictions need a suitable
interval/extremum argument. Retain the method and its bounds or state that the
bound remains unresolved. Compare feasible derived values with the printed
output's own rounding interval under its recorded rule, rather than treating
the displayed output as exact. A loose enclosure overlapping that interval
does not show an attainable reconciliation; disjoint valid enclosures can rule
it out under the recorded assumptions. Report feasibility or uncertainty
accordingly. A roughly constant printed-to-derived factor can suggest a unit
slip; the factor alone, or its absence, does not isolate a cause.

## Impossible and inconsistent reported statistics

Some printed statistics can be checked against their own definitions with no
data. Record each check like a derived quantity above, with sources and the
assumptions it needs:

- **Impossible values:** a standard error or variance that is zero or
  negative, a correlation or R-squared outside its range, a p-value outside
  [0, 1], a confidence interval that excludes its own point estimate, a
  reliability or validity index that violates its algebraic bound (composite
  reliability below average variance extracted, for example).
- **Inconsistent inference:** a printed p-value, significance marker or
  t-statistic that disagrees with the printed coefficient and standard error
  under the test the paper states, allowing for printed rounding as above and
  for the stated degrees of freedom and sidedness. An unstated test leaves
  the check conditional.
- **Sign and direction:** the sign or direction of an effect differing
  between table, text, abstract and figure.
- **Labels:** confidence levels, significance thresholds, units or caption
  descriptions that differ between places for the same output.
- **Integer requirements:** a required sample size, count or number of
  periods computed from a formula is rounded up (78.4 participants
  requires 79); one rounded down is an inconsistency.

A distribution of the p-values across one paper is not used as evidence: one
paper gives too few values to separate selective reporting from chance, and
the inference would concern conduct rather than a statistic. This section
adapts item 5 of the Institute for Replication's audit checklist; source and
licence in [data-forensics.md](data-forensics.md). Data-based forensic
checks run later, in `rerun`.

## Retain source evidence separately

Keep the coverage record, formulas, sourced assumptions, calculations, rounding
argument, and unresolved readings in existing README/report evidence, with
links to any retained producer and output artifacts. Preserve observations
before later diagnosis and reconcile them through the cumulative report's
revision record. State the coverage and limits in the inventory opening;
identify can later use this evidence in its separate scientific appraisal.

This record supplies no executed reproduction result. Do not place it in
canonical `out/reproduce.csv`, `out/robustness.csv`, the executed-route assertion
ledger, auxiliary-estimate ledger, or independent-recomputation ledger. Use
linked source/target identifiers without treating one quantity as multiple
numeric matches. It changes no CSV/schema, strict printed-digit comparator,
assertion predicate, score, ACRe level, or six-row category. Source arithmetic
neither promotes unexecuted rows nor authorizes a silent legacy reassessment.
An optional staged reviewer procedure is in
[validation.md](validation.md#optional-pdf-first-arithmetic-review); actual
exposure and lineage limits govern any claim about that review.
