#!/usr/bin/env python3
"""Validate fixed-line review attribution and capture it in project memory.

A reviewer with no served model carries model-state=not-observed and an optional
requested=<pin>. An explicit masking claim carries model-state=runtime-masked
and model-evidence=<anchor>.
"""

import argparse
import datetime
import json
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

import forge  # same directory: the script dir is on sys.path
import launch_line
import review_notes

LOG = logging.getLogger(__name__)
FACT = re.compile(r"^\s*(kind|pr|writer|reviewer|finding|defect-confirmed)\s*:")
# Per-PR block fields (ticket 1149). "not-stated" is the one spelling of an unstated effort
# or independence basis; effort for a native subagent is a requested value or not-stated,
# never an observation.
WRITER_STEPS = {"plan", "execute", "roar"}
REVIEWER_STEPS = {"review", "gate"}
INDEPENDENCE = {"same-family", "cross-family", "not-stated"}
STRICT_FIELDS = {"step", "effort", "route", "independence"}
TOKEN = re.compile(r"[^\s·=:]+")


class MissingBlock(ValueError):
    """The PR body carries no attribution block."""


def anchor(value):
    """Keep the literal join key; reject ambiguous or escaping paths."""
    match = re.fullmatch(r"([^:\\]+):([1-9][0-9]*)", value)
    if not match:
        raise ValueError(f"invalid repository-relative anchor: {value}")
    path = match[1]
    if path.startswith(("/", "~")) or any(part in {"", ".", ".."} for part in path.split("/")):
        raise ValueError(f"invalid repository-relative anchor: {value}")
    return value


def identity(value, writer=False, strict=False):
    fields = {}
    for field in value.split(" · "):
        key, sep, item = field.partition(": " if field.startswith("status:") else "=")
        if not sep or not item.strip() or key in fields:
            raise ValueError("invalid or repeated identity field")
        fields[key] = item
    required = {"runtime", "effort"} if writer else {"seat", "runtime", "status"}
    unobserved = not writer and fields.get("model-state") == "not-observed"
    masked = not unobserved and ("model-state" in fields or "model-evidence" in fields)
    optional = {"step", "effort", "route", "independence", "session"}
    if unobserved:
        required.add("model-state")
        optional.add("requested")
    elif masked:
        required |= {"model-state", "model-evidence"}
    else:
        required.add("model")
        optional.add("model-version")
    if not required <= fields.keys() or fields.keys() - required - optional:
        raise ValueError("missing or unexpected identity field")
    if strict and not STRICT_FIELDS <= fields.keys():
        raise ValueError("strict identity requires " + ", ".join(sorted(STRICT_FIELDS - fields.keys())))
    for key in ("effort", "route"):
        if key in fields and not TOKEN.fullmatch(fields[key]):
            raise ValueError(f"{key} must be one token (use not-stated for an unstated value)")
    if fields.get("independence", "not-stated") not in INDEPENDENCE:
        raise ValueError("independence must be same-family, cross-family or not-stated")
    if fields.get("session", "not-stated") != "not-stated" and not launch_line.SESSION_REF.fullmatch(fields["session"]):
        raise ValueError("session must be an opaque id or not-stated")
    if "step" in fields and fields["step"] not in (WRITER_STEPS if writer else REVIEWER_STEPS):
        raise ValueError("step not valid for a " + ("writer" if writer else "reviewer") + " line")
    if masked:
        if fields["model-state"] != "runtime-masked":
            raise ValueError("model-state must be runtime-masked")
        anchor(fields["model-evidence"])
    elif not unobserved:
        model = fields["model"]
        if not re.fullmatch(r"[^\s/<>]+/[^\s<>]+", model) or model.lower().endswith("/unknown"):
            raise ValueError("model must be the verbatim provider-qualified id, never a placeholder")
    if not writer and fields["status"] not in {"ran", "failed", "skipped"}:
        raise ValueError("reviewer status must be ran, failed or skipped")
    return fields


