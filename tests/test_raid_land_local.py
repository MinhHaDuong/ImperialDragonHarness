"""Ticket 1275: raid_land.py lands a branch with no forge (design D3 of 1252), under the real
main-update guard in enforce mode, on temp repositories only."""

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from child_env import child_env

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("raid_land_local", SCRIPTS / "raid_land.py")
assert spec and spec.loader
rl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rl)
import forge  # noqa: E402


def env():
    e = {k: v for k, v in child_env().items() if not k.startswith("GIT_")}
    e.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C",
             GIT_AUTHOR_NAME="F", GIT_AUTHOR_EMAIL="f@example.invalid",
             GIT_COMMITTER_NAME="F", GIT_COMMITTER_EMAIL="f@example.invalid")
    return e


def git(cwd, *args, check=True):
    p = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=env())
    if check and p.returncode != 0:
        raise AssertionError(f"git {args}: {p.stderr}")
    return p.stdout.strip()


def make_repo(tmp_path, monkeypatch, remote: bool, check_argv=("true",)):
    """work: main checked out, hook enforcing; wt: linked worktree on branch feat with one commit."""
    for k, v in env().items():
        monkeypatch.setenv(k, v)
    for k in [k for k in os.environ if k.startswith("GIT_") and k not in env()]:
        monkeypatch.delenv(k)
    monkeypatch.setenv("PATH", os.environ["PATH"].replace(str(Path.home() / ".local/bin"), ""))
    work = tmp_path / "work"
    git(tmp_path, "init", "-q", "-b", "main", str(work))
    (work / "hooks").mkdir()
    shutil.copy2(ROOT / "hooks" / "reference-transaction", work / "hooks" / "reference-transaction")
    (work / "scripts").mkdir()
    shutil.copy2(SCRIPTS / "merge-gate.py", work / "scripts" / "merge-gate.py")
    (work / ".merge-gate.json").write_text(
        '{"gate":"on","scope":"t","checks":[{"name":"c","argv":%s}]}' % str(list(check_argv)).replace("'", '"'))
    (work / "a.txt").write_text("a\n")
    git(work, "add", "-A")
    git(work, "commit", "-qm", "base")
    origin = tmp_path / "origin.git"
    if remote:
        git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
        git(work, "remote", "add", "origin", str(origin))
        git(work, "push", "-q", "origin", "main")
    git(work, "config", "core.hooksPath", "hooks")
    git(work, "config", "idh.mainGuard", "enforce")
    git(work, "config", "idh.afterMerge", "off")
    wt = tmp_path / "wt"
    git(work, "worktree", "add", "-q", "-b", "feat", str(wt), "main")
    (wt / "b.txt").write_text("b\n")
    git(wt, "add", "b.txt")
    git(wt, "commit", "-qm", "feat")
    return work, wt, origin


def land(wt, ruled=None, claims=(), out=None, do_cleanup=False):
    out = [] if out is None else out
    fg = forge.NoneForge(str(wt))
    code = rl.land(fg, "branch:feat base=main", ruled or git(wt, "rev-parse", "HEAD"), "main", wt,
                   do_cleanup=do_cleanup, out=out.append, ruled_claims=list(claims))
    return code, out


