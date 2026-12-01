# Cumulative local report

This procedure runs after every stage, including a scope or approval stop.
It adds no command or publication authority. Read all written sections, compare
claims with current evidence, and retain contradiction-driven revisions before
building. Apply `report-style.md` for captions, checklist additions, robustness
counts, and truthful signature/disclosure. Reuse valid computations; a coherence reread is still required.

1. Choose the I4R template from `templates/INDEX.md`, using the
   context the folder already holds: the template I4R named in the assignment
   first. Otherwise use the kind of work and the paper's field and journal:
   choose Commentary from Forensic Report for forensic commentary on specific
   problems; choose Psychological Science Phase 2 for a reproduction report
   in that I4R project; use General for other reproduction and robustness
   reports. Psychology alone does not establish Phase 2 membership. If the
   context leaves the specific templates equally applicable, use General and
   explain the uncertainty. Copy the chosen Word or
   LaTeX files into `report/` if absent and record in `manifest.json`
   `template{name, record, version, reason}`; the reason is one sentence naming
   the evidence. The template governs the format, with the reading order of
   § Reading order below. Where it is silent, follow `rules.md`.
   No template fits (a format or field none covers)? Say so, give the reason,
   and propose an adapted structure for this replication in
   `report/structure.md`, starting from the closest template and naming each
   section changed. Record the closest template with `"adapted": true`. Do not add a replacement generic I4R template. The explicitly requested
   supplement in `report-components/README.md` supplies owned Identification
   components alongside the selected template; it is already authorized and
   needs no renewed confirmation. It changes no archived template or assessment
   row. Other format adaptations retain the confirmation requirement below. A person confirms the adapted
   structure before using that adapted structure; retain an available local opening and
   record the adaptation blocker meanwhile.
   Optionally read each record's `links.latest` on Zenodo (needs the network)
   and report a newer version; do not switch to it.
2. Write and compile the cumulative report in `report/` after each stage,
   including every available written section under § Reading order below.
   Preserve dated pre-output questions and
   objections, the original identify freeze, and separate append-only
   after-checks notes; reordering a later report must not rewrite those records.
   Keep relevant template-specific preregistration/other sections where
   evidence applies. Preserve their source and state unavailable evidence.
   Use the template's documented build route; inspect the compiled artifact
   and unresolved references. Retain each compiled stage cut, including consecutive stages in one session
   and scope/approval stops: give it a distinct stage/version path and record
   its source/evidence-base commit, build command and environment version,
   artifact SHA-256, and actual build status in the existing report README or
   manifest. Keep earlier cuts rather than overwriting them with the final PDF.
   A failed build records its blocker and log, with no successful artifact hash;
   retain the last successful cut under its own stage. Use the pinned offline
   LuaLaTeX/Biber route in `report-components/README.md` when available, checking
   the selected template dependencies rather than substituting another engine.
   Record actual build/artifact status and blocker.
   A failed build or absent compiler cannot be reported as a compiled output. Name the paper's method in the summary
   (rule 8). Include all six rows of the Reproducibility Table, derived from
   `assessment.json`, with each evidence basis and any "not yet assessed"
   status visible (`assessment.md`). Show unexecuted rows as “not yet assessed — not yet run”
   when no execution evidence exists, with reasons; retain any verified
   provision-based impossibility and label its distinct basis. Unknown provision
   is “not yet assessed”, rather than a failed computation. Distinguish provision-based
   impossibility from observed execution failure. Show only discrepancies
   in the detailed statistic comparisons, rounding values to three digits
   from `out/reproduce.csv` and `out/robustness.csv`. This comparison display
   rule does not suppress or round the stored auxiliary artifact. Identify
   auxiliary estimates separately with their provenance and lack of numeric
   comparator; exclude them from match/discrepancy totals and score denominators.
   Report independent recomputations under `independent-recomputation.md`
   separately from author-code comparisons: production outcomes and strict
   printed-comparison outcomes, denominators, failed/not-run reasons, and
   stable target/scope/run provenance. Reconcile linked ledger targets and
   reruns without double counting; retain required unknown coverage and missing
   author code. This evidence supplies no canonical/selected scoring success
   or combined reproduced numerator.
   Report range/inequality assertions separately as confirmed, not confirmed,
   or unresolved, with target, source, boundaries, and coverage evidence. Keep
   their totals separate from numeric comparison counts and category derivation;
   include unresolved assertions even when detailed statistic lists show only
   discrepancies. Retain applicable empirical footnote evidence and explain
   bibliographic exclusions, unquantified assertions, and unresolved coverage
   under `assessment.md` § Empirical footnote applicability, with declared
   whole-paper/selected scope visible. Put each robustness result beside its original estimate.
   Disclose AI assistance. If selected-target work was requested, also show its
   separately labelled six-row table and target declaration. Keep any reference
   comparison scoped and distinguish printed categories from inferences under
   `assessment.md`; mismatched or unknown scope supplies no
   unqualified agreement score.