def parse_record(text, strict=False):
    """Parse only reserved fact lines; contextual prose is deliberately opaque."""
    record = {"reviewers": [], "defect_confirmed": [], "steps": []}
    current = None
    lines = text.splitlines()
    if not lines or lines[0] != "kind: review-attribution":
        raise ValueError("first line must be kind: review-attribution")
    for number, line in enumerate(lines, 1):
        fact = FACT.match(line)
        if not fact:
            continue
        try:
            field = fact[1]
            for required in ("kind", "pr", "writer"):
                if required not in record:
                    if field != required:
                        raise ValueError("fact order requires kind, pr, writer before reviewers")
                    break
            if line == "kind: review-attribution" and "kind" not in record:
                record["kind"] = "review-attribution"
            elif line.startswith("pr: ") and "pr" not in record:
                # a no-forge unit has no number: `pr: branch:<name>` (ticket 1307)
                match = re.fullmatch(r"pr: ([1-9][0-9]*|branch:[^\s·]+) · merged (\d{4}-\d{2}-\d{2}|pending) · project: (\S.*)", line)
                if not match or (match[2] == "pending" and not strict):
                    raise ValueError("invalid pr line")
                if match[2] != "pending":
                    datetime.date.fromisoformat(match[2])
                record.update(pr=int(match[1]) if match[1].isdigit() else match[1], merged=match[2], project=match[3])
            elif line.startswith("writer: "):
                writer = identity(line[8:], writer=True, strict=strict)
                step = writer.get("step")
                if record["steps"] and (step is None or any(w.get("step") in {None, step} for w in record["steps"])):
                    raise ValueError("repeated writer line needs a distinct step=")
                record["steps"].append(writer)
                if "writer" not in record or step == "execute":
                    record["writer"] = writer
                current = None
            elif line.startswith("reviewer: "):
                current = identity(line[10:], strict=strict)
                current["findings"] = []
                record["reviewers"].append(current)
            elif line.startswith("  finding: "):
                match = re.fullmatch(r"  finding: (verifiable|consider) · (.+) · adopted: (yes|no)", line)
                if not match or current is None or current["status"] != "ran":
                    raise ValueError("invalid finding or finding without a ran reviewer")
                key = anchor(match[2])
                if any(f["anchor"] == key for f in current["findings"]):
                    raise ValueError("duplicate finding within one reviewer attempt")
                current["findings"].append({"category": match[1], "anchor": key, "adopted": match[3] == "yes"})
            elif line.startswith("defect-confirmed: "):
                match = re.fullmatch(r"defect-confirmed: (.+) · source: post-merge-fix · pr: ([1-9][0-9]*)", line)
                if not match:
                    raise ValueError("invalid defect-confirmed line")
                record["defect_confirmed"].append({"anchor": anchor(match[1]), "source": "post-merge-fix", "pr": int(match[2])})
                current = None
            else:
                raise ValueError("malformed or repeated fact line")
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
    if not {"kind", "pr", "writer"} <= record.keys() or not record["reviewers"]:
        raise ValueError("record requires kind, pr, writer and named reviewers")
    if strict and not any(w.get("step") == "execute" for w in record["steps"]):
        raise ValueError("strict record requires a writer line with step=execute")
    labels = {f["anchor"] for reviewer in record["reviewers"] for f in reviewer["findings"] if f["adopted"]}
    labels.update(event["anchor"] for event in record["defect_confirmed"])
    record["defect_labels"] = sorted(labels)
    return record


def parse_pr_body(body):
    """Parse the single fenced attribution block of a PR body in strict mode."""
    blocks, inside, open_at = [], None, 0
    for number, line in enumerate(body.splitlines(), 1):
        if inside is None:
            if re.fullmatch(r"```attribution\s*", line):
                inside, open_at = [], number
        elif re.fullmatch(r"```\s*", line):
            blocks.append(inside)
            inside = None
        else:
            inside.append(line)
    if inside is not None:
        raise ValueError(f"attribution block opened at line {open_at} is never closed")
    if not blocks:
        raise MissingBlock("no fenced attribution block")
    if len(blocks) > 1:
        raise ValueError(f"{len(blocks)} attribution blocks; exactly one is allowed")
    return parse_record("\n".join(blocks[0]) + "\n", strict=True)


def runtime_masked(record):
    """A single masked identity makes the whole game model-unattributable."""
    return any(identity.get("model-state") == "runtime-masked"
               for identity in [*(record.get("steps") or [record["writer"]]), *record["reviewers"]])


def capture_slug(record):
    """The record slug: `review-attribution-pr<n>`, or `-branch-<name>` for a no-forge unit."""
    pr = record["pr"]
    if isinstance(pr, int):
        return f"review-attribution-pr{pr}"
    return "review-attribution-branch-" + re.sub(r"[^A-Za-z0-9._-]+", "-", pr[len("branch:"):])


def capture_record(text, record, repository, audience):
    helper = Path(__file__).resolve().with_name("memory-capture.sh")
    result = subprocess.run([str(helper), str(repository), audience, capture_slug(record), "attribution"],
                            input=text, text=True, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "memory capture failed")
    return result.stdout.strip()


OPEN = re.compile(r"```attribution\s*")
CLOSE = re.compile(r"```\s*")


def append_line(body, line, pr=None, project=None):
    """Return the PR body with LINE (one or more lines) appended inside the attribution block.

    The block is created, closed and at column 0, when the body has none; the same
    fence shapes parse_pr_body reads, so writer and reader agree (ticket 1151).
    """
    line = line.strip("\n")
    if not line.strip():
        raise ValueError("nothing to append")
    lines = body.splitlines()
    opens = [i for i, text in enumerate(lines) if OPEN.fullmatch(text)]
    if not opens:
        if pr is None or not project:
            raise ValueError("the body has no attribution block: --pr and --project are needed to create it")
        header = ["```attribution", "kind: review-attribution", f"pr: {int(pr)} · merged pending · project: {project}"]
        lead = [*lines, ""] if lines else []
        return "\n".join([*lead, *header, line, "```"]) + "\n"
    if len(opens) > 1:
        raise ValueError(f"{len(opens)} attribution blocks; exactly one is allowed")
    for i in range(opens[0] + 1, len(lines)):
        if CLOSE.fullmatch(lines[i]):
            at = i
            if line.startswith("writer: "):  # facts order: kind, pr, writers, then reviewers (ticket 1286)
                first = next((j for j in range(opens[0] + 1, i) if lines[j].startswith("reviewer: ")), None)
                at = i if first is None else first
            return "\n".join([*lines[:at], line, *lines[at:]]) + "\n"
    raise ValueError(f"attribution block opened at line {opens[0] + 1} is never closed")