def test_gated_merge_with_no_remote_lands_pinned_and_reads_back(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    tip = git(wt, "rev-parse", "HEAD")
    code, out = land(wt)
    assert code == 0, out
    assert git(work, "rev-parse", "main^2") == tip
    assert (work / "b.txt").exists()  # the checked-out main followed the ref
    assert git(work, "status", "--porcelain") == ""
    assert git(work, "rev-parse", "refs/notes/gate")  # the record is where the guard reads it
    assert any(line.startswith("no remote:") for line in out)
    back = forge.NoneForge(str(wt))
    assert back.read_back("branch:feat base=main") == f"MERGED {tip} -"
    assert back.merged_at("branch:feat base=main")


def test_gated_merge_pushes_main_to_the_remote(tmp_path, monkeypatch):
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    tip = git(wt, "rev-parse", "HEAD")
    code, out = land(wt)
    assert code == 0, out
    assert git(origin, "rev-parse", "main^2") == tip
    assert git(origin, "rev-parse", "main") == git(work, "rev-parse", "main")


def test_main_not_checked_out_moves_by_compare_and_swap(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    git(work, "switch", "-q", "--detach")
    tip = git(wt, "rev-parse", "HEAD")
    code, out = land(wt)
    assert code == 0, out
    assert git(work, "rev-parse", "main^2") == tip


def test_failing_gate_check_refuses_and_main_stays(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False, check_argv=("false",))
    before = git(work, "rev-parse", "main")
    with pytest.raises(rl.Refusal):
        land(wt)
    assert git(work, "rev-parse", "main") == before


def test_merge_without_a_gate_record_is_refused_by_the_guard(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    before = git(work, "rev-parse", "main")
    fg = forge.NoneForge(str(wt))
    with pytest.raises(forge.MergeRefused):
        fg.merge("branch:feat base=main", git(wt, "rev-parse", "HEAD"), auto=False)
    assert git(work, "rev-parse", "main") == before
    assert fg.read_back("branch:feat base=main").startswith("OPEN ")


def test_merge_is_pinned_to_the_head_oid(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    old_tip = git(wt, "rev-parse", "HEAD")
    (wt / "c.txt").write_text("c\n")
    git(wt, "add", "c.txt")
    git(wt, "commit", "-qm", "more")
    with pytest.raises(forge.MergeRefused, match="pinned"):
        forge.NoneForge(str(wt)).merge("branch:feat base=main", old_tip, auto=False)


def test_head_beyond_the_ruled_tip_refuses(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    ruled = git(wt, "rev-parse", "HEAD")
    (wt / "c.py").write_text("print(1)\n")
    git(wt, "add", "c.py")
    git(wt, "commit", "-qm", "unreviewed code")
    before = git(work, "rev-parse", "main")
    with pytest.raises(rl.Refusal, match="more than bookkeeping"):
        land(wt, ruled=ruled)
    assert git(work, "rev-parse", "main") == before


def test_claimed_ticket_must_be_closed_on_the_branch(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    (wt / "tickets").mkdir()
    (wt / "tickets" / "1275-x.erg").write_text("%erg 0.1\nTitle: x\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-qm", "work\n\nTicket: tickets/1275-x.erg")
    ruled = git(wt, "rev-parse", "HEAD")
    before = git(work, "rev-parse", "main")
    with pytest.raises(rl.Refusal, match="not closed on the branch"):
        land(wt, ruled=ruled, claims=["1275"])
    assert git(work, "rev-parse", "main") == before


def test_local_base_behind_origin_refuses(tmp_path, monkeypatch):
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(origin), str(other))
    (other / "z").write_text("z\n")
    git(other, "add", "z")
    git(other, "commit", "-qm", "elsewhere")
    git(other, "push", "-q", "origin", "main")
    with pytest.raises(rl.Refusal, match="differs from origin"):
        land(wt)


def test_local_base_ahead_of_origin_refuses(tmp_path, monkeypatch):
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    git(work, "config", "idh.mainGuard", "off")
    (work / "unreviewed").write_text("u\n")
    git(work, "add", "unreviewed")
    git(work, "commit", "-qm", "unpushed local main")
    git(work, "config", "idh.mainGuard", "enforce")
    before = git(origin, "rev-parse", "main")
    with pytest.raises(rl.Refusal, match="differs from origin"):
        land(wt)
    assert git(origin, "rev-parse", "main") == before


def test_failed_push_after_the_move_is_exit_6_not_a_remerge(tmp_path, monkeypatch):
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    hook = origin / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nwhile read o n r; do [ \"$r\" = refs/heads/main ] && exit 1; done\nexit 0\n")
    hook.chmod(0o755)
    tip = git(wt, "rev-parse", "HEAD")
    out = []
    code = rl.main_land(forge.NoneForge(str(wt)), "branch:feat base=main", tip, [], "main", wt, out.append)
    assert code == rl.UNKNOWN
    assert any("push failed" in line for line in out)
    assert git(work, "rev-parse", "main^2") == tip  # moved locally, reported, never re-merged


def test_remote_base_deleted_refuses_and_is_not_recreated(tmp_path, monkeypatch):
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    git(work, "push", "-q", "origin", "main:spare")
    git(origin, "update-ref", "-d", "refs/heads/main")  # a plain fetch does not prune the cached origin/main
    with pytest.raises(rl.Refusal, match="cannot read origin/main"):
        land(wt)
    assert git(origin, "rev-parse", "--verify", "-q", "refs/heads/main", check=False) == ""


def test_cli_with_origin_and_no_gh_refuses_cleanly(tmp_path, monkeypatch, capsys):
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    bindir = tmp_path / "nogh"
    bindir.mkdir()
    (bindir / "git").symlink_to(shutil.which("git"))
    monkeypatch.setenv("PATH", str(bindir))
    monkeypatch.chdir(work)
    assert rl.main(["7", "--ruled-head", "-", "--ruled-claims", "-"]) == rl.REFUSED
    assert "origin remote and gh is not available" in capsys.readouterr().err


# --- ticket 1299: the review evidence reaches origin before the merge -------------

import review_notes  # noqa: E402


def _open(wt, branch="feat"):
    rid = review_notes.open_review(str(wt), branch, "main")
    req = [e for e in review_notes.all_entries(str(wt))
           if e["kind"] == "request" and e["review_id"] == rid][0]
    return rid, req


def _reject(origin, pattern):
    hook = origin / "hooks" / "pre-receive"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f"#!/bin/sh\nwhile read o n r; do case \"$r\" in {pattern}) exit 1;; esac; done\nexit 0\n")
    hook.chmod(0o755)


def _remote_refs(origin, *patterns):
    return git(origin, "for-each-ref", "--format=%(objectname) %(refname)", *patterns)


def test_landing_pushes_review_notes_and_head_before_the_merge(tmp_path, monkeypatch):
    monkeypatch.setenv("IDH_REVIEW_BACKOFF", "0")
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    rid, req = _open(wt)
    tip = git(wt, "rev-parse", "HEAD")
    code, out = land(wt)
    assert code == 0, out
    assert git(origin, "rev-parse", "refs/notes/review") == git(wt, "rev-parse", "refs/notes/review")
    assert git(origin, "rev-parse", f"refs/review-heads/{rid}/{req['request_id']}") == tip
    assert any(line.startswith("review notes pushed:") for line in out)


def _rebased_review_without_head(wt):
    """A review opened, the branch rebased (amend), a new review requested, its head ref lost."""
    _open(wt)
    git(wt, "commit", "-q", "--amend", "-m", "feat rebased")
    rid, req = _open(wt)
    git(wt, "update-ref", "-d", f"refs/review-heads/{rid}/{req['request_id']}")
    return rid, req


def test_landing_restores_a_missing_review_head_from_notes(tmp_path, monkeypatch):
    monkeypatch.setenv("IDH_REVIEW_BACKOFF", "0")
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    rid, req = _rebased_review_without_head(wt)
    ref = f"refs/review-heads/{rid}/{req['request_id']}"
    tip = git(wt, "rev-parse", "HEAD")
    code, out = land(wt)
    assert code == 0, out
    assert git(wt, "rev-parse", ref) == tip == req["head"]
    assert git(origin, "rev-parse", ref) == tip


def test_landing_still_refuses_when_the_review_head_commit_is_gone(tmp_path, monkeypatch):
    monkeypatch.setenv("IDH_REVIEW_BACKOFF", "0")
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    rid, req = _open(wt)
    ref = f"refs/review-heads/{rid}/{req['request_id']}"
    git(wt, "update-ref", "-d", ref)
    git(wt, "reset", "-q", "--hard", "main")
    git(wt, "reflog", "expire", "--expire=now", "--all")
    git(wt, "gc", "-q", "--prune=now")
    with pytest.raises(review_notes.Refusal, match="commit is gone"):
        rl.review_notes.push_for_landing(str(wt), "feat")
    assert _remote_refs(origin, "refs/review-heads/") == ""


def test_landing_refuses_on_a_rejected_notes_push_and_does_not_merge(tmp_path, monkeypatch):
    monkeypatch.setenv("IDH_REVIEW_BACKOFF", "0")
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    _open(wt)
    _reject(origin, "refs/notes/review")
    before = (git(work, "rev-parse", "main"), git(origin, "rev-parse", "main"))
    out = []
    code = rl.main_land(forge.NoneForge(str(wt)), "branch:feat base=main", git(wt, "rev-parse", "HEAD"),
                        [], "main", wt, out.append)
    assert code == rl.REFUSED
    assert (git(work, "rev-parse", "main"), git(origin, "rev-parse", "main")) == before
    assert git(work, "rev-parse", "--verify", "-q", "main^2", check=False) == ""


def test_landing_refuses_on_a_rejected_review_head_push(tmp_path, monkeypatch):
    monkeypatch.setenv("IDH_REVIEW_BACKOFF", "0")
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    _open(wt)
    _reject(origin, "refs/review-heads/*")
    before = (git(work, "rev-parse", "main"), git(origin, "rev-parse", "main"))
    out = []
    code = rl.main_land(forge.NoneForge(str(wt)), "branch:feat base=main", git(wt, "rev-parse", "HEAD"),
                        [], "main", wt, out.append)
    assert code == rl.REFUSED
    assert (git(work, "rev-parse", "main"), git(origin, "rev-parse", "main")) == before
    assert git(work, "rev-parse", "--verify", "-q", "main^2", check=False) == ""


def test_unit_without_notes_pushes_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("IDH_REVIEW_BACKOFF", "0")
    work, wt, origin = make_repo(tmp_path, monkeypatch, remote=True)
    git(wt, "branch", "other")
    review_notes.open_review(str(wt), "other", "main")
    code, out = land(wt)
    assert code == 0, out
    assert _remote_refs(origin, "refs/notes/review", "refs/notes/origin/", "refs/review-heads/") == ""


def test_landing_without_notes_leaves_fetch_config_untouched(tmp_path, monkeypatch):
    # The push step itself (raid_land step 5a): the forge's read-only resolve runs earlier and is not under test.
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=True)
    before = git(work, "config", "--get-all", "remote.origin.fetch")
    assert rl.review_notes.push_for_landing(str(wt), "feat") == []
    assert git(work, "config", "--get-all", "remote.origin.fetch") == before
    assert subprocess.run(["git", "-C", str(work), "fetch", "origin"], capture_output=True,
                          env=env()).returncode == 0


# --- ticket 1307: an F2 landing reads the attribution block from notes -----------------------

def test_f2_landing_reads_a_recorded_review_as_ok(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    writer = ("writer: step=execute · runtime=claude-code · model=anthropic/claude-opus-5-5"
              " · effort=not-stated · route=opus · independence=not-stated")
    reviewer = ("reviewer: step=review · seat=a · runtime=codex · model=openai/gpt-6-luna"
                " · effort=not-stated · route=headless · independence=not-stated · status: ran")
    rid = rl.attribution_record.record_writer(str(wt), writer, "branch:feat", base_ref="main")
    review_notes.add(str(wt), "answer", rid, {"run_id": "gz-1", "result": "REVIEWED", "seats": "panel",
                                              "coverage": {"scope": "full"}, "attribution": [reviewer],
                                              "text": "x"})
    code, out = land(wt)
    assert code == 0, out
    assert "attribution: ok" in out


def test_f2_landing_without_a_review_reads_missing_and_still_lands(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    code, out = land(wt)
    assert code == 0, out
    assert "attribution: not derivable: review (none on notes)" in out
    assert out.count("attribution: not derivable: review (none on notes)") == 1


# --- ticket 1512: --cleanup keeps a merged worktree that holds another registered worktree ------

def _ignore_worktrees(work):
    """As ticket 1495 does in a real clone: /.claude/worktrees/ is ignored through info/exclude."""
    exclude = Path(git(work, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "info" / "exclude"
    exclude.parent.mkdir(exist_ok=True)
    with exclude.open("a") as f:
        f.write("/.claude/worktrees/\n")


def test_cleanup_keeps_a_merged_worktree_holding_another_worktree(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    _ignore_worktrees(work)
    inner = wt / ".claude" / "worktrees" / "inner"
    git(wt, "worktree", "add", "-q", "-b", "inner", str(inner), "main")
    (inner / "wip.txt").write_text("uncommitted\n")
    code, out = land(wt, do_cleanup=True)
    assert code == 0, out
    assert git(work, "rev-parse", "main^2")  # the merge still landed
    assert (inner / "wip.txt").read_text() == "uncommitted\n"
    assert wt.is_dir()
    assert git(work, "rev-parse", "--verify", "-q", "feat", check=False)
    kept = [line for line in out if line.startswith("cleanup skipped:")]
    assert len(kept) == 1 and str(inner.resolve()) in kept[0], out


def test_cleanup_removes_a_merged_worktree_holding_only_ignored_files(tmp_path, monkeypatch):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    exclude = Path(git(work, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "info" / "exclude"
    exclude.parent.mkdir(exist_ok=True)
    exclude.write_text("*.cache\n")
    (wt / "x.cache").write_text("disposable\n")
    code, out = land(wt, do_cleanup=True)
    assert code == 0, out
    assert not wt.exists()
    assert git(work, "rev-parse", "--verify", "-q", "feat", check=False) == ""
    assert any(line.startswith("cleaned ") for line in out), out


@pytest.mark.parametrize("busy", ["worker", "shell", None])
def test_cleanup_from_target_respects_another_process(tmp_path, monkeypatch, busy):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    _ignore_worktrees(work)
    scratch = wt / ".claude" / "worktrees" / "measurement"
    scratch.mkdir(parents=True)
    git(work, "worktree", "lock", "--reason", "hunt fixture", str(wt))
    # An exec leaves only the lander in the target. An enclosing shell
    # that still has work to do there must keep its cwd too.
    launch = 'cd "$1" && shift && ' + ('"$@"; exit $?' if busy == "shell" else 'exec "$@"')
    with subprocess.Popen(["sleep", "60"], cwd=scratch if busy == "worker" else work) as worker:
        try:
            result = subprocess.run(
                ["bash", "-c", launch, "_", str(wt), sys.executable,
                 str(SCRIPTS / "raid_land.py"), "branch:feat base=main", "--ruled-head",
                 git(wt, "rev-parse", "HEAD"), "--ruled-claims", "-", "--cleanup"],
                cwd=work, env=env(), capture_output=True, text=True, timeout=30)
            assert result.returncode == 0, result
            assert git(work, "rev-parse", "main^2")
            listing = git(work, "worktree", "list", "--porcelain")
            if busy:
                assert wt.is_dir(), result.stdout
                assert (wt / "b.txt").read_text() == "b\n"
                assert f"worktree {wt}" in listing and "locked hunt fixture" in listing
                assert "live process" in result.stdout
            else:
                assert not wt.exists() and f"worktree {wt}" not in listing
        finally:
            worker.terminate()


@pytest.mark.parametrize("partial", [True, False])
def test_cleanup_reports_failed_removal(tmp_path, monkeypatch, partial):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    git(work, "worktree", "lock", "--reason", "hunt fixture", str(wt))
    real_git = rl.git

    def fail_remove(cwd, *args):
        if args[:2] != ("worktree", "remove"):
            return real_git(cwd, *args)
        if partial:
            assert real_git(cwd, *args).returncode == 0
            (wt / ".tmp").mkdir(parents=True)  # remnants after failed deletion
        return subprocess.CompletedProcess(args, 1, "", "permission denied")

    monkeypatch.setattr(rl, "git", fail_remove)
    monkeypatch.chdir(wt)
    code, out = land(wt, do_cleanup=True)
    assert code == 0 and git(work, "rev-parse", "main^2")
    assert git(work, "rev-parse", "feat")
    listing = git(work, "worktree", "list", "--porcelain")
    if partial:
        assert f"worktree {wt}" not in listing and (wt / ".tmp").is_dir()
        assert "unregistered" in out[-1] and "inspect" in out[-1], out[-1]
    else:
        assert (wt / "b.txt").exists() and "locked hunt fixture" in listing
        assert "registered" in out[-1], out[-1]
    assert "permission denied" in out[-1]


@pytest.mark.parametrize("entry", [
    "2026-12-19T10:10Z reviewer note filed from arena smelt-20261219 (detail)",
    "2026-11-13T11:41Z reviewer filed from climate-finance-het, landing of #2154 #2160 #2166",
])
def test_local_foreign_filing_requires_review(tmp_path, monkeypatch, entry):
    work, wt, _ = make_repo(tmp_path, monkeypatch, remote=False)
    base = git(work, "rev-parse", "main")
    (wt / "tickets").mkdir()
    (wt / "tickets/1675-x.erg").write_text(
        f"--- log ---\n{entry}\n"
        "--- body ---\nProposal\n")
    git(wt, "add", "tickets")
    git(wt, "commit", "-qm", "file")
    with pytest.raises(rl.Refusal, match="1675"):
        land(wt)
    assert git(work, "rev-parse", "main") == base
