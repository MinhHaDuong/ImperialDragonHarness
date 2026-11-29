# Validation exposure and calibration

Apply the skill's exposure check before opening case answers or delegating
retrieval. Record the run purpose, people/helper contexts exposed, sources
already read, and which papers or cohorts informed the rules under evaluation.
A report hidden during execution does not make a development paper fresh.

## Calibration and unused targets

When paper outputs help choose an implicit implementation convention, record
it as calibration. Before evaluating unused targets, commit a dated freeze
identifying the calibration tables/statistics, alternatives tried, chosen
conventions and reasons, and the targets not used for those choices. Bind it
to the code, inputs, environment, and comparison rules with their identifiers
and hashes. Preserve earlier choices and results rather than rewriting them.

Evaluate the unused targets under the frozen choices and report their results
separately from calibration matches. Record any subsequent inspection,
adjustment, or target reselection as post-hoc, with its reason and a new freeze
before another evaluation. An output used to choose or revise a convention is
no longer unused for that choice. If choices or targets were fixed only after
seeing results, disclose that timing; a later freeze cannot make it prospective.
These records use the existing printed-digit tolerance and scope declarations.
For faithful Stata-to-Python canonical CRA eligibility, also apply
[assessment.md](assessment.md#faithful-stata-to-python-cra). Calibration and
unused-target records alone do not verify model, sample, or standard-error
equivalence. These records change no comparison rule and authorize no new challenge checks.

## Fresh-paper validation

Unused tables within one paper share its data, estimators, and development
history. Their agreement checks transfer within that paper; it does not
establish independent performance on fresh papers or cohorts. Freeze the
rules, selection procedure, targets, and comparison protocol before evaluating
a fresh validation set. Exclude papers and development cohorts that informed
those rules, and disclose prior exposure and any post-hoc changes. Keep case
answers from executors, helpers, and plan approvers until outputs are frozen.
Unknown or newly discovered exposure limits the validation claim; preserve the
results as disclosed reproduction/development evidence instead.

Weschle- and Atanasov-derived development evidence is excluded from fresh
validation of the resulting rules, as required by Replicator ticket 0004
(`tickets/0004-held-out-benchmark-of-replicate-on-about.erg` at commit
`a0bac78e9a8dac4647786822f2395cfcfad6d2b0`). The Gavard mapping is likewise
exposed calibration evidence. These cases remain usable for ordinary
reproduction or appraisal with disclosure. Paper/cohort eligibility and
exposure are separate from a within-paper unused-table split; report both.

## Optional PDF-first arithmetic review

When a reviewer is used for inventory's [printed-arithmetic check](published-arithmetic.md),
an optional staged workflow can reduce anchoring. This adds no universal
reviewer or panel requirement and respects the run's existing source exclusions.
First record the actual PDF version/hash, permitted inputs, reviewer context,
and prior exposure. Ask the reviewer to read that PDF and write sourced formulas,
units, calculations, rounding limits, and unresolved readings before seeing the
audit. Preserve this first-pass artifact with its revision/hash and completion
time before disclosing the audit. A missing first-pass freeze leaves the staged
sequence unverified.

Then disclose the audit and record the disclosure time and inputs. Ask the
reviewer to compare both records, seek source-supported alternative readings
that could reconcile the discrepancy, and preserve disagreements and unresolved
assumptions. Keep both passes rather than rewriting the first after disclosure.
Describe this as PDF-only only if the actual permitted first-pass inputs and
known exposure support that description. Unknown or prior exposure remains
visible; withholding this audit cannot erase earlier answers. Same-family review
adds replication, not independent model lineage. A PDF-first sequence alone
certifies neither blind/fresh-paper validation nor scientific validity.