def block_text(body, merged):
    """The body's first attribution block as record text, `pending` replaced by the merge date;
    None when it has none. No validation."""
    inside, text = False, None
    for line in body.splitlines():
        if not inside:
            inside = bool(OPEN.fullmatch(line))
            text = [] if inside else text
        elif CLOSE.fullmatch(line):
            break
        else:
            text.append(line)
    if text is None:
        return None
    return re.sub(r"^(pr: [1-9][0-9]* · merged )pending", rf"\g<1>{merged}", "\n".join(text) + "\n",
                  count=1, flags=re.M)


def extract_record(body, merged):
    """Return the block as a lenient, capturable record with `pending` replaced by the merge date."""
    datetime.date.fromisoformat(merged)
    parse_pr_body(body)  # strict: exactly one closed block, every line well formed
    text = block_text(body, merged)
    parse_record(text)  # what --capture will accept
    return text


def forge_for(pr):
    """The forge adapter for request `pr` (scripts/forge.py, the one door to the forge)."""
    return forge.get_forge(None, str(pr))


def forge_call(call, *args, **kwargs):
    """Run an adapter operation; the adapter's refusal is this module's ValueError."""
    try:
        return call(*args, **kwargs)
    except forge.ForgeRefusal as exc:
        raise ValueError(str(exc)) from exc


def append_to_pr(pr, line, project):
    """Append to the live PR body, read back, and retry once if the line is missing.

    The forge has no compare-and-swap: a concurrent whole-body PATCH can drop the line,
    so every attempt re-fetches the body and the read-back is the only evidence
    (the adapter's append_body_line; `edit` writes into the attribution block). The extra "\n"
    keeps the body bytes the gh `--jq` read produced before the move (ticket 1272, a pure move).
    """
    forge_call(forge_for(pr).append_body_line, str(pr), line,
               edit=lambda body: append_line(body + "\n", line, pr=pr, project=project))


SEAT = re.compile(r"seat: (?P<seat>[^·=:]*[^\s·=:]) · runtime=(?P<runtime>\S+) · "
                  r"family=(\S+) · route=(?P<route>\S+) · (?:session=(?P<session>\S+) · )?"
                  r"model=(?P<model>[^·]+?)(?: · requested=([^·]+?))? · status: (?P<status>ran|failed|skipped)")
NOT_OBSERVED = "not observed"


def seat_lines(results, body, masked_evidence=None):
    """Return (reviewer lines to append, capture failures) from gaze results (ticket 1155).

    Every `seat:` line of the results is one review attempt. A seat the body's block already
    carries (gaze appends live, ticket 1151) is not repeated. A body seat the list misses
    or a list with no seat is a capture failure. An unobserved model retains its attempt
    and requested pin when present. Explicit masking evidence takes precedence.
    """
    seats, failures = [], []
    for line in results.splitlines():
        if line.startswith("seat: "):
            match = SEAT.fullmatch(line.strip())
            if match:
                seats.append(match.groups())
            else:
                failures.append(f"malformed seat line: {line}")
    if not seats:
        return [], failures + ["the review result lists no seat"]
    present = {}
    for line in body.splitlines():
        if line.startswith("reviewer: step=review · "):
            try:
                name = identity(line[10:]).get("seat")
            except ValueError as error:  # a hand-typed line (PR #1855): reported, never fatal
                failures.append(f"malformed reviewer line in the PR body ({error}): {line}")
                continue
            present[name] = present.get(name, 0) + 1
    lines = []
    for seat, runtime, family, route, session, model, requested, status in seats:
        if present.get(seat):
            present[seat] -= 1
            continue
        if model != NOT_OBSERVED:
            # gaze writes the id as the worker reported it, often bare beside its family
            # (PRs #1852, #1855): the family is the provider prefix the record requires.
            model_field = f"model={model if '/' in model else family.lower() + '/' + model}"
        elif masked_evidence:
            model_field = f"model-state=runtime-masked · model-evidence={masked_evidence}"
        else:
            model_field = "model-state=not-observed"
            if requested:
                model_field += f" · requested={requested}"
        session = session if session and launch_line.SESSION_REF.fullmatch(session) else "not-stated"
        line = (f"reviewer: step=review · seat={seat} · runtime={runtime} · {model_field}"
                f" · effort=not-stated · route={route} · independence=not-stated · session={session} · status: {status}")
        try:
            identity(line[10:], strict=True)
        except ValueError as error:
            failures.append(f"seat {seat}: {error}")
            continue
        lines.append(line)
    failures += [f"seat {name} is in the PR body but not in the review result" for name, n in present.items() if n]
    return lines, failures


def review_results(pr, fg, cwd="."):
    """The gaze results of PR `pr`: its review's notes answers (ticket 1301), resolved after a
    refresh. No review on notes: a merged PR predates the switch, so its `## /gaze result`
    comments are read as history; an open one is refused (re-gaze it), never read from comments.
    A stale read with nothing local is a refusal too."""
    try:
        rid = review_notes.resolve_unit(cwd, f"pr:{int(pr)}")
    except review_notes.Refusal as exc:
        raise ValueError(f"PR #{pr}: {exc}") from exc
    if rid:
        return "\n".join(review_notes.answer_texts(cwd, rid))
    state = forge_call(fg.resolve, str(pr)).get("state")
    if state != "MERGED":
        raise ValueError(f"PR #{pr} has no review on notes (state {state}): re-gaze it; "
                         "PR comments are read only for merged pre-switch PRs")
    return "\n".join(c.get("body", "") for c in forge_call(fg.comments, str(pr), reviews=False)
                     if c.get("body", "").startswith("## /gaze result"))


