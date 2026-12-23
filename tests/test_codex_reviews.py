"""1666. Offline pilot with real Git notes, synthetic rollouts and a local archive CLI."""
import json
import socket
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
pytestmark = pytest.mark.integration
REPORT = "verdict: clear"


@pytest.fixture
def pilot(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    home = tmp_path / "codex-home"
    home.mkdir()
    raw = tmp_path / "archive/raw" / socket.gethostname().split(".")[0]
    (raw / "seat-raw").mkdir(parents=True)
    env = dict(PATH=f"{tmp_path}:/usr/bin:/bin", CODEX_HOME=str(home), HOME=str(tmp_path),
               IDH_ARCHIVE_ROOT=str(tmp_path / "archive"), GIT_CONFIG_NOSYSTEM="1")

    def run(*cmd):
        return subprocess.check_output(cmd, cwd=repo, env=env, text=True).strip()

    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "Pilot")
    run("git", "config", "user.email", "test@example.com")
    run("git", "commit", "--allow-empty", "-m", "seed")
    head = run("git", "rev-parse", "HEAD")
    notes = [sys.executable, SCRIPTS / "review_notes.py"]
    rid = run(*notes, "open", "--branch", "main", "--base-ref", "main")
    tree = repo / ".claude/worktrees/review-branch-main"
    db = sqlite3.connect(home / "state_5.sqlite")
    db.executescript("""
        CREATE TABLE threads (id TEXT PRIMARY KEY, source TEXT, cwd TEXT, git_sha TEXT, originator TEXT,
            rollout_path TEXT, archived INTEGER DEFAULT 0, name TEXT, is_pinned INTEGER DEFAULT 0,
            has_user_event INTEGER DEFAULT 0, attached_thread_parent_id TEXT, first_user_message TEXT);
        CREATE TABLE thread_spawn_edges (parent_thread_id TEXT, child_thread_id TEXT);
    """)
    # Only the test double writes this private index. Mutating a parent also affects its children.
    cli = tmp_path / "codex"
    cli.write_text(f"#!{sys.executable}\n" + """
import os, sqlite3, sys
from pathlib import Path
assert sys.argv[1:3] == ["--no-daemon", "archive"]
home = Path(os.environ["CODEX_HOME"])
thread = sys.argv[3]
with (home / "calls").open("a") as out:
    print(thread, file=out)
if (home / "error").exists():
    sys.exit(9)
if (home / "noop").exists():
    sys.exit(0)
with sqlite3.connect(home / "state_5.sqlite") as db:
    for tid, path in db.execute("SELECT id, rollout_path FROM threads WHERE id=? OR id IN "
                                "(SELECT child_thread_id FROM thread_spawn_edges WHERE parent_thread_id=?)",
                                (thread, thread)).fetchall():
        target = home / "archived_sessions" / Path(path).name
        target.parent.mkdir(exist_ok=True)
        Path(path).rename(target)
        db.execute("UPDATE threads SET archived=1, rollout_path=? WHERE id=?", (str(target), tid))
""")
    cli.chmod(0o700)
    ids = {}
    paths = {}
    lines = []
    for i, seat in enumerate(("safe", "author", "child", "parent", "resumed", "live", "failed",
                              "unconfirmed", "missing", "pinned", "ambiguous", "unowned", "other")):
        tid = ids[seat] = str(uuid.uuid4())
        sid = f"20261214T001100Z-{i}"
        launch = dict(host=raw.name, child_runtime="codex", child_session=tid, seat=seat, seat_id=sid,
                      exit=int(seat == "failed"), cwd=str(tree), unit="-",
                      out=str(tree / ".panel/branch-main" / f"{seat}.seat"))
        if seat != "unowned":
            with (raw / "launches.jsonl").open("a") as log:
                print(json.dumps(launch), file=log)
                if seat == "ambiguous":
                    print(json.dumps(launch), file=log)
        if seat != "missing":
            (raw / "seat-raw" / f"{sid}-{seat}.raw").write_text(REPORT + "\n")
        status = "failed" if seat == "unconfirmed" else "ran"
        text = (f"seat: {seat} · runtime=codex · family=openai · route=mock · model=not observed · status: {status}\n"
                f"raw-output: seat={seat} · door=codex · model=mock · raw_id={sid}")
        if seat == "other":
            other = run(*notes, "open", "--branch", "main", "--base-ref", "main")
            run(*notes, "add", "answer", "--review", other, "--json", json.dumps(dict(text=text, result="REVIEWED")))
        else:
            lines.append(text)
        path = paths[seat] = home / "sessions/2026/12/14" / f"rollout-2026-12-14T00-11-00-{tid}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        source = "cli" if seat == "author" else "exec"
        meta = dict(id=tid, source=source, originator="codex_exec", cwd=str(tree), git={"commit_hash": head})
        prompt = f"You are launched headless as one seat of a gaze panel.\nReview tree: {tree}, anchored at HEAD {head}."
        turn = [dict(type="event_msg", payload=dict(type="task_started", turn_id="first")),
                dict(type="event_msg", payload=dict(type="task_complete", turn_id="first", last_agent_message=REPORT))]
        user = dict(type="response_item", payload=dict(type="message", role="user",
                                                     content=[dict(type="input_text", text=prompt)]))
        events = [dict(type="session_meta", payload=meta), turn[0], user]
        if seat != "live":
            events.append(turn[1])
        if seat == "resumed":
            events += turn
        path.write_text("".join(json.dumps(e) + "\n" for e in events))
        db.execute("INSERT INTO threads (id,source,cwd,git_sha,originator,rollout_path,is_pinned,first_user_message) "
                   "VALUES (?,?,?,?,?,?,?,?)", (tid, source, str(tree), head, "codex_exec", str(path),
                                                seat == "pinned", prompt))
    db.execute("INSERT INTO thread_spawn_edges VALUES (?,?)", (ids["parent"], ids["child"]))
    db.commit()
    run(*notes, "add", "answer", "--review", rid, "--json", json.dumps(dict(text="\n".join(lines), result="REVIEWED")))

    def invoke(*args, expected=0):
        proc = subprocess.run([sys.executable, SCRIPTS / "codex_reviews.py", *args], cwd=repo, env=env,
                              capture_output=True, text=True)
        assert proc.returncode == expected, proc.stderr + proc.stdout
        return json.loads(proc.stdout) if proc.stdout else None

    yield invoke, rid, ids, paths, home, db
    db.close()


