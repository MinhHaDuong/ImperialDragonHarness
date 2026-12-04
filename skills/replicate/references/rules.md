# Eight rules for an I4R replication report

Source: Abel Brodeur, "Pre-Games Meeting", Institute for Replication,
November 2026, slides 3-16, as converted in replicator's
`doc/brodeur-i4r-pregames-2026/2026_i4r-pregames.md`. The rules below
restate the talk. The I4R report template chosen from `templates/INDEX.md` is the
authoritative format. Apply `report-style.md` for captions, report/article
numbering, checklist presentation, and AI disclosure.

Written for a team that is not all economists. Two words first:

- **Reproduction** (computational reproducibility) asks whether the
  authors' data and code give the numbers printed in the paper. This narrow
  computational question leaves parallel appraisal of the scientific argument,
  model, and facts to `scientific-appraisal.md`, with separate conclusions.
- **Robustness** asks whether the result survives reasonable changes:
  another way to compute standard errors, without outliers, another
  definition of a variable. A result that survives is *robust*; one that
  breaks under a reasonable change is *fragile*. Both findings are useful.

A **specification** is one exact way to estimate the model: variables, sample,
estimator and standard errors. A **coefficient** is the estimated effect; its
**standard error (SE)** measures its uncertainty; the **p-value** says how
surprising the estimate would be if the true effect were zero.

## 1. The Reproducibility Table is always present

Coverage follows empirical meaning, including applicable footnote results
supporting the target, under `assessment.md` § Empirical footnote applicability.
Distinguish merely bibliographic notes, unquantified asserted checks, and printed
numeric results. Preserve their sources, computational applicability, and
whole-paper/selected scope in the inventory and report; an assertion supplies no
invented numeric match or automatic category.

Retain all six rows. Mark established categories Fully, Partially, or No;
show unresolved rows as "not yet assessed", with their reason. For execution
not attempted, append "not yet run" and its reason; this changes no stored
status or category. Each stage compiles all six rows in its local report. If the chosen
template fixes the three category columns, leave them unmarked for an
unassessed row and place its status beside it. Inspection establishes
provision; output comparisons establish numerical execution. A verified
from-raw impossibility may have No with an explicit provision-based basis,
distinct from an observed failed run (`assessment.md`).

| | Fully | Partially | No |
|---|---|---|---|
| Raw data provided | | | |
| Cleaning code provided | | | |
| Analysis data provided | | | |
| Analysis code provided | | | |
| Reproducible from raw data | | | |
| Reproducible from analysis data | | | |

*Raw data* is what the authors collected or downloaded. *Cleaning code*
turns it into *analysis data*, the file the regressions read. You can fill the
first four rows before the Games when their evidence permits; unknown
coverage remains visible. The six-row table always includes Fully and
unassessed rows. In the separate detailed statistic comparisons, show only
the results that did not reproduce; individual matching statistics are not
listed there. Estimates retained without authoritative printed numeric
comparators are separate auxiliary evidence under `assessment.md` § Auxiliary
estimates, outside discrepancy counts and scoring denominators. Published
range/inequality assertions have separate confirmed, not-confirmed, or
unresolved evidence under `assessment.md` § Published assertions. Preserve
their actual targets and boundaries; keep them visible separately from the
detailed statistic list, numeric counts, and canonical categories.

For trivial published statistics without author code, follow
`independent-recomputation.md`: retain production and strict printed comparison
separately, with failed/not-run reasons and separate counts. Missing author code
stays recorded; this evidence supplies no canonical or selected scoring success.

For an explicitly requested selected target, additionally show its separately
labelled six-row table and scope ID under `assessment.md` § Selected-target
assessment. The canonical whole-paper table keeps its meaning; selected
categories never substitute for its unknown rows or its grid criteria.

## 2. Three-digit precision, always beside the original

Report every statistic to three digits: coefficient, SE, and p-value or
confidence interval. Put each robustness result next to the original
estimate. If the paper prints no number (only a figure), use the reproduced
value as the original. A check with no original to compare with is
probably unfair or unusable: ask I4R.

This is a report-display rule; stored comparison and auxiliary CSV values stay
at full precision. Cross-reproduction agreement uses the separate deterministic
three-significant-digit equality contract in `assessment.md` § Comparing two
reproductions, retaining originals and difference. Display formatting does not
establish that agreement or change the article's printed-digit tolerance. Preserve published range/inequality operators and boundary
semantics in the separate assertion evidence; display rounding never changes
the predicate or supplies an exact published comparator. A reproduced robustness
baseline supplies no invented printed comparator for reproduction scoring. Preserve produced estimates
without such a comparator under the separate auxiliary contract in
`assessment.md`; it grants no new check-selection or execution authority.

Use `discrepancies.md` to distinguish internal article inconsistencies from
printed/recomputed differences and to qualify causes with evidence. Report
prespecified diagnostics beside the strict verdict; never widen its tolerance.

## 3. Table layout

The first column is the reproduced original. Then add one column (or one
pair) per alteration. The table notes name the original table number and
say exactly what changed.

## 4. Be fair

The point is not to break the paper; it is to do good science. Do not hunt
for the specifications that remove significance or flip a sign. A report
that finds everything robust is as valuable as one that finds the results
fragile, as long as the checks are fair. Plan approval follows
[the author or bounded campaign delegation contract](probe-approval.md);
selection by an executor alone supplies no approval.

## 5. Stay in scope

Robustness checks focus on the paper's main models. Heterogeneity
analyses (does the effect differ by group?) and extensions (new questions)
are not robustness. I4R does not feature them. They may go in the report as
extras. To repeat the original comparison for new years or cohorts, follow the
[optional extension procedure](acquisition.md). The author decides on the
exact proposal before acquisition or estimation, by a reply or by a bounded
prior mandate whose limits an independent routed role confirms cover it.