# --- notes: the one attribution record (ticket 1307) -----------------------------------------
# Writer lines are `writer` entries of the review, reviewer lines ride in each gaze answer's
# `attribution` field. The block is assembled from them for landing and for roar's capture;
# the review path writes nothing to a PR body.

ENTRY_ATTRIBUTION = ("answer", "verdict")  # entries whose `attribution` lines join the block


def split_unit(unit):
    """(kind, key, base): `pr:<n>` or a bare number -> ("pr", "<n>", None); `branch:<name>
    [base=<ref>]` -> ("branch", name, ref or None); an `rv-` review id -> ("review", id, None)."""
    unit = str(unit).strip()
    if re.fullmatch(r"(pr:)?#?[1-9][0-9]*", unit):
        return "pr", re.sub(r"\D", "", unit), None
    m = re.fullmatch(r"branch:(\S+?)(?:\s+base=(\S+))?", unit)
    if m:
        return "branch", m[1], m[2]
    if unit.startswith("rv-"):
        return "review", unit, None
    raise ValueError(f"unknown unit {unit!r} (pr:<n>, branch:<name> or a review id)")


def review_for(cwd, unit):
    """The review id of `unit` from the local notes ref only: no fetch, no forge (find_unit
    for a PR, find for a branch, which skips PR reviews). None when there is none."""
    kind, key, _ = split_unit(unit)
    if kind == "review":
        return key if review_notes.entries(cwd, key) else None
    return review_notes.find_unit(cwd, f"pr:{key}") if kind == "pr" else review_notes.find(cwd, key)


def _git_out(cwd, *args):
    done = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def writer_session(cwd, kind, key, backend, launch_id, interactive, session_id=None):
    git_dir = ("rev-parse", "--path-format=absolute", "--git-common-dir")
    if session_id is not None:
        from launch_model_probe import writer_cwd, writer_transcripts

        common = _git_out(cwd, *git_dir)
        if common:
            for path in writer_transcripts(backend, session_id):
                recorded = writer_cwd(backend, session_id, path)
                if isinstance(recorded, str) and Path(recorded).is_absolute() and "\0" not in recorded:
                    if _git_out(recorded, *git_dir) == common:
                        return session_id
        return "not-stated"
    if interactive:
        import runtime
        sid = runtime.session_id(backend) or ""
        return sid if re.fullmatch(launch_line.UUID, sid) else "not-stated"
    if not launch_id or not re.fullmatch(launch_line.SEAT_ID, launch_id):
        return "not-stated"
    from trace_timeline import read_launches

    try:
        rows = read_launches(launch_line.launches_path())
    except (RuntimeError, UnicodeError):
        return "not-stated"
    units = {f"{kind}:{key}", key} if kind == "branch" else {f"{kind}:{key}"}
    matches = [r for r in rows if r.get("seat_id") == launch_id]
    if len(matches) == 1:
        row = matches[0]
        child_cwd = row.get("cwd")
        if (row.get("unit") in units and row.get("child_runtime") == backend
                and isinstance(child_cwd, str) and Path(child_cwd).is_absolute()
                and (common := _git_out(cwd, *git_dir)) and _git_out(child_cwd, *git_dir) == common):
            return launch_line.public_session(row)
    return "not-stated"


def record_writer(cwd, line, unit, branch=None, base_ref=None, skill="raid", *,
                  launch_id=None, interactive=False, session_id=None):
    """Append one `writer:` line to the unit's review on notes, locally: no fetch, no push, no
    forge call. A unit with no review yet gets one opened on the branch head (a PR unit keeps
    `unit: pr:<n>`, so gaze_setup finds it), with the request's What read from the local
    repository path. Returns the review id; a malformed line raises ValueError."""
    if not line.startswith("writer: "):
        raise ValueError("a writer line starts with `writer: `")
    fields = identity(line[len("writer: "):], writer=True, strict=True)
    kind, key, base = split_unit(unit)
    backend = "claude" if fields["runtime"] == "claude-code" else fields["runtime"]
    session = writer_session(cwd, kind, key, backend, launch_id, interactive, session_id)
    line = " · ".join(field for field in line.split(" · ") if not field.startswith("session="))
    line += f" · session={session}"
    if session == "not-stated":
        LOG.warning("attribution: writer session=not-stated")
    try:
        rid = review_for(cwd, unit)
        if not rid:
            if kind == "review":
                raise ValueError(f"no review {key} on notes")
            branch = branch or (key if kind == "branch" else _git_out(cwd, "rev-parse", "--abbrev-ref", "HEAD"))
            if not branch or branch == "HEAD":
                raise ValueError("no review yet and no branch to open one on (pass --branch)")
            base_ref = base_ref or base or ("origin/main" if _git_out(cwd, "rev-parse", "-q", "--verify",
                                                                       "refs/remotes/origin/main") else "main")
            rid = review_notes.open_review(cwd, branch, base_ref, unit=f"pr:{key}" if kind == "pr" else None,
                                           skill=skill, remote="", why="writer attribution before any review")
        review_notes.add(cwd, "writer", rid, {"line": line}, skill=skill)
    except review_notes.Refusal as exc:
        raise ValueError(str(exc)) from exc
    return rid


