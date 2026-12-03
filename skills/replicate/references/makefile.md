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
take hours or need a licence. A failing target makes `make` exit non-zero
whatever the recipe returned, so the outcome is carried by the last line the
target prints: `CANNOT RUN:` with the missing piece (`make fetch`, the
command it tried) when inputs are absent from `data/` or the software is not
installed, `MISMATCH:` with the differing keys otherwise. "Could not look"
never reads as either a pass or a finding.

## Check targets

Name each target by its check ID, writing `:` as `-` (portable make has no
colon in a target name) and lowercasing the rest; the comparator receives
the ID as recorded and matches it exactly, case included.

- **Rerun.** One target per comparison group of `out/reproduce.csv`: the
  source prefix and table or figure ID of the coverage map, such as `cra:t2`
  (rows `cra:t2.col3.treat`, …) as target `cra-t2`; a dotted table ID
  (`cra:t2.1`) stays whole. A row belongs to the longest group ID that
  prefixes its `outcome_key` at a `.`, so `cra:t2.1.col1` goes to `cra:t2.1`,
  not `cra:t2`. CRA and CRR groups stay separate targets. Only groups inside the execution perimeter actually
  run get one.
- **Challenge.** One target per approved check ID of the plan, covering
  every `out/robustness.csv` row whose `spec` is that ID, alone or followed
  by a character that is neither a letter nor a digit and then its cell or
  draw suffix: `RB-1_d07` belongs to `RB-1`, `RB-10` does not.
- **Data forensics.** A checker under `reproduce/` that writes value-free
  count rows to a tracked file gets one target per check family it covers;
  counts compare exactly. A checker that only prints counts gets none, and
  stays a listed gap (§ Gaps). Its rows are never a comparison status
  ([data-forensics.md](data-forensics.md) § Reporting).

A check target:

1. reads only `data/` and the folder's own scripts, never a harness path,
   an audit working file, or a network source (fetching is `fetch`'s job);
   its first recipe line checks that those inputs exist and its commands
   are installed, and prints `CANNOT RUN:` otherwise;
2. deletes its previous scratch rows, then reruns the producing script with the paper's own software (Stata, R,
   Python), seeds and draw counts as recorded, with its output pointed (an
   argument or variable) at a git-ignored scratch path under `data/` (for
   example `data/check/`), so it never rewrites a tracked file. A challenge
   check's own script writes its private rows there; the target never stands
   in for the stage's coordinator. Scratch rows are checker outputs:
   `fetch.sh` neither hashes nor expects them;
3. compares those rows with the committed ones through a small comparator
   script in the folder, in a language the folder already uses: the same set
   of `outcome_key`/`spec` rows, and the same `status` for each, recomputed
   against `original_value` under the existing tolerance (half a unit of the
   last printed digit with its boundary rule, or the plan's tolerance for a
   robustness statistic without a printed counterpart;
   [assessment.md](assessment.md#comparison-csvs-outreproducecsv-and-outrobustnesscsv));
4. fails with `MISMATCH:` on any missing, extra, or changed row, and, once
   the first line found its inputs, on an empty recomputed set: a check
   never passes on zero rows. Stata's batch
   mode can exit 0 after an error, so the comparator, not the script's exit
   status, decides whether rows were produced.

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

On Windows, `README.md` notes where make comes from: Rtools ships it, and
Git Bash needs it added. A teammate without it runs the commands the targets
list, so this is not a blocker.

```make
.POSIX:
STATA_BIN = stata-mp
STATA = $(STATA_BIN) -b do
PYTHON = python3
CHECK = data/check

help:
	@echo 'make fetch    get inputs into data/ and check their hashes'
	@echo 'make all      run every check below'
	@echo 'make cra-t2   Table 2 from analysis data (about 20 min)'
	@echo 'make rb-01    robustness RB-01, clustering by district'

fetch:
	sh fetch.sh

all: cra-t2 rb-01

cra-t2:
	@sh reproduce/need.sh data/analysis.dta $(STATA_BIN) $(PYTHON)
	rm -f $(CHECK)/cra-t2.csv
	$(STATA) reproduce/t2.do $(CHECK)/cra-t2.csv
	$(PYTHON) reproduce/compare.py cra:t2 $(CHECK)/cra-t2.csv out/reproduce.csv

rb-01:
	@sh reproduce/need.sh data/analysis.dta $(STATA_BIN) $(PYTHON)
	rm -f $(CHECK)/rb-01.csv
	$(STATA) robustness/rb01.do $(CHECK)/rb-01.csv
	$(PYTHON) reproduce/compare.py RB-01 $(CHECK)/rb-01.csv out/robustness.csv
```

`reproduce/need.sh` takes paths (any argument with a `/`) and commands:

```sh
for x in "$@"; do
  case $x in
    */*) [ -e "$x" ] || { echo "CANNOT RUN: $x missing, run make fetch"; exit 2; } ;;
    *) command -v "$x" >/dev/null 2>&1 || { echo "CANNOT RUN: $x not installed"; exit 2; } ;;
  esac
done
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
