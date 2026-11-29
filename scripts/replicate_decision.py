#!/usr/bin/env python3
"""Check consultation eligibility; never approve a plan or launch work.

Snapshots are derived evidence, not an authority store. Source authenticity,
semantic bounds, end conditions, and live routes require executor verification.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import time


TEXT_BOUNDS = (
    "source", "date", "campaign", "decision_maker", "selection_rule", "perimeter",
    "limits", "decision_rule", "conditions", "end_condition", "revocation_source",
)


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _time(value):
    return type(value) in (int, float) and math.isfinite(value)


def _matches(root, path, digest):
    if not _text(path) or not _text(digest):
        return False
    relative = Path(path)
    if relative.is_absolute():
        return False
    target = (root / relative).resolve()
    if not target.is_relative_to(root):
        return False
    try:
        return hashlib.sha256(target.read_bytes()).hexdigest() == digest
    except OSError:
        return False


def evaluate(snapshot, root, now):
    """Return next consultation step from a newly source-checked snapshot."""
    root = Path(root).resolve()
    def stop(reason):
        return {"action": "HUMAN_STOP", "reason": reason}
    if not isinstance(snapshot, dict) or not _time(now):
        return stop("invalid snapshot or time")
    question = snapshot.get("question", {})
    if not isinstance(question, dict):
        return stop("invalid question")
    answer = snapshot.get("author_answer")
    if answer is not None:
        if (isinstance(answer, dict) and _text(answer.get("source"))
                and _text(answer.get("text")) and _text(question.get("id"))
                and answer.get("question_id") == question["id"]
                and _time(answer.get("received_at")) and answer["received_at"] <= now):
            return {"action": "AUTHOR_ANSWER", "reason": "verify and apply actual author answer"}
        return stop("answer source, time, or question binding invalid")
    state = snapshot.get("state", "UNSPECIFIED")
    if state == "UNSPECIFIED":
        return {"action": "ASK_EARLY", "reason": "clarify delegation before dependent work"}
    if state != "ON":
        return stop("delegation off or invalid; surface human decision stops")
    if question.get("kind") not in {"rerun_scope", "challenge_plan"}:
        return stop("question outside delegated decision kinds")
    if not all(_text(question.get(key)) for key in ("id", "text", "plan_sha256")):
        return stop("missing question binding")
    for kind in ("record", "plan"):
        if not _matches(root, snapshot.get(f"{kind}_path"), snapshot.get(f"{kind}_sha256")):
            return stop(f"missing or changed {kind}")
    if question["plan_sha256"] != snapshot["plan_sha256"]:
        return stop("question bound to another plan")
    grant = snapshot.get("grant", {})
    if not isinstance(grant, dict) or not all(_text(grant.get(key)) for key in TEXT_BOUNDS):
        return stop("incomplete source-bearing mandate")
    start, end = grant.get("starts_at"), grant.get("expires_at")
    if not (_time(start) and _time(end) and start <= now < end):
        return stop("mandate not current or duration missing")
    if grant.get("revoked") is not False:
        return stop("mandate revoked or revocation unknown")
    route = snapshot.get("route", {})
    if not (isinstance(route, dict) and route.get("available") is True
            and _text(route.get("evidence"))
            and route.get("requested_role") == grant["decision_maker"]):
        return stop("decision route unavailable or mismatched")
    asked = question.get("asked_at")
    if not (_time(asked) and start <= asked <= now):
        return stop("question time invalid or predates mandate")
    elapsed = now - asked
    return {"action": "CONSULT" if elapsed >= 300 else "WAIT", "elapsed_seconds": elapsed,
            "reason": "consultation only; source and execution checks remain required"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--root", type=Path, required=True, help="assigned replication project")
    parser.add_argument("--now", type=float, default=None, help="observed UTC epoch; default current time")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        snapshot = json.loads(args.snapshot.read_text())
        result = evaluate(snapshot, args.root, time.time() if args.now is None else args.now)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