STEP_ORDER = ("plan", "execute", "roar")


def notes_record(cwd, review_id, project, merged="pending"):
    """The record text of a review, from notes: the header, the latest writer line per step,
    then every answer's (and verdict's) attribution lines in order, one block per attempt."""
    entries = review_notes.entries(cwd, review_id)
    requests = [e for e in entries if e["kind"] == "request"]
    if not requests:
        raise ValueError(f"review {review_id} has no request")
    unit = next((e["unit"] for e in reversed(requests) if e.get("unit")), None)
    pr = unit[len("pr:"):] if unit else f"branch:{requests[-1]['branch']}"
    writers = {}
    for e in entries:
        if e["kind"] == "writer" and e.get("line"):
            step = re.search(r"\bstep=(\S+)", e["line"])
            writers[step[1] if step else ""] = e["line"]
    ordered = [writers[k] for k in STEP_ORDER if k in writers] + \
              [v for k, v in writers.items() if k not in STEP_ORDER]
    reviewers = [ln for e in entries if e["kind"] in ENTRY_ATTRIBUTION for ln in e.get("attribution") or []]
    lines = ["kind: review-attribution", f"pr: {pr} · merged {merged} · project: {project}", *ordered, *reviewers]
    return "\n".join(lines) + "\n"


def salvage(text):
    """(clean text or None, facts): what the strict parser accepts after dropping each line it
    refuses, one `not derivable:` fact per loss (ticket 1380). A refused reviewer line takes its
    finding lines with it; a record left with no writer or no reviewer is None. The strict
    parser itself is unchanged: --pr-body and --from-notes checks keep their contract."""
    lines, facts = text.splitlines(), []
    for _ in range(len(lines) + 1):
        try:
            parse_record("\n".join(lines) + "\n", strict=True)
            return "\n".join(lines) + "\n", facts
        except ValueError as error:
            reason = str(error)
        match = re.match(r"line (\d+): (.*)", reason)
        if not match:
            if "step=execute" in reason:
                facts.append("not derivable: writer")
            else:
                facts.append("not derivable: reviewers")
            return None, facts
        at, why = int(match[1]) - 1, match[2]
        if at < 2 or "fact order" in why:  # header lines, or reviewers before any writer
            facts.append("not derivable: " + ("writer" if "fact order" in why else "record header"))
            return None, facts
        dropped = [lines[at]]
        if lines[at].startswith("reviewer: "):
            end = at + 1
            while end < len(lines) and lines[end].startswith("  finding: "):
                end += 1
            dropped = lines[at:end]
        del lines[at:at + len(dropped)]
        facts.append(f"not derivable: {dropped[0].strip()[:90]} ({why})")
    return None, facts


def ensure_writer(cwd, unit, runtime=None, model=None, skill="merge"):
    """Supply the landing-time writer line when no execute writer was recorded (ticket 1380).

    The landing session ID supplies no evidence about the writer's session.
    Returns None, or one `not derivable:` fact. Local writes only.
    """
    rid = review_for(cwd, unit)
    if not rid:
        return "not derivable: review (none on notes)"
    for entry in review_notes.entries(cwd, rid):
        if entry["kind"] == "writer" and re.search(r"\bstep=execute\b", entry.get("line") or ""):
            return None
    runtime = runtime or os.environ.get("IDH_SESSION_RUNTIME", "")
    model = (model or os.environ.get("IDH_SESSION_MODEL", "")).strip()
    if not runtime:
        try:
            import runtime as runtimes  # same directory
            runtime = runtimes.detect()
            runtime = "claude-code" if runtime == "claude" else runtime  # the identity vocabulary
        except Exception:
            return "not derivable: writer runtime (no --session-runtime or IDH_SESSION_RUNTIME)"
    if not model:
        return "not derivable: writer model (no --session-model or IDH_SESSION_MODEL)"
    import seat_clock  # same directory
    line = (f"writer: step=execute · runtime={runtime} · model={seat_clock.qualify(model, runtime)}"
            " · effort=not-stated · route=landing · independence=not-stated")
    try:
        record_writer(cwd, line, unit, skill=skill)
    except ValueError as exc:
        return f"not derivable: writer ({exc})"
    return None


def notes_block(cwd, unit, project):
    """(text, status) of the unit's block on notes: status `ok`, or the `not derivable: <fact>`
    lines (`; `-joined) of what could not be derived. Text is whatever the salvage keeps (None
    when no writer or reviewer survives). Local reads only; never raises on attribution."""
    try:
        rid = review_for(cwd, unit)
        if not rid:
            return None, "not derivable: review (none on notes)"
        text, facts = salvage(notes_record(cwd, rid, project))
    except (ValueError, review_notes.Refusal) as exc:
        return None, f"not derivable: block ({exc})"
    return text, "; ".join(facts) or "ok"


