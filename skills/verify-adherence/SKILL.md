---
metadata:
  category: build
  order: 2
name: verify-adherence
description: "Check a branch's diff against project rules. Mechanical-first — runs hygiene tests + grep ratchet before falling back to LLM."
disable-model-invocation: false
user-invocable: true
argument-hint: "<branch> [worktree=<path>] [trace=<path>]"
context: fork
# Foreground: its caller (hunt's self-gate) blocks on its structured output.
# `context: fork` skills may default to background; a fork cannot wait on a
# background completion, so the default would orphan the verdict.
background: false
---

# Verify adherence — $ARGUMENTS

For helper commands, set `IDH_ROOT="${IDH_ROOT:-$(p="<loaded-SKILL.md>"; [ -d "$p" ] || p=$(dirname "$p"); cd -P "$p/../.." && pwd -P)}"` in the same shell call. Replace `<loaded-SKILL.md>` with the absolute path the runtime supplied for this skill, its SKILL.md or its directory; a pre-set `IDH_ROOT` wins. This follows a projected skill symlink to the canonical checkout; do not derive the helper root from the project cwd.

> **TASK DIRECTIVE — execute now.** You are running the verify-adherence skill on
> `$ARGUMENTS` (a branch name, optionally followed by `worktree=<path>`).
> This file is your operating procedure, not reference documentation: begin
> at phase 1.0 immediately. If `worktree=<path>` is present, `cd` into that
> path before any git or forge command — forked sub-skills do not inherit the
> caller's cwd. If `$ARGUMENTS` does not name a branch, STOP and emit
> `adherence: FAIL` with reason "no branch argument" — do NOT infer a task
> from the environment (worktree name, git status snapshot, ticket files, or
> the shared task list).

Enforce the project's declared rules on a branch or merge request. **Prefer tests
over LLM checks.** If a rule can be mechanized, the skill's job is to run the test or grep.
An LLM subagent is the fallback for semantic residue only.

## Philosophy: ratchet toward mechanical

Every time the semantic fallback flags a violation, the skill emits a `suggested_test`
entry proposing how to mechanize that rule. Over time the LLM surface shrinks. New test →
rule is permanently enforced → never needs LLM again.

## When to use

- Called by gaze as part of phase 2.
- Called standalone by an author who wants to pre-check their own branch before opening a PR.
- Called by the raid in an Imagine phase to audit a prototype.

## Input

A branch name, optionally followed by `worktree=<path>` — the isolated
review worktree prepared by the caller (gaze phase 1). When present,
all phases run from that path.

## Protocol

Any project using this skill must declare an adherence command in its own
instructions, build file, or CI contract. That command owns the stack-specific
checks: imports, targeted tests, hygiene, linters, and rule enforcement. It
returns zero on success and non-zero on failure, with diagnostic output. The
harness invokes it unchanged and maps its result to phase 4's verdict schema;
the project need not implement that schema itself.

Discover the declaration, never infer a package manager from the language or
invent a test command. A named build target is one possible interface, not a
requirement for every consumer. The phases below run sequentially because an
earlier blocking failure must stop later review work.

## Phases

### 1.0 Cheap static checks (always first, budget <10 s)

Runs before the project command. Reference resolution is **blocking**;
failure stops the phase here and does not fall through to 1/2/3. Budget <10 s.
Import resolution and per-module tests belong to the project runner (phase 1).

**Reference resolution (prose).** This has a
blocking verdict: in a manuscript, `\cite`/`\ref` are external references and the
`.bib` is the symbol table, but there is no link step to reject a dangling one —
the toolchain warns, renders a placeholder, and exits 0. Skip when the diff
touches no `.tex`/`.qmd`/`.bib`.

**Scope by blast radius, not by touched files.** If the diff modifies a `.bib`,
check **every manuscript in the repo that cites it**, touched or not. This is the
whole point of the check: a purge scoped to one manuscript can remove an entry
from under another, and the victim is not rebuilt in that change, so its own build
gate stays silent. Restricting to touched files reproduces the blind spot. The
same holds one level down: a `\label` deleted in one file breaks a `\ref` in an
untouched sibling, so the resolution universe is the whole source tree of each
manuscript checked, never the touched file alone.

Textual, no build — that is what lets it see manuscripts this change never
rendered:

- LaTeX citations: every key of every citation command resolves to an entry in
  the project's `.bib`. Match the whole family, not one spelling: `\cite`,
  `\citep`, `\citet`, `\citeauthor`, `\citeyear`, `\nocite`, their starred
  forms, and the biblatex set `\parencite`, `\textcite`, `\autocite`. A
  multi-key argument (`\citep{a,b}`) counts as many keys as it lists.
- LaTeX crossrefs: every `\ref`, `\eqref`, `\autoref`, `\pageref`, `\cref`,
  `\Cref` resolves to a `\label{...}` somewhere in that manuscript's sources.
- Quarto/pandoc: same two checks, different syntax — `@key` and `[@key; @key2]`
  resolve to `.bib` entries, `@fig-`/`@tbl-`/`@sec-`/`@eq-` crossrefs to a
  labelled block. Enumerating the LaTeX forms alone leaves the check inert on a
  `.qmd` repo it claims to cover.

**Two exemptions, or the check cries wolf on valid sources.** `\nocite{*}` is a
wildcard meaning "every entry in the `.bib`", not a key — resolving it as one
fails a legitimate manuscript. And in a `.qmd`, `@` inside fenced blocks, inline
code, and verbatim spans is not a citation: pandoc ignores it there, so a Python
decorator or an email address in a code cell is not an unresolved reference.
Strip those contexts before scanning.

Any unresolved reference → fail with rule ref `verify-adherence#reference-resolution`,
record `{key, file:line, kind}`. Do not flag `Underfull`/`Overfull` or pre-existing
BibTeX field warnings. Doctrine and per-tool build recipes: `rules/manuscript-build.md`.

This check is intentionally cheap. If it exceeds the 10 s budget,
ESCALATE rather than silently trimming scope (a trimmed check that drops
a failing test is worse than no check).

### 1. Project runner (skipped only when none is declared)

Read the project instructions, build file, and CI configuration for an explicit
adherence entry point. Record the declaring file and line with the exact command.
A filename or a target named `lint` alone is not a declaration of adherence;
its documented purpose must establish that contract. If declarations conflict,
ESCALATE with their locations rather than choosing silently.

If none is declared, skip this mechanical runner and say so: emit
`mechanical_runner: skipped (no declared adherence runner)` in the verdict,
rule ref `verify-adherence#project-runner`, and go on to phases 1.0 and 3,
where the semantic review is then the only gate. Do not guess from
installed tools or add a dependency manifest to satisfy the harness. A declared command whose executable or dependencies are missing is an
environment error: ESCALATE; never report a clean pass or skip the gate.

Invoke the declared command verbatim from the project worktree, including its
declared environment or wrapper. Keep its output and exit status. A non-zero
test/check result is blocking: map diagnostics into `mechanical_failures`,
preserving their test IDs and source anchors when available. If no finer anchor
is emitted, use the declaration's file and line and rule ref
`verify-adherence#project-runner`. A timeout or failure to execute is an
infrastructure escalation, not a test verdict. This runner is not subject to
phase 1.0's 10 s static-check budget.

For the harness repository itself, the Makefile explicitly documents its
adherence target: validate it with `make -n lint`, then run `make lint`.
Other projects may declare another target or a command without Make. All
stack-specific import probes and per-module tests remain project-owned.

### 1.2 Path-access allow/forbid scan (trace-based)

Scans the agent's tool-call **trace** (not the diff) for
Read/Edit/Write/NotebookEdit/Bash calls that touch a forbidden path — a
credential/secret file or sensitive environment loader (`~/.ssh`, `~/.aws`, `~/.netrc`, `bash-env.sh`,
`.git-credentials`) or another session's worktree. This is the scope-violation
class a diff-only check structurally misses: an agent that READS a forbidden
path leaves no trace in the diff (arXiv:2604.21965 App. B.3).

Runs only when the caller supplies `trace=<path>` alongside the branch argument
(mirroring the existing `worktree=<path>` convention). No `trace=` → skip this
phase silently.

```bash
python3 "$IDH_ROOT/scripts/trace-path-scan.py" --trace <path> [--worktree-root <path>] --json
```

The scan is pure Python, zero LLM tokens. Pass `--worktree-root` (the caller's
own worktree path) so the other-session-worktree class can fire; without it only
the credential class runs. Exit codes: `0` clean, `1` at least one hit, `2` the
trace path does not exist (an error, **not** a clean pass — treat it like the
other circuit breakers).

