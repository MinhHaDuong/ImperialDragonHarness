# I4R report templates

Copies of the Institute for Replication templates, so each stage can compile its cumulative local report offline
and reproducibly. Source: Zenodo, licence CC-BY 4.0 (credit "Institute for
Replication" when a report reuses a template). Retrieved 2026-11-25; every
checksum matched the Zenodo API on that date. Independently rechecked on
2026-11-26; metadata and file checks are recorded in
[`design/1559-template-verification/zenodo.json`](../../../../design/1559-template-verification/zenodo.json).
Each LaTeX zip holds `main.tex`,
`main.pdf`, `references.bib` and a `README.md` (LuaLaTeX, biber, biblatex-apa).

| Record | Template | Use it for | Section skeleton |
|---|---|---|---|
| [23226406](https://zenodo.org/records/23226406) | Reproduction Report – General (v1, 2026-10-08) | Default: any paper without a more specific template | Introduction; Computational Reproducibility; Discrepancies Between Preregistration and Article; Robustness Reproduction/Replication with New Data; Conclusion |
| [23214112](https://zenodo.org/records/23214112) | Reproduction Report – Psychological Science Phase 2 (v1, 2026-10-07) | A Psychological Science paper in I4R's Phase 2 project, or one I4R names this template for | Same skeleton as General, with the new-data section marked OPTIONAL |
| [23597737](https://zenodo.org/records/23597737) | Commentary from Forensic Report (v1, 2026-10-23) | A forensic, AI-assisted commentary on specific problems (unexplained exclusions, design confounds, privacy, missing observations) rather than a reproduction and robustness report | Introduction; Computational Reproducibility; Commentary (one subsection per finding); Conclusion |

## Files

| Record | File | Bytes | md5 (Zenodo) |
|---|---|---|---|
| 23214112 | `23214112/replication-report_psych-science-v2-WORD.docx` | 336978 | `0f7b29495698098fe68634122c27ff67` |
| 23214112 | `23214112/replication-report_psych-science-v2-LATEX.zip` | 176580 | `a2745ea5ac3e38538abcc8f0c835a193` |
| 23226406 | `23226406/replication-report_general-WORD.docx` | 523962 | `87d35c722ecb6337c00c7b8db8d97f72` |
| 23226406 | `23226406/replication-report_general-LATEX.zip` | 175102 | `67ba8c58d6c6c982a23e6c554d393304` |
| 23597737 | `23597737/commentary_forensic-report-WORD.docx` | 225432 | `8d42a6be5c412d786e2659575c7e6f48` |
| 23597737 | `23597737/commentary_forensic-report-LATEX.zip` | 253874 | `56e77a7e808b1a5f2aa187c286c8ea3f` |

Check from this directory: `md5sum */*` and compare with the column above.

## Newer versions

Zenodo records are versioned. To look for one, read
`https://zenodo.org/api/records/<record>` and follow `links.latest`. Report a
newer version to the user; never switch to it silently, and add its files here
only in a change of their own.

## Cumulative use and execution scope

Use these templates from inventory onward under `../cumulative-report.md`,
compiling only available written sections in next-version reading order:
opening/inventory, reproduction, conditional robustness, Identification
discussion, and conclusion. When using the General or Phase 2 skeleton,
split its combined robustness/new-data heading if there is written new-data
content. Place the optional extension after Identification and before Conclusion.
Omit an empty section. Follow the explicit-reply and reporting conditions in
[`acquisition.md`](../acquisition.md). Identify still executes early without estimates;
cut indices name execution stages, not fixed final section numbers. Preserve
all historical cuts and freezes. Complete rewrites introduction/conclusion/disclosure.
Template-specific sections remain where applicable; the staged report order
follows the science. The General template's main-claim and coverage language
is not an assignment-specific Games execution whitelist. Resolve an explicit
I4R execution choice from authoritative assignment instructions/slides and the
named template with source/version and a target inventory before running it.
Missing assignment perimeter stays unresolved, never inferred from a pilot.
The existing assessment, selected-target, and printed-tolerance contracts remain.


## Owned Identification supplement

The author-requested R4 components in [`../report-components/`](../report-components/README.md)
add a report-body skeleton, six-status legend, illustrated reference appendix,
and separately dated after-checks note to whichever I4R template is selected.
They are owned additions, not new upstream templates or changes to these six
archived files, their checksums, or provenance. The authorization covers this
supplement; other format adaptations still follow `../cumulative-report.md`.
Keep all six assessment rows and the selected template's other requirements.
The component README gives the pinned offline LuaLaTeX/Biber build and manual
Word transfer route, with Word rendering explicitly untested.