def put_block(body, text):
    """The body with its attribution block replaced by `text` (one fenced block), or with the
    block appended when it has none. The rest of the body, close claims included, is kept."""
    lines, out, i = body.splitlines(), [], 0
    fenced = ["```attribution", *text.rstrip("\n").splitlines(), "```"]
    placed = False
    while i < len(lines):
        if OPEN.fullmatch(lines[i]):
            end = next((j for j in range(i + 1, len(lines)) if CLOSE.fullmatch(lines[j])), None)
            if end is None:
                raise ValueError(f"attribution block opened at line {i + 1} is never closed")
            if not placed:
                out += fenced
                placed = True
            i = end + 1
            continue
        out.append(lines[i])
        i += 1
    if not placed:
        out += ([""] if out and out[-1].strip() else []) + fenced
    return "\n".join(out) + "\n"


def render_to_pr(pr, text, fg=None):
    """Landing (raid_land, merge step 5a): write the notes block into the PR body in one edit,
    read back by the adapter (append_body_line with a whole-block `edit`). The one render path:
    raid_land passes its own adapter as `fg`."""
    forge_call((fg or forge_for(pr)).append_body_line, str(pr), text.rstrip("\n"),
               edit=lambda body: put_block(body, text))


def landing_date(cwd, review_id, base=None):
    """The committer date of the merge that landed a no-forge unit, read from evidence that
    survives `raid_land --cleanup` deleting the branch (none of it reads the branch):
    1. the oldest merge on the base's first-parent chain descending from a head the review
       recorded, latest first: request heads and the gate's verdict heads (a rebased head the
       gate admitted by patch-id has no request of its own);
    2. else a first-parent merge whose second parent's range has the verbatim patch-id of one the
       review recorded (a rebased landing nobody re-requested).
    None when no merge matches."""
    entries = review_notes.entries(cwd, review_id)
    requests = [e for e in entries if e["kind"] == "request"]
    if not requests:
        return None
    base_ref = base or requests[-1].get("base_ref") or "main"
    refs = list(dict.fromkeys([base_ref, base_ref.removeprefix("origin/")]))
    heads = list(dict.fromkeys(e["head"] for e in reversed(entries) if e["kind"] in ("request", "verdict")))
    for head in heads:
        for ref in refs:
            dates = _git_out(cwd, "log", "--ancestry-path", "--first-parent", "--merges",
                             "--format=%cs", f"{head}..{ref}").splitlines()
            if dates:
                return dates[-1]
    patch_ids = {e.get("range_patch_id") for e in entries} - {None, ""}
    for ref in refs:
        for line in _git_out(cwd, "log", "--first-parent", "--merges", "-n", "500",
                             "--format=%P %cs", ref).splitlines():
            parts = line.split()
            if len(parts) != 3:
                continue
            try:
                pid = review_notes._binding(cwd, parts[1], parts[0])["range_patch_id"]
            except review_notes.Refusal:
                continue
            if pid in patch_ids:
                return parts[2]
    return None


def merged_date(cwd, unit):
    """The merge date (YYYY-MM-DD) of a landed unit: the forge's for a PR; with no forge, the
    landing merge commit's, found from the review's retained head (the branch may be gone)."""
    kind, key, base = split_unit(unit)
    if kind == "review":
        raise ValueError("capture takes a pr:<n> or branch:<name> unit, not a review id")
    if kind == "branch":
        rid = review_for(cwd, unit)
        return landing_date(cwd, rid, base) if rid else None
    at = forge_call(forge_for(key).merged_at, key)
    return at[:10] if at else None


def capture_unit(args):
    """--capture-unit UNIT: the block from notes, its merge date, salvaged, captured. A lost
    fact is one `not derivable:` warning (ticket 1380); only an unmerged unit is refused."""
    cwd = "."
    merged = merged_date(cwd, args.capture_unit)
    if not merged:
        raise ValueError(f"{args.capture_unit} is not merged")
    rid = review_for(cwd, args.capture_unit)
    if not rid:
        LOG.warning("attribution: not derivable: review (none on notes; a pre-switch PR: --capture-pr)")
        return 0
    project = args.project or Path(_git_out(cwd, "rev-parse", "--path-format=absolute",
                                            "--git-common-dir") or "./.git").parent.name
    fact = ensure_writer(cwd, args.capture_unit, getattr(args, "session_runtime", None),
                         getattr(args, "session_model", None), skill="roar")
    text, facts = salvage(notes_record(cwd, rid, project, merged))
    for item in ([fact] if fact else []) + facts:
        LOG.warning("attribution: %s", item)
    if text:
        LOG.info("%s", capture_record(text, parse_record(text), args.capture, args.audience))
    return 0


def append_seats(args):
    """--seats FILE prints the stdin body with the lines; --seats-pr PR edits the live body."""
    if args.seats_pr:
        fg = forge_for(args.seats_pr)
        try:
            results = review_results(args.seats_pr, fg)
        except ValueError as error:
            if "has no review on notes" not in str(error):
                raise
            LOG.warning("attribution: not derivable: %s", error)  # a missing review is no failure (ticket 1380)
            return 0
        body = forge_call(fg.resolve, str(args.seats_pr))["body"]
    else:
        results, body = args.seats.read_text(), sys.stdin.read()
    lines, failures = seat_lines(results, body, args.masked_evidence)
    for failure in failures:  # --seats-pr is a landing/roar path: a warning (ticket 1380)
        if args.seats_pr:
            LOG.warning("attribution: not derivable: %s", failure)
        else:
            LOG.error("attribution-record: capture failure: %s", failure)
    if args.seats_pr:
        if lines:
            append_to_pr(args.seats_pr, "\n".join(lines), args.project)
    else:
        sys.stdout.write(append_line(body, "\n".join(lines), args.pr, args.project) if lines else body)
    return 1 if failures and not args.seats_pr else 0  # --seats-pr: a lost seat never exits non-zero