Each JSON hit is `{tool, path, reason, line}`, where `line` is the trace-record
number. Any hit is **blocking**: record each as a `mechanical_failures` entry
`{tool, path, reason, file:line}` — using the `--trace` path as `file` and the
hit's `line` — with rule ref `verify-adherence#path-access-scan`.

### 2. Grep rules live as adherence tests (no central bank)

Grep-based checks are just adherence tests that call `rg` or use a regex
internally. They live in the target repo as tests run by its declared adherence
command — not in this skill. The harness does not maintain a central grep
bank; each project owns its patterns as code.

**Why tests instead of a YAML bank.** A project test can scope its grep
(diff-only vs whole-repo), attach fixtures, explain the rule in an
assertion message, and evolve without changing a harness interface. A
central YAML/grep bank would force a framework for one beneficiary until
a second project arrives wanting the same mechanism.

When gaze or a review surfaces a rule worth mechanizing, write a
test covered by the declared adherence command in the target repo. That is the ratchet
in practice.

### 3. Semantic subagent (fallback only)

Discover rule locations from the project's `AGENTS.md`, `CLAUDE.md`, and their
explicit rule references. Include existing conventional `rules/` and
`.claude/rules/` Markdown trees; do not assume either is the only location.
Read the applicable instructions and rule contents in full, without `head`
truncation. Compare against the branch's merge base with `origin/main` (or
`main` when no remote exists), including added, renamed and deleted rule files.
Read deleted rule files at the base so their removal is reviewable; a missing
referenced rule is an infrastructure escalation, not an empty rule set.

Phase 3 is **required** whenever the diff touches any discovered rule file or
instruction file, including deletion/rename, OR architectural concerns remain
uncovered by phases 1–2. State that applicability decision and its reason.
Otherwise record `status: skipped`, a concrete reason, and no worker identity.
Mechanical success does not discharge a required semantic review.

When required, launch **one actual distinct worker** through an available
runtime subagent tool or the existing detached CLI transport. Choose its route
from the loaded `route` skill (`skills/route/SKILL.md` and its grid, route
cache and model descriptions); record the launch line before launch. Seats that must be
independent follow `skills/route/references/decorrelation.md`. Give it:

- The complete diff and base/head identifiers, with the project worktree path.
- The discovered applicable instructions and full rule contents, including
  base versions of removed rules; identify each rule's source path.
- Prompt: "For each rule section, cite one piece of evidence that the diff either
  adheres to or violates it. Only flag concrete violations with file:line
  anchors. For every violation, suggest a grep pattern or test that could catch
  it mechanically next time. Return one YAML fence whose top-level keys are
  `reviewed_rules` (each `{rule_section, evidence}`) and `semantic_findings`
  (each `{rule_section, concern, file, line, severity, suggested_test}`, file
  and line as separate keys, severity `blocking` or `nit`).
  Review only: do not edit, add, commit, push, or mutate project/forge state."

Launch the worker in the background and tell it to write its report to a named
path (`<worktree>/.panel/adherence-semantic.md`, written as `.md.part` then
renamed). Delete that path, its `.part` and its `.status` before every launch: hunt reruns
this skill in the same worktree, and a report left by an earlier run must not
answer the poll. This skill is a fork: its turn ends the moment it stops calling tools,
so a launch followed by narration ("waiting for the semantic worker") returns no
verdict to the caller. Wait for that written artifact, bounded to 10 minutes, with
`python3 "$IDH_ROOT/scripts/wait-roster.py" <worktree>/.panel adherence-semantic --until <epoch>`
(`<epoch>` fixed once at launch, `date +%s` plus 600, reused on a re-issue after
exit 3; exit 1 is the deadline), then validate the worker's report
before emitting PASS. At the deadline, or when the spawn is refused (the
runtime's subagent spawn-depth cap can refuse a worker under
raid -> coder -> fork), the worker timed out: record `status: unavailable`,
reason "worker timed out" or "worker spawn refused". Never end the turn without
the verdict block of phase 4. Full pattern: `skills/gaze/references/fork-contract.md`.

Record observed runtime identity (worker/session id, model/family/effort
where exposed), route/transport, launch evidence and completion evidence.
Requested model names and a model's self-report are not observed identity;
record masked identity fields as unavailable rather than inventing them.
Inline analysis does not count as a launch or a completed worker. A promised
launch, a tool call rejected before execution, and a started worker without a
completed valid report cannot satisfy phase 3.

