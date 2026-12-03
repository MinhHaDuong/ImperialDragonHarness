# Makefile: one entry point per check

A replication folder's `Makefile` lets a teammate re-check one finding, or
all of them, from the deposit alone. It is the folder's entry point:
`README.md` names `make` and points to `make help`. It is written for the
folder, never generated from or calling this harness.

## Targets

| Target | Does |
|---|---|
| `help` | the default (first) target: lists every target, one line each, with the check it re-checks and a rough run time when a run is long |
| `fetch` | runs `fetch.sh`, with any argument `README.md` documents for supplied inputs |
| `all` | runs every check target below; it does not fetch |
| one per check | re-checks one finding (§ Check targets) |

A bare `make` therefore prints the list and runs nothing: a full rerun can
take hours or need a licence. A check target that cannot run, because its
inputs are absent from `data/` or its software is not installed, exits with
status 2 and names the missing piece (`make fetch`, the command it tried);
status 1 is kept for a mismatch, so "could not look" never reads as either
a pass or a finding.

## Check targets

Name each target by its check ID; make forbids `:` in a target name, so
write it as `-`, and lowercase the rest.

- **Rerun.** One target per comparison group of `out/reproduce.csv`: the
  `outcome_key` up to its first `.`, such as `cra:t2` (rows
  `cra:t2.col3.treat`, …) as target `cra-t2`. CRA and CRR groups stay
  separate targets. Only groups inside the execution perimeter actually
  run get one.
- **Challenge.** One target per approved check ID of the plan, covering
  every `out/robustness.csv` row whose `spec` carries that ID (all its cells
  or draws).
- **Data forensics.** A checker under `reproduce/` that writes value-free
  count rows to a tracked file gets one target per check family it covers;
  counts compare exactly. A checker that only prints counts gets none, and
  stays a listed gap (§ Gaps). Its rows are never a comparison status
  ([data-forensics.md](data-forensics.md) § Reporting).

A check target:

1. reads only `data/` and the folder's own scripts, never a harness path,
   an audit working file, or a network source (fetching is `fetch`'s job);
2. reruns the producing script with the paper's own software (Stata, R,
   Python), seeds and draw counts as recorded, writing its rows to a
   git-ignored scratch path under `data/` (for example `data/check/`), so it
   never rewrites a tracked file;
3. compares those rows with the committed ones through a small comparator
   script in the folder, in a language the folder already uses: the same set
   of `outcome_key`/`spec` rows, and the same `status` for each, recomputed
   against `original_value` under the existing tolerance (half a unit of the
   last printed digit with its boundary rule, or the plan's tolerance for a
   robustness statistic without a printed counterpart;
   [assessment.md](assessment.md#comparison-csvs-outreproducecsv-and-outrobustnesscsv));
4. exits 1 on any missing, extra, or changed row, printing the
   differing keys, and on an empty recomputed set: a check never passes on
   zero rows.

The target re-checks the finding, not the paper: a committed `discrepancy`
that recurs passes, a committed `match` that no longer matches fails. Rows
recorded `missing_input` or `not_run` have nothing to recompute; the
comparator checks they are still recorded so, and the target says how many
it skipped. Random checks keep their seed and draw count in the script and
compare by status, like every row. A software or library version that
differs from the one in `manifest.json` `environment` is printed beside the
result; on its own it is not a finding.

`out/auxiliary.csv` and `out/assertions.csv` carry no comparison status, so
no target compares them and their absence from the Makefile is not a gap.

## Plain make, the paper's software

Write POSIX make: `.POSIX:` as the first line, tab-indented recipes, no
GNU-only functions. Put the interpreter commands in variables at the top
(`STATA = stata-mp -b do`, `R = Rscript`, `PYTHON = python3`) so a teammate
can override one on the command line. A target that needs licensed software
the machine lacks fails with the command it tried; it never substitutes a
port. A long target says so in `help`.

On Windows, `README.md` notes that make comes with Rtools or Git Bash; a
teammate without it runs the commands the targets list, so this is not a
blocker.

```make
.POSIX:
STATA = stata-mp -b do
PYTHON = python3

help:
	@echo 'make fetch    get inputs into data/ and check their hashes'
	@echo 'make all      run every check below'
	@echo 'make cra-t2   Table 2 from analysis data (about 20 min)'
	@echo 'make rb-01    robustness RB-01, clustering by district'

fetch:
	sh fetch.sh

all: cra-t2 rb-01

cra-t2:
	$(STATA) reproduce/t2.do
	$(PYTHON) reproduce/compare.py cra:t2 data/check/reproduce.csv out/reproduce.csv

rb-01:
	$(STATA) robustness/rb01.do
	$(PYTHON) reproduce/compare.py RB-01 data/check/robustness.csv out/robustness.csv
```

## When targets are added

`rerun` adds the group targets once `out/reproduce.csv` holds their rows;
`challenge` adds a check's target once its rows exist. Run each new target
once before committing it, and again whenever a later stage changes its
committed rows, and record the pass in `reproduce/README.md` or
`robustness/README.md`. Existing folders are not migrated: a folder gains a
`Makefile` when a stage next writes rows in it.

## Gaps

A check with rows but no target (a script that cannot be split, a checker
that only prints, a licence the replicator lacked to test it) is listed in
`README.md` with its reason and named in the report's Computational
Reproducibility section. A missing target is a visible gap, never a silent
omission; it changes no status, criterion, or tolerance.

`README.md` says what a pass means: the folder's committed rows recompute
from the deposit. It says nothing about whether the paper is right.