def capture_pr(args):
    """--capture-pr PR: seats, extract and capture of one merged PR in a single call.

    A seat that fails is a warning: the body keeps what was appended, the record is salvaged
    and captured with what is derivable, and a rerun skips the seats the body already
    carries. Pass --masked-evidence on the first run: a seat already recorded as not observed is not rewritten. Only an unmerged PR is refused.
    """
    pr = args.capture_pr
    fg = forge_for(pr)
    state = forge_call(fg.resolve, str(pr)).get("state")
    merged_at = forge_call(fg.merged_at, str(pr)) if state == "MERGED" else None
    if state != "MERGED" or not merged_at:
        raise ValueError(f"PR #{pr} is {state}, not merged")
    args.seats, args.seats_pr = None, pr
    append_seats(args)  # seat failures are warnings; the rerun skips seats the body carries
    body = forge_call(fg.resolve, str(pr))["body"]
    merged = merged_at[:10]
    try:
        text = extract_record(body, merged)
    except ValueError as error:  # salvage what the strict reader refuses (ticket 1380)
        raw = block_text(body, merged)
        text, facts = salvage(raw) if raw else (None, [f"not derivable: block ({error})"])
        for item in facts:
            LOG.warning("attribution: %s", item)
    if text:
        LOG.info("%s", capture_record(text, parse_record(text), args.capture, args.audience))
    return 0


