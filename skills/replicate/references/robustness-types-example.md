# Worked example: paper 3 challenge plan v1, mapped to check types

Araújo, Arretche and Beramendi (2024), the Brazilian rural electrification
paper, is paper 3 of the toulouse-games-2026 project. Its challenge plan v1
(`3-brazil-electrification/robustness/plan.md` on branch `ai-drafts`, hash
`03a09950456e`) was drafted on 2026-11-30 before the types of
[rules.md section 7a](rules.md#7a-check-types) existed. It is unsigned and no
check ran: its dispositions are all `blocked`. The table below maps its checks
to the types after the fact, read-only. The plan itself is not retagged
(approved plans are hash-bound); the mapping is a teaching table and a test of
the typology, not a plan amendment.

Plan IDs belong to the plan: C1-C13b are checks, X1-X4 are its extras. Type
labels are separate: the extras X1-X4 all have type X.

## Mapping

| ID | Change | Primary type | Note |
|---|---|---|---|
| C1 | Centred running variable and its interaction added to each model | S2 | Controls under the same global design |
| C2 | 25 state indicators replace the Northeast dummy | S2 | Controls |
| C2b | Four macro-region indicators replace the Northeast dummy | S2 | Reading of a table note the code does not match (anomaly b); E2 only if the discrepancy record rules the note authoritative |
| C3 | Stacked six elections, tests of the change in the coefficient | S3 | Timing under the same design |
| C4 | Local regression discontinuity at 85% | X | Replaces the global comparison by a local one: a change of design, a separate proposal (rule 5) |
| C5 | Placebo thresholds 65, 75, 90, 95 | S3 | Falsification under the paper's own cut-off rule |
| C6a | Wild cluster bootstrap-t | S1 | Inference only |
| C6b | Leave-one-state-out | S1 | Leave-one-cluster-out |
| C7 | Pre-programme political outcomes as placebos | S3 | Placebo outcomes |
| C8 | Controls exactly as the table note lists them | E2 | Re-estimates the text-faithful specification; cross-reference README observation 2 in the discrepancy record. Secondary S2 if the code's controls are the intended ones |
| C10 | Changes since 2002 instead of levels | X | Identification moves to conditional parallel changes: a change of design, a separate proposal |
| C11 | First stage of connections at the cut-off | S3 | First stage. The plan estimates it with C4's local design; under that design it takes X, so the type holds only with the first stage run in the paper's own frame |
| C12 | Baseline PT share added as a control | S2 | Controls; compare C10 |
| C13a | Squares and an interaction of pre-treatment controls | S2 | Functional form |
| C13b | Baseline political controls added | S2 | Controls |
| X1 | Region heterogeneity | X | Extra (subgroup) |
| X2 | Survey reduced form and first stage | X | Extra (secondary result) |
| X3 | Population weights | X | Extra (changes the estimand) |
| X4 | Dose-response on connections | X | Extra (descriptive) |

No check of the plan is S4: the mechanism items (school attendance, R11) are in
its excluded candidates, which would be extensions.

## Counts per type

Plan v1's checks are C1-C13b: 15 checks. The extras X1-X4 are not checks and
stay outside the count.

| Type | Checks | Count |
|---|---|---|
| E2 | C8 | 1 |
| S1 | C6a, C6b | 2 |
| S2 | C1, C2, C2b, C12, C13a, C13b | 6 |
| S3 | C3, C5, C7, C11 | 4 |
| X | C4, C10 | 2 |
| Total | | 15 |

The counts partition the 15 proposed checks. Because the plan is unsigned, its
signed set is empty, and a report on it would give signed = 0 with every check
unsigned and not run. The counts show the partition a signed plan would report.

## What the mapping shows

- The plan counted C4, C10 and C11 as its fair check outside the statistical
  frame. By the typology C4 and C10 change the identification design, so they
  are X proposals that need their own approved plan; they do not discharge the
  conditional-robustness obligation, which an alternative-inference check such as C6a can.
- C8 is the only error correction. It enters the challenge plan because it
  re-estimates a correction against a recorded discrepancy.
- A sensitivity to controls (six of fifteen checks) is the bulk of the plan;
  none of the S results is a newly identified effect.