3. Maintain one local `report/<citekey>-replication.html` note draft from the
   compiled report's current evidence, stage/status, scope, and blockers. Do not
   claim an unavailable build succeeded; a pending draft states that limitation.
   Follow the skill's Zotero note section for frontmatter and host outward gates.
4. Collect AI provenance from the start in existing README/report records:
   host and harness repositories and commits (including the skill version),
   stage/role, actual observed identity or unavailable, calls and work-share
   evidence where measurable, source/exposure boundaries, and reviewer limits.
   Requested model pins do not prove served identity. Complete uses these
   records to finalize AI Disclosure; missing historical evidence stays missing.
5. Carry `acquisition.md` producer inventory and actual replay evidence into
   the report, including unreplayed reasons and separately proposed temporal
   extensions. An extension without an author reply or a mandate confirmed in limits by
   an independent routed role remains
   proposed, not executed, and allows
   the main report to reach complete. Include an optional section between
   Identification and Conclusion for written results, or for a requested and
   labelled proposal-only account. Omit empty headings. Distinguish in-frame/out-of-frame checks and their original
   estimates, applicability, approval, and actual dispositions under
   `report-style.md`; unavailable evidence never fulfills the outside-frame
   proposal obligation. Preserve all signed-plan dispositions: completed, failed, blocked, withdrawn,
   adverse, and inconclusive results, reasons, and amendments. Scope limits and
   missing execution stay visible through complete. Keep computational misses
   beside separately evidenced cause/impact judgments under
   `scientific-appraisal.md`; scientific plausibility never rewrites a frozen row.
   Apply `discrepancies.md` for the comparison type, prespecified diagnostics,
   second-digit counts, and sourced specification-selection discussion after
   a key-result reversal.

Identification is still
source-based, early, and runs no new estimates; its threats lead to approved challenge checks. Deep
literature review of the causal model and ontology is an optional additional
report section only on explicit request, not a default identify requirement
or blocker; targeted primary-source spot checks remain required. The report exists from inventory rather than waiting
for a final command. One resumed request updates one note draft, without
publishing it or mutating historical notes/frozen artifacts.

## Reading order

The author's next-version reading order is: opening/inventory, Computational
Reproducibility, conditional Robustness Reproduction, Identification
discussion, any written optional extension, and conclusion. A partial report
includes every available written section in that order, without empty
chapters or forced holes. Inventory begins the opening and provision
assessment, not a full scientific review. Identify still runs next, early
and without empirical estimates; its draft is then the last available
section. Rerun inserts Computational Reproducibility before that discussion;
challenge inserts conditional Robustness Reproduction after reproduction
and before Identification. Complete adds the conclusion and rewrites the
introduction and AI Disclosure. Execution remains inventory → identify →
rerun → challenge → complete. Stage and cut indices name those execution
stages, not immutable final section numbers. This reading order applies to
the next report version; historical stage cuts and the existing frozen batch
remain unchanged.