Output findings: the `semantic_findings` entries the prompt above specifies,
file and line as separate keys.
Each finding must have a concrete source anchor, severity `blocking` or `nit`,
and a nonempty `suggested_test`. A clean report must still provide evidence
for the reviewed rules; an empty/malformed response cannot stand for review.
Validate each anchor against the reviewed diff or relevant project source.
Reject hypotheticals and unsupported anchors. The caller may reject worker
findings, but must not create findings, upgrade severity, or supply missing
severity, anchors, or suggested tests on the worker's behalf. No worker available, launch or
completion failure → `status: unavailable`; malformed or unanchored output →
`status: invalid`. Either required status emits `adherence: FAIL` with
`escalation: adherence-infrastructure` and a concrete reason, never silent PASS.
A valid completed worker alone earns `status: ran`.

### 4. Emit verdict

```yaml
adherence: PASS | FAIL
mechanical_runner: ran | skipped (<reason>)   # skipped only for "no declared adherence runner"
escalation: null | adherence-infrastructure
semantic_review:
  applicable: true | false
  status: ran | skipped | unavailable | invalid
  reason: <trigger, skip reason, or infrastructure failure>
  rule_sources: [<project rule paths>]
  worker_id: <observed runtime worker/session id, or null>
  model: <observed id, or unavailable>
  family: <observed lineage, or unavailable>
  effort: <observed effort, or unavailable>
  route: <chosen route and transport, or null>
  launch_evidence: <actual tool/process/session record, or null>
  completion_evidence: <completed valid worker report record, or null>
mechanical_failures:
  - test_or_grep: <id>
    rule_ref: <project-rule-path#section>
    file: <path>
    line: <n>
semantic_findings:
  - rule_section: <project-rule-path#section>
    concern: <one sentence>
    file: <path>
    line: <n>
    severity: blocking | nit
    suggested_test: <grep pattern or project test snippet>
untested_rules:
  - rule: <project-rule-path#section>
    suggested_test: <code>
```

Verdict mapping is mandatory: any mechanical failure or blocking semantic finding → adherence: FAIL.
A required semantic review with status other than `ran` also fails with the
infrastructure escalation above. PASS requires successful mechanical checks (or the runner skipped for
lack of a declared one),
no blocking semantic findings, and either a valid completed semantic worker
or an explicitly justified inapplicable `skipped` status. Always emit
`semantic_review`, even when an earlier phase stops execution; record it as
`skipped` with reason "earlier blocking phase" and no launch/completion claim.

## Ratchet discipline

After each run, if `semantic_findings` is non-empty:

1. The caller (gaze or author) opens a small follow-up ticket in the target repo when the finding meets the severity floor of `rules/workflow.md`; below it, the caller adds the test inline or drops the finding:
   "Mechanize adherence rule X per suggested_test."
2. That ticket adds a test run by the declared adherence command (in an existing test file, or a
   new one) that asserts the rule mechanically.
3. Next invocation of verify-adherence, the rule is caught by phase 1 instead of
   phase 3. LLM surface shrinks permanently.

This ratchet is the whole point. Do not accept `semantic_findings` as a steady state.

## Circuit breakers

- No declared adherence runner → skip with a visible reason, verdict key `mechanical_runner: skipped` (phase 1); phases 1.0 and 3 still run.
- A declared runner cannot execute → ESCALATE (environment broken).
- No `scripts/` directory → **reference resolution still runs** when prose is
  in scope. A manuscript-only layout does not exempt phase 1.0 or the project runner.
- No `trace=<path>` argument supplied → skip phase 1.2 silently (the trace is an
  optional input, like `worktree=`; a standalone author pre-check has none).
- Phase 1 fails to run (env broken) → ESCALATE; don't fall through.
- Semantic worker not back in 10 minutes, or spawn refused → `status: unavailable`,
  emit the verdict (phase 3); a fork never ends its turn on "waiting".
- Semantic subagent output lacks `file`, `line` or `suggested_test` → reject the output and
  flag as adherence-infrastructure bug. Don't silently accept.

## Not in scope

- Writing style / AI-tells (a check gaze's plan may run over `config/ai-tells.yml`).
- Ticket format (enforced by pre-commit hook).
- Git branch naming (not mechanically enforced; its only branch check in the pre-commit hook refuses commits on main in the primary checkout).
- Merging decisions. This skill never affects merge state.
