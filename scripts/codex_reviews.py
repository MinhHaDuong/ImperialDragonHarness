#!/usr/bin/env python3
"""Inventory local Codex gaze seats. Only --review ID --apply archives verified seats.

Read the private host launch ledger and a pinned snapshot of the project's review
notes. Neither a directory nor a session name grants ownership. Only Codex itself
moves a transcript. stdout contains identifiers and decisions, never raw history.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tomllib
import uuid

import gaze_close
import launch_line
import review_notes
import transcript_archive
import transcript_spool as spool


class Keep(Exception):
    """The evidence does not authorize retirement."""


RAW = re.compile(r"raw-output: seat=([\w-]+) · door=codex · model=[\w./:+-]+ · raw_id=(\d{8}T\d{6}Z-\d+)"
                 r"(?: · sha256=(?:[a-f0-9]{64}|missing))?")


def evidence(repo):
    entries = review_notes.listing_entries(repo)
    if entries is None:
        raise RuntimeError("no local review notes")
    requests = {(e["review_id"], e["request_id"]): e for e in entries if e["kind"] == "request"}
    links = defaultdict(list)
    for answer in entries:
        if answer["kind"] != "answer":
            continue
        for line in answer.get("text", "").splitlines():
            if match := RAW.fullmatch(line):
                links[match.groups()].append(answer)
    return requests, links


def bind(repo, launch, answer, requests):
    seat = launch["seat"]
    request = requests.get((answer["review_id"], answer["request_id"]))
    if not request or answer["head"] != request["head"]:
        raise Keep("missing or conflicting request")
    unit = request.get("unit") or "branch:" + request["branch"]
    hint = launch.get("unit", "-")
    if hint.startswith(("pr:", "branch:")) and hint != unit:
        raise Keep("conflicting launch unit")
    key = gaze_close.unit_key(unit.removeprefix("pr:"))
    tree = repo / ".claude/worktrees" / f"review-{key}"
    out = tree / ".panel" / key / f"{seat}.seat"
    if (str(tree) != launch["cwd"] or launch.get("out") != str(out)
            or launch.get("host") != spool.host() or answer["publisher"].get("host") != spool.host()):
        raise Keep("host, repository or panel mismatch")
    if launch.get("exit") != 0 or answer.get("result") not in ("REVIEWED", "FINDINGS"):
        raise Keep("unsuccessful launch or review")
    seats = [line for line in answer["text"].splitlines() if line.startswith(f"seat: {seat} · ")]
    if len(seats) != 1 or " · runtime=codex · " not in seats[0] or not seats[0].endswith(" · status: ran"):
        raise Keep("seat did not report")
    return tree


def inspect_rollout(path, tid, tree, head, raw):
    data = path.read_bytes()
    starts, ends, prompts = [], [], []
    obj = None
    for index, line in enumerate(data.splitlines()):
        event = json.loads(line)
        obj = event["payload"]
        if event["type"] == "session_meta":
            if (index or obj.get("session_id", tid) != tid or obj["id"] != tid or obj["source"] != "exec" or obj["originator"] != "codex_exec"
                    or obj["cwd"] != str(tree) or obj["git"]["commit_hash"] != head):
                raise Keep("rollout metadata mismatch")
        elif not index:
            raise Keep("missing rollout header")
        elif event["type"] == "event_msg":
            if obj["type"] == "task_started":
                starts.append(obj["turn_id"])
            if obj["type"] == "task_complete":
                ends.append(obj)
        elif event["type"] == "response_item" and obj.get("role") == "user":
            prompts.extend(part["text"] for part in obj["content"] if part["type"] == "input_text")
    if (len(starts) != 1 or not starts[0] or len(ends) != 1 or ends[0]["turn_id"] != starts[0]
            or obj is not ends[0]):
        raise Keep("live, interrupted or resumed session")
    if not any("You are launched headless as one seat of a gaze panel." in p
               and f"Review tree: {tree}, anchored at HEAD {head}." in p for p in prompts):
        raise Keep("missing gaze launch prompt")
    report = raw.read_bytes().strip()
    if not report or report != ends[0]["last_agent_message"].encode().strip():
        raise Keep("raw report mismatch")
    return data


def connection(home):
    # This is the local CLI index, never a remote server or an alternate SQLite home.
    config = home / "config.toml"
    if os.getenv("CODEX_SQLITE_HOME") or (config.exists() and "sqlite_home" in tomllib.loads(config.read_text())):
        raise RuntimeError("unsupported alternate SQLite home")
    dbs = list(home.glob("state_*.sqlite"))
    if len(dbs) != 1 or dbs[0].name != "state_5.sqlite" or dbs[0].is_symlink():
        raise RuntimeError("missing, ambiguous or unsupported Codex index")
    db = sqlite3.connect(dbs[0].as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def native(db, home, tid, tree, head):
    row = db.execute("SELECT * FROM threads WHERE id=?", (tid,)).fetchone()
    if not row or str(uuid.UUID(tid)) != tid:
        raise Keep("missing or invalid thread")
    if (row["source"] != "exec" or row["originator"] != "codex_exec" or row["cwd"] != str(tree)
            or row["git_sha"] != head or row["archived"] or row["is_pinned"] or row["name"]
            or row["attached_thread_parent_id"] or row["has_user_event"]):
        raise Keep("interactive, protected or conflicting thread")
    if (db.execute("SELECT 1 FROM thread_spawn_edges WHERE parent_thread_id=? OR child_thread_id=?",
                   (tid, tid)).fetchone()
            or db.execute("SELECT 1 FROM threads WHERE attached_thread_parent_id=?", (tid,)).fetchone()):
        raise Keep("related threads")
    path = Path(row["rollout_path"])
    if (not path.resolve().is_relative_to(home / "sessions") or path.resolve() != path
            or not path.name.endswith(f"-{tid}.jsonl") or not path.is_file()
            or (home / "archived_sessions").is_symlink()
            or os.path.lexists(home / "archived_sessions" / path.name)):
        raise Keep("missing, conflicting or misplaced rollout")
    return path


def archive(db, home, tid, tree, head, path, data):
    dest = transcript_archive.destination("codex", home / "sessions", path)
    if dest.is_symlink():
        raise RuntimeError("ambiguous transcript backup")
    if not dest.exists() and not transcript_archive.archive_one(path, path.stat(), dest, 3):
        raise RuntimeError("transcript changed during backup")
    if subprocess.check_output(["zstd", "-dc", dest], timeout=30, stderr=subprocess.DEVNULL) != data:
        raise RuntimeError("backup differs")
    if native(db, home, tid, tree, head) != path or path.read_bytes() != data:
        raise RuntimeError("thread changed during backup")
    env = dict(PATH=os.environ["PATH"], HOME=str(home), CODEX_HOME=str(home), LANG="C.UTF-8", NO_COLOR="1")
    subprocess.run(["codex", "--no-daemon", "archive", tid], env=env, cwd=home, timeout=30, check=True,
                   stdin=subprocess.DEVNULL, capture_output=True)
    moved = home / "archived_sessions" / path.name
    row = db.execute("SELECT archived, rollout_path FROM threads WHERE id=?", (tid,)).fetchone()
    if (not row or tuple(row) != (1, str(moved)) or path.exists() or moved.is_symlink()
            or moved.read_bytes() != data):
        raise RuntimeError("archive readback failed")


def reconcile(db, home, repo, review, apply):
    requests, links = evidence(repo)
    if review and not any(rid == review for rid, _ in requests):
        raise RuntimeError("unknown review")
    launches = defaultdict(list)
    raw_ids = Counter()
    for line in launch_line.launches_path().read_text().splitlines():
        item = json.loads(line)
        if item["child_runtime"] == "codex":
            launches[item["child_session"]].append(item)
            raw_ids[item["seat"], item.get("seat_id")] += 1
    root = repo / ".claude/worktrees"
    rows = []
    for tid, cwd in db.execute("SELECT id, cwd FROM threads WHERE archived=0").fetchall():
        tree = Path(cwd)
        if tree.parent != root or not tree.name.startswith("review-"):
            continue
        row = dict(thread=tid, status="kept", review=None)
        try:
            if len(launches[tid]) != 1:
                raise Keep("missing or ambiguous launch")
            launch = launches[tid][0]
            seat, sid = launch["seat"], launch.get("seat_id")
            if not sid or raw_ids[seat, sid] != 1:
                raise Keep("missing or ambiguous raw ID")
            answers = links[seat, sid]
            if len(answers) != 1:
                raise Keep("missing or ambiguous answer")
            answer = answers[0]
            row["review"] = answer["review_id"]
            if review and row["review"] != review:
                continue
            tree = bind(repo, launch, answer, requests)
            head = answer["head"]
            path = native(db, home, tid, tree, head)
            raw = spool.raw_dir() / "seat-raw" / f"{sid}-{seat}.raw"
            if raw.is_symlink() or not raw.is_file():
                raise Keep("missing raw report")
            data = inspect_rollout(path, tid, tree, head, raw)
            if apply:
                archive(db, home, tid, tree, head, path, data)
                row.update(status="archived", reason="verified archive and backup")
            else:
                row.update(status="eligible", reason="completed launch, answer and raw report match")
        except Keep as exc:
            row["reason"] = str(exc)
        except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError, RuntimeError) as exc:
            row.update(status="error", reason=str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__)
        if not review or row["review"] == review:
            rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--review", help="limit to one local review ID")
    parser.add_argument("--apply", action="store_true", help="archive verified seats of --review")
    args = parser.parse_args()
    if args.apply and not args.review:
        parser.error("--apply requires --review")
    try:
        common = subprocess.check_output(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                         cwd=args.repo, text=True)
        home = spool.codex_home().resolve()
        with closing(connection(home)) as db:
            rows = reconcile(db, home, Path(common.strip()).parent, args.review, args.apply)
    except (OSError, sqlite3.Error, review_notes.Refusal, subprocess.SubprocessError,
            ValueError, RuntimeError, TypeError, KeyError, IndexError) as exc:
        print(f"inventory unavailable: {exc if isinstance(exc, RuntimeError) else type(exc).__name__}", file=sys.stderr)
        return 2
    counts = Counter(r["status"] for r in rows)
    print(json.dumps({"counts": counts, "rows": rows}))
    return 1 if counts["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