def notes_main(parser, args):
    """--record-writer, --from-notes, --render-pr and --capture-unit: the notes modes (ticket 1307)."""
    modes = [m for m in (args.record_writer is not None, bool(args.from_notes), bool(args.capture_unit),
                         bool(args.render_pr)) if m]
    others = (args.record or args.pr_body or args.append is not None or args.extract or args.seats
              or args.seats_pr or args.capture_pr)
    if len(modes) > 1 or others:
        parser.error("--record-writer, --from-notes, --render-pr and --capture-unit take no other mode")
    try:
        if args.record_writer is not None:
            if not args.unit:
                parser.error("--record-writer needs --unit pr:<n> or branch:<name>")
            print(record_writer(".", args.record_writer, args.unit, args.branch, args.base_ref, args.skill,
                                launch_id=args.writer_launch, interactive=args.interactive_writer,
                                session_id=args.writer_session))
            return 0
        if args.from_notes or args.render_pr:
            project = args.project or Path(_git_out(".", "rev-parse", "--path-format=absolute",
                                                    "--git-common-dir") or "./.git").parent.name
            unit = args.from_notes or f"pr:{args.render_pr}"
            facts = []
            if args.render_pr:  # landing: an interactive session records itself as the writer
                fact = ensure_writer(".", unit, args.session_runtime, args.session_model)
                facts += [fact] if fact and "review (none" not in fact else []
            text, status = notes_block(".", unit, project)
            if args.from_notes:
                if text:
                    sys.stdout.write(text)
                    if status != "ok":
                        LOG.warning("attribution: %s", status.replace("; ", "\nattribution: "))
                else:
                    sys.stdout.write(status + "\n")
                return 0
            for item in facts + ([] if status == "ok" else status.split("; ")):
                LOG.warning("attribution: %s", item)
            if text:
                try:
                    render_to_pr(args.render_pr, text)
                    sys.stdout.write("rendered\n")
                except ValueError as error:  # a failed render costs the record, never the landing
                    LOG.warning("attribution: not derivable: render (%s)", error)
            return 0
        if not args.capture or not args.audience:
            parser.error("--capture-unit needs --capture PROJECT and --audience")
        return capture_unit(args)
    except ValueError as error:
        LOG.error("attribution-record: %s", error)
        return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", nargs="?", type=Path, help="record file; default stdin")
    parser.add_argument("--capture", type=Path, metavar="PROJECT", help="validate stdin and capture in this project")
    parser.add_argument("--audience", choices=("public", "private"), help="explicit audience judgment for capture")
    parser.add_argument("--pr-body", action="store_true",
                        help="read a PR body from stdin; print ok, missing or invalid: <reason> (exit 0 only on ok)")
    parser.add_argument("--append", metavar="LINE", help="read a PR body on stdin, print it with LINE added to the attribution block (created if absent)")
    parser.add_argument("--pr", type=int, help="PR number for a block --append creates")
    parser.add_argument("--project", help="project name for a block --append creates")
    parser.add_argument("--extract", action="store_true",
                        help="read a merged PR body on stdin, print its block as a record for --capture (needs --merged)")
    parser.add_argument("--merged", metavar="DATE", help="merge date (YYYY-MM-DD) replacing pending in --extract")
    parser.add_argument("--seats", type=Path, metavar="RESULT",
                        help="gaze result comment(s) file; print the stdin PR body with the seats' reviewer lines added")
    parser.add_argument("--seats-pr", type=int, metavar="PR",
                        help="as --seats, reading the PR review's notes answers (merged pre-switch PRs: "
                             "the gaze result comments) and editing its live body")
    parser.add_argument("--masked-evidence", metavar="PATH:LINE",
                        help="with --seats: evidence anchor for seats whose model was not observed")
    parser.add_argument("--capture-pr", type=int, metavar="PR",
                        help="one call for a merged PR: --seats-pr, then --extract with its merge date, then --capture"
                             " (needs --capture PROJECT and --audience)")
    parser.add_argument("--record-writer", metavar="LINE",
                        help="append a writer: line to the --unit's review on notes, locally (ticket 1307)")
    parser.add_argument("--unit", help="with --record-writer: pr:<n> or branch:<name>")
    parser.add_argument("--branch", help="with --record-writer: the branch a review is opened on when the unit has none")
    parser.add_argument("--base-ref", help="with --record-writer: the base of a review it opens (default origin/main)")
    parser.add_argument("--skill", default="raid", help="with --record-writer: the recording skill")
    writer_source = parser.add_mutually_exclusive_group()
    writer_source.add_argument("--writer-launch", metavar="SEAT_ID", help="with --record-writer: the writer's launch id")
    writer_source.add_argument("--writer-session", metavar="ID", help="with --record-writer: the writer's transcript id")
    writer_source.add_argument("--interactive-writer", action="store_true",
                               help="with --record-writer: the current interactive session wrote the change")
    parser.add_argument("--from-notes", metavar="UNIT",
                        help="print the block of a pr:<n>, branch:<name> or rv- review from notes; "
                             "print the block, or `not derivable:` lines; exit 0 either way (ticket 1380)")
    parser.add_argument("--render-pr", type=int, metavar="PR",
                        help="landing (merge step 5a): write PR's notes block into its body, read back; "
                             "a lost fact is a `not derivable:` warning; exit 0")
    parser.add_argument("--session-runtime", default=os.environ.get("IDH_SESSION_RUNTIME", ""),
                        help="with --render-pr/--capture-unit: the landing session's runtime when the review "
                             "holds no execute writer (default $IDH_SESSION_RUNTIME, else detected)")
    parser.add_argument("--session-model", default=os.environ.get("IDH_SESSION_MODEL", ""),
                        help="with --render-pr/--capture-unit: the session's verbatim model id "
                             "(default $IDH_SESSION_MODEL)")
    parser.add_argument("--capture-unit", metavar="UNIT",
                        help="capture a merged pr:<n> or branch:<name> unit's block from notes "
                             "(needs --capture PROJECT and --audience)")
    args = parser.parse_args()
    if (args.writer_launch or args.interactive_writer or args.writer_session is not None) and args.record_writer is None:
        parser.error("writer source options go with --record-writer")
    if args.record_writer is not None or args.from_notes or args.capture_unit or args.render_pr:
        return notes_main(parser, args)
    if args.unit or args.branch or args.base_ref:
        parser.error("--unit, --branch and --base-ref go with --record-writer")
    if args.capture_pr:
        if not args.capture or not args.audience or args.record or args.seats or args.seats_pr \
                or args.pr_body or args.append is not None or args.extract or args.merged:
            parser.error("--capture-pr needs --capture PROJECT and --audience, and takes no other mode")
        try:
            return capture_pr(args)
        except ValueError as error:
            LOG.error("attribution-record: %s", error)
            return 1
    if args.seats or args.seats_pr:
        if args.record or args.capture or args.pr_body or args.append is not None or args.extract:
            parser.error("--seats takes no other mode")
        try:
            return append_seats(args)
        except ValueError as error:
            LOG.error("attribution-record: %s", error)
            return 1
    if args.append is not None or args.extract:
        if args.record or args.capture or args.audience or args.pr_body or (args.append is not None and args.extract):
            parser.error("--append and --extract take no other mode")
        try:
            if args.extract:
                if not args.merged:
                    parser.error("--extract requires --merged DATE")
                sys.stdout.write(extract_record(sys.stdin.read(), args.merged))
            else:
                sys.stdout.write(append_line(sys.stdin.read(), args.append, args.pr, args.project))
        except ValueError as error:
            LOG.error("attribution-record: %s", error)
            return 1
        return 0
    if args.merged:
        parser.error("--merged needs --extract")
    if args.pr_body:
        if args.record or args.capture or args.audience:
            parser.error("--pr-body reads stdin and takes no other mode")
        try:
            parse_pr_body(sys.stdin.read())
        except MissingBlock:
            sys.stdout.write("missing\n")
            return 1
        except ValueError as error:
            sys.stdout.write(f"invalid: {error}\n")
            return 1
        sys.stdout.write("ok\n")
        return 0
    if args.capture and (args.record or not args.audience):
        parser.error("--capture requires stdin and an explicit --audience")
    if args.audience and not args.capture:
        parser.error("--audience requires --capture")
    try:
        text = args.record.read_text() if args.record else sys.stdin.read()
        record = parse_record(text)
        if args.capture:
            LOG.info("%s", capture_record(text, record, args.capture, args.audience))
        else:
            sys.stdout.write(json.dumps(record, ensure_ascii=False) + "\n")
    except (ValueError, OSError) as error:
        LOG.error("attribution-record: %s", error)
        return 1
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
