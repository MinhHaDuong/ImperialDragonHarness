# Identification report components

Owned supplement to the selected Institute for Replication (I4R) template,
not a replacement template. The six upstream archives in `../templates/` and
their provenance remain unchanged. This supplement is explicitly authorized;
other format adaptations retain `../cumulative-report.md`'s confirmation rule.
All six assessment rows remain governed by `../assessment.md`.

## Integrate into a report

Copy `identification-body.tex`, `threat-legend.tex`,
`causal-risks-appendix.tex`, and `after-checks.tex` into the report source
directory. Add `\usepackage{longtable,placeins,tikz}` and
`\usetikzlibrary{arrows.meta,positioning}` to the chosen template's preamble.
Input `identification-body.tex` after the available reproduction and
conditional robustness sections. It supplies the Identification heading and
keeps the claim-specific graph before its discussion. Input the reference
appendix in the template's appendix area (call `\appendix` once). The components are order-independent: identify
still executes early, before empirical reruns, and a partial report includes
only available written sections sorted in final reading order. Do not insert
empty reproduction/robustness chapters into an identify-only cut.
When later evidence exists, input the separately dated `after-checks.tex` as
the final subsection of Identification. Keep the original identify record and
freeze intact. Archive its source and hash before adding later evidence. Replace every bracketed
instruction with sourced report prose; these files assert no assessment.

The body starts with the exact claim and sourced DAG, uses the heading
“How the causal claim could be wrong,” and places the weakness paragraph
before appraisal tables. Eleven plain risks and the six-status legend precede
what the available checks found. Apply `../identification-review.md` to actual
sources, count conversions, and the canonical qualitative judgment scale.
The body includes an effect verdict and a separate mechanism appraisal
(*not claimed* if the paper makes no mechanism claim). For IV and
shift-share designs, list exclusion paths with their evidence disposition
alongside the separate threat status. The
[exposed worked example](../berkes-gaetani-identification-example.md) shows
how to write those entries. Apply the skill's exposure check before reading
it.