def test_only_verified_review_is_archived_once(pilot):
    invoke, rid, ids, paths, home, db = pilot
    inventory = invoke()
    assert inventory["counts"]["eligible"] == 2  # two reviews, one eligible seat each
    assert all(row["reason"] for row in inventory["rows"])
    assert not (home / "calls").exists()
    assert not list((home.parent / "archive").rglob("*.zst"))
    before = {name: p.read_bytes() for name, p in paths.items()}
    def active():
        return {r[0] for r in db.execute("SELECT id FROM threads WHERE archived=0")}
    assert active() == set(ids.values())
    applied = invoke("--review", rid, "--apply")
    assert applied["counts"]["archived"] == 1
    assert active() == set(ids.values()) - {ids["safe"]}
    assert (home / "archived_sessions" / paths["safe"].name).read_bytes() == before["safe"]
    backup, = (home.parent / "archive").rglob("*.zst")
    assert subprocess.check_output(["zstd", "-dc", backup]) == before["safe"]
    for name in set(paths) - {"safe"}:
        assert paths[name].read_bytes() == before[name]
    invoke("--review", rid, "--apply")
    assert (home / "calls").read_text().splitlines() == [ids["safe"]]


@pytest.mark.parametrize("failure", ["error", "noop"])
def test_failed_or_false_archive_is_visible(pilot, failure):
    invoke, rid, ids, paths, home, db = pilot
    (home / failure).touch()
    report = invoke("--review", rid, "--apply", expected=1)
    assert report["counts"]["error"] == 1
    assert all(p.exists() for p in paths.values())


def test_apply_requires_scope_and_verifiable_backup(pilot):
    invoke, rid, ids, paths, home, db = pilot
    invoke("--apply", expected=2)
    invoke("--review", "unknown", "--apply", expected=2)
    (home / "error").touch()
    invoke("--review", rid, "--apply", expected=1)
    backup, = (home.parent / "archive").rglob("*.zst")
    backup.write_bytes(b"damaged")
    (home / "error").unlink()
    invoke("--review", rid, "--apply", expected=1)
    assert (home / "calls").read_text().splitlines() == [ids["safe"]]
    assert all(p.exists() for p in paths.values())


def test_raw_link_reader_accepts_unhashed_and_hashed_notes(monkeypatch):
    import codex_reviews as cr

    prefix = 'raw-output: seat=reader · door=codex · model=mock · raw_id='
    old, new = '20261214T001100Z-1', '20261214T001100Z-2'
    answer = {"kind": "answer", "text": f"{prefix}{old}\n{prefix}{new} · sha256={'b' * 64}"}
    monkeypatch.setattr(cr.review_notes, "listing_entries", lambda repo: [answer])
    _, links = cr.evidence(".")
    assert links.get(("reader", old)) == [answer]
    assert links.get(("reader", new)) == [answer]