## 6. The report is itself reproducible

Share all new code, and new data where allowed, with the report. Scripts
write their numbers to a table file (CSV), so anyone can rerun them and get
the same table.

## 7. The robustness menu

Checks the paper does not already run belong in the menu. A robustness check
asserted in the paper without numbers or code is eligible for the plan and
cannot be rejected as a duplicate on that ground. Propose it when it bears on
the main result; the authorized approver may reject it for another explicit reason.
Proposal does not authorize execution. Examples:

- undisclosed deviations from a pre-analysis plan;
- fixing coding or data errors (a fix counts as a robustness check only
  under the conditions of [section 7a](#7a-check-types)). Verify
  country identifiers and merge keys, for example when labels confuse the
  Republic of the Congo with the Democratic Republic of the Congo, Niger
  with Nigeria, Guinea with Guinea-Bissau or Equatorial Guinea, or Sudan
  with South Sudan. Corrections to the supplied inputs belong here. A
  corrected upstream release follows the extension approval rule in
  [acquisition](acquisition.md);
- other clustering, weighting of observations, or computation of standard
  errors or indices;
- parametric against non-parametric approaches;
- a multiverse or specification curve for outlier handling and other sample
  restrictions, or for variable definitions. Predefine defensible choices
  such as winsorisation thresholds, sample cuts, and alternative proxies or
  treatment measures. Run every approved compatible combination and display
  the distribution of estimates by comparable estimand and scale. Record
  incompatible combinations and explain which choices drive the results
  ([Simonsohn, Simmons & Nelson, 2020](https://doi.org/10.1038/s41562-020-0912-z));
- placebo outcomes. Generate synthetic or random outcomes with a known zero
  treatment effect, preserve the dependence and other outcome features relevant
  to the proposed test under the null, and rerun the original specification.
  Compare the rejection rate with the planned nominal rate and state which
  null-generating conditions the calibration covers;
- placebo treatment. When the assignment mechanism justifies randomisation
  inference, draw placebo assignments at the original assignment unit, respecting
  strata, clusters, and other design restrictions. Enumerate assignments when
  feasible or predefine a draw count (roughly 1,000 as a starting point) and a
  seed. Rerun the same statistic and locate its observed value in the resulting
  null distribution;
- re-coding the analysis in other software (from Stata to R, say).

If the paper does not reproduce or its data are badly flawed, robustness may
be impossible. Consult I4R.

Each planned check carries a type from [section 7a](#7a-check-types).

## 7a. Check types

A check either corrects an error, where a right answer exists, or tests a
sensitivity, where the check measures how far the conclusion depends on a
defensible choice. I4R supports this error-versus-sensitivity distinction; the
subdivision below is the author's. The type is a label on the plan's check, set
once when the plan is written; it never replaces the check ID. Type labels are
distinct from check IDs: a plan's IDs (for example C1, A7 or X1) are its own,
and these labels are not reused as IDs.

**E. Error corrections.** The paper does not do what it says. Classified by
where the gap lies.

- **E1 reporting**: between what the code computes and what is printed
  (truncation, a bias-corrected estimate printed with a conventional standard
  error, a slope printed as a jump, a copy error).
- **E2 implementation**: between what the text says and what the code does
  (state fixed effects announced and a linear state code run; controls in the
  code differing from the table note).
- **E3 data**: in the construction of variables or identifiers (overlapping
  categories, pseudo-codes used as clusters, an outcome that cannot be rebuilt
  from its stated source, country-code confusions).

An E check belongs to the challenge plan only when it re-estimates the
corrected specification in the challenge stage and cross-references its
discrepancy record. A reporting or implementation gap that is only observed
stays a discrepancy of the reproduce stage
([discrepancies](discrepancies.md)) and appears in the Reproducibility Table,
not among the robustness checks (the reproduction-versus-robustness boundary in the opening of this file).

**S. Sensitivity analyses.** The paper does what it says; does the conclusion
depend on defensible choices? Sensitivity shows dependence on assumptions, not
a newly identified effect.

- **S1 inference**: clustering, wild bootstrap, placebo calibration,
  leave-one-cluster-out.
- **S2 specification**, under the same identification: controls, estimator,
  functional form, multiverse.
- **S3 identification**: diagnostics and falsification under the paper's own
  design (timing and pre-trends, placebo cut-offs and outcomes, whether the
  instrument or cut-off moves treatment, balance, first stage, sensitivity to an
  omitted confounder). A different identification design, such as a local
  comparison replacing a global one, is not S3: it stays a separate proposal
  with its own approved plan (rule 5, `SKILL.md` challenge step).
- **S4 mechanism**: does the claimed channel hold. S4 checks feed the
  mechanism appraisal of `identification-review.md` and issue no second
  mechanism verdict.

**X. Outside robustness.** Heterogeneity, extensions of scope, extensions with
new data (rule 5, [acquisition](acquisition.md)), and a change of
identification design awaiting its own proposal. X items are reported apart.

A check that both corrects an error and tests a sensitivity takes its primary
type and names the other in its note. Types apply to plans written after this
section; an approved plan is bound by its hash and is not tagged afterwards. A
worked mapping is in [robustness-types-example](robustness-types-example.md).

## 8. Summarise the method; split the day

The report's summary of the paper names its method, for example "the paper
reports a laboratory experiment" or "a panel regression on country-year
data". On the day, the morning goes to reproduction, data problems and coding
errors; the afternoon goes to robustness and writing. Do the mechanical work
(does the code run?) before the Games, and keep the day for teamwork.