The appendix's examples and graph arrows are hypothetical assumptions, never
empirical findings, automatic applicability, or authorization for estimates.
Each actual DAG needs its own source map, including absent-arrow assumptions
and author, critic, or reviewer provenance. The pre-treatment conditioning and
mediator distinctions were checked against Cinelli, Forney, and Pearl (2022),
*A crash course in good and bad controls*, “Preliminaries and basic
terminology” and “Illustrative examples” ([author manuscript](https://carloscinelli.com/files/Cinelli%20et%20al%20%282020%29%20-%20A%20Crash%20Course%20in%20Good%20and%20Bad%20Controls.pdf),
inspected 2026-11-30). These graph structures do not certify the example's
scientific links, estimator specification, or any paper's identification.

## Word route

Keep the chosen archived Word file untouched and work on a report copy.
Manually transfer the heading, weakness-paragraph instructions, eleven plain
risks, six legend entries, and after-checks columns. Include the effect
verdict and a separate mechanism appraisal (*not claimed* if applicable).
For IV and shift-share designs, transfer each exclusion path and its
evidence disposition. Recreate captioned tables in Word and compare every status and meaning against `threat-legend.tex`.
Retain the same identify freeze and source/check IDs. For diagrams, compile
the LaTeX appendix, export the relevant PDF page or crop each graph to a PNG
(for example, `pdftoppm -f PAGE -l PAGE -r 200 -png fixture.pdf graph`), and insert
it with its caption, plain graph explanation, and alternative text. Inspect
arrowheads, node labels, double borders, and dashed nodes after import.
This is a manual transfer route; no Word binary is added and Word rendering
has not been tested. A Word-only environment without diagram-export tools
records that blocker rather than claiming a rendered graph.

## Offline build fixture

`fixture-body.tex` and `fixture-references.bib` are synthetic build inputs,
not a paper report. The command below takes the actual archived General
preamble (LuaLaTeX, Unicode math, tagging, APA/Biber, and other declared
packages), adds only this supplement's packages, then inputs the fixture.
For a selected template with additional dependencies, inspect its own README
and preamble and verify them too; a successful General fixture is not a test
of every template or a Word rendering test. The archived six-row assessment
and its derivation are untouched; the fixture tests only the add-on.

The existing local image is pinned by ID, not a floating tag:
`sha256:d7a903aeecb727f24e5a5dfb5e13c58282ae403bf7c9b9ad39e3a93f39544bfe`
(`docker.io/texlive/texlive:TL2025-historic`). Use `--pull=never --network=none`;
no download or package installation is part of this route. Missing Podman,
image, compiler, Biber, TikZ, tagging, fonts, or APA dependencies is a build
blocker, recorded honestly. Do not substitute Tectonic and claim this route
was tested. From the project root:

```bash
BUILD_ROOT="$(git rev-parse --show-toplevel)/.tmp/report-components"
mkdir -p "$BUILD_ROOT"
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile
root = Path('skills/replicate/references')
out = Path('.tmp/report-components')
with ZipFile(root / 'templates/23226406/replication-report_general-LATEX.zip') as archive:
    preamble = archive.read('main.tex').decode().split(r'\begin{document}', 1)[0]
preamble += '\n\\usepackage{longtable,placeins,tikz}\n\\usetikzlibrary{arrows.meta,positioning}\n'
preamble += '\\showinstructionsfalse\n\\renewcommand{\\thetable}{R\\arabic{table}}\n'
(out / 'fixture.tex').write_text(preamble + '\\begin{document}\n\\input{fixture-body.tex}\n\\end{document}\n')
for path in (root / 'report-components').glob('*.tex'):
    (out / path.name).write_bytes(path.read_bytes())
(out / 'references.bib').write_bytes((root / 'report-components/fixture-references.bib').read_bytes())
PY
podman run --rm --pull=never --network=none \
  -v "$BUILD_ROOT:/work:rw" -w /work \
  sha256:d7a903aeecb727f24e5a5dfb5e13c58282ae403bf7c9b9ad39e3a93f39544bfe \
  sh -ec 'lualatex -interaction=nonstopmode -halt-on-error fixture.tex > pass1.log;
          biber fixture > biber-build.log;
          lualatex -interaction=nonstopmode -halt-on-error fixture.tex > pass2.log;
          lualatex -interaction=nonstopmode -halt-on-error fixture.tex > pass3.log;
          lualatex -interaction=nonstopmode -halt-on-error fixture.tex > pass4.log'
```

Read the final `.log` for undefined citations/references, Biber failures, and
any overfull boxes; inspect the PDF itself for graph meaning, labels,
arrowheads, conditioning, and clipping. Record the command, actual tool/image
versions, observed warnings/blockers, PDF SHA-256, and visual inspection result
in the ticket or report README. This is a build and prose/math review, not a
word-string test. Build outputs belong in `.tmp/`; the source fixture and
verification facts remain tracked here or in the ticket.

## Stage cuts and disclosure

For every completed stage, including consecutive stages and scope/approval
stops, retain a separate compiled cut and record stage, version, source and
evidence-base commits, build status, environment, and actual artifact hash.
An example path pattern is `report/cuts/<stage>/<version>/report.pdf`; the
project's existing manifest or README holds the record. A failed build has a
blocker/log and no successful artifact hash. Keep its last successful cut
labelled with the stage that actually built, rather than promoting it.

AI Disclosure names the evidence-base commit and verified subsequent
report-only ancestry through an already-existing source commit. Its own
containing commit cannot be embedded in its source. Record that commit after
creation in the external stage/build record. Inspect execution records as
well as changed paths before asserting that later work ran no new estimates;
missing execution provenance remains a stated gap. Follow `../report-style.md`
for observed versus requested identity, work-share denominators, and source
boundaries.


## Original fixture verification, before the reading-order change

On 2026-11-30 the exact offline command above completed using image ID
`d7a903aeecb727f24e5a5dfb5e13c58282ae403bf7c9b9ad39e3a93f39544bfe`,
LuaHBTeX 1.22.0 (TeX Live 2025), and Biber 2.21. The final log had no undefined
citations/references, overfull boxes, or warnings; the bibliography resolved.
An earlier pass exposed a long after-checks table heading and pending label
stabilization; the heading was split at spaces and the fourth pass cleared
the warning. This records a real correction, not a green claim based solely
on the compiler's exit code.

The ten-page synthetic PDF SHA-256 was
`34494cc2d9167f7219bc78aabf9137fbf5ad48924570910950730c473845b4d9`.
Pages containing all eleven risk diagrams were rendered and inspected: arrow
directions and captions matched their stated assumptions; conditioned nodes
had double borders, unobserved nodes dashed borders, and no clipping was
observed. The M-bias graph was also inspected at higher resolution. Risk 9
showed separate bundle and instrument-exclusion graphs; risk 11 showed separate
spillover and sorting graphs. The fixture's PDF metadata identifies it as
synthetic. Output and logs were in the executing worktree's
`.tmp/report-components/`; this source and these verification facts survive
scratch cleanup. Word rendering and other template-specific preambles were
not tested.

Each of the six upstream `.zip`/`.docx` files was extracted from base
`be4b6c3059264879f9433dbf9e1032f0977db97a` with `git show` and compared to the
working file using actual `cmp`: all six were byte-identical. The existing
checksum/provenance table in `../templates/INDEX.md` was retained, with the
owned supplement documented separately.


## Available-stage fixture cuts

The fixture uses execution-stage index `\fixturestage` (default 5) solely to
select available written sections. It never treats that index as a fixed final
section number. Inventory has the opening only; identify adds the early
source-based discussion; rerun inserts reproduction before it; challenge
inserts conditional robustness before it and adds an illustrative separate
after-checks note; complete adds the conclusion. No unavailable chapter is
inserted to reserve a number. The appendix is available from identify onward.
These are hypothetical written sections, not evidence of scientific runs.

After preparing `.tmp/report-components/` with the command above, create one
wrapper per available-stage cut. Each wrapper contains
`\def\fixturestage{N}\input{fixture.tex}`, with N from 1 to 5 for inventory,
identify, rerun, challenge, and complete respectively. Compile each wrapper
with LuaLaTeX, run Biber on that wrapper's job name, then repeat LuaLaTeX three
times using the same pinned offline image. Keep all five PDFs, logs, and actual
hashes beside their stage/version/build-status records. Inspect extracted
headings and the PDFs for available-section order, missing references,
overflow, and preserved diagram meaning. This is manual product verification,
not a wording test or a new report framework.

The reading order changes the next report version only. Execution stages, mandatory
per-stage compilation/coherence, dated pre-output objections, the identify
freeze, separate append-only later evidence, and existing frozen batches stay
intact. Conditional robustness retains causal identification assumptions;
statistical alternatives and the required fair outside-statistical-frame check
remain possible. A separate alternative identification strategy requires its
own approved plan before computation. Sensitivity is evidence of dependence
on assumptions rather than a newly identified effect.


The Identification discussion retains targeted primary-study spot checks:
inspect the actual claim, context, and limits before saying a study supports
a causal link. Association alone is not causal evidence or universal support.
A saturated literature/state-of-the-art review of the causal model and ontology
is an optional additional report section only on explicit request, not a
default identify requirement, stage, or blocker.

## Optional new-data section

In a working report, insert written extension content after Identification
(including its later-checks subsection) and before Conclusion. A requested
account of a pending proposal is labelled *proposed, not executed*. Keep
revision sensitivity for unchanged observations and period in the sensitivity
discussion. See [acquisition](../acquisition.md) for feasibility and authority.

For a synthetic complete-cut rendering, leave `\fixtureextension` undefined
to exercise the default without an extension. To exercise the proposed-only
case, prefix `\input{fixture.tex}` in a separate wrapper with:

```tex
\def\fixtureextension{Proposed, not executed. The synthetic proposal would
compare two additional cohorts. It awaits an explicit author reply.}
```

For the executed layout, use a third wrapper with illustrative written content:

```tex
\def\fixtureextension{Synthetic example of an executed extension. The
hypothetical comparison covers two later cohorts under a versioned approval.
Changed coverage limits comparison with the original period.}
```

Compile each wrapper using the General fixture route above. These examples
exercise the layout only.
