"""Ticket 1319: status and hygiene scripts read merge requests through forge.py.

On a repository with no forge (no origin remote) each answers "not inspected" or a typed
refusal, never an empty list read as "nothing open". No gh is on PATH in these tests.
"""

import importlib.util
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


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env=child_env()).stdout


def no_gh_path(tmp_path):
    """A PATH holding git, python3 and coreutils but no gh."""
    bin_dir = tmp_path / "nogh"
    bin_dir.mkdir()
    for tool in ("git", "python3", "bash", "sed", "grep", "paste", "tr", "head", "dirname", "env", "cat", "sh"):
        found = shutil.which(tool)
        if found:
            (bin_dir / tool).symlink_to(found)
    return str(bin_dir)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "T")
    (root / "tickets").mkdir()
    (root / "tickets" / "0001-x.erg").write_text("%erg 0.1\nTitle: x\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "seed")
    return root


def test_dashboard_without_gh_says_not_inspected(repo, tmp_path):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(origin)], check=True, env=child_env())
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "fetch", "-q", "origin")
    env = dict(child_env(), PATH=no_gh_path(tmp_path))
    done = subprocess.run([shutil.which("bash"), str(ROOT / "skills" / "dashboard" / "dashboard.sh")],
                          cwd=repo, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "NOT inspected" in done.stdout
    assert "== open merge requests" not in done.stdout


def test_tmp_report_references_unknown_without_forge(repo):
    report = load("tmp_report_t1319", "tmp_report.py")
    ref = report._references([{"path": "/x/.tmp/a"}], repo)
    assert ref["/x/.tmp/a"]["pull_requests"] == "unknown"


def test_project_state_no_forge_is_not_zero(repo):
    ps = load("ps_t1319", "project-state.py")
    out = ps.pr_state(repo)
    assert out["open"] is None and "no forge" in out["error"]


def test_sitrep_no_forge_is_none_not_an_empty_list(repo, monkeypatch):
    sitrep = load("sitrep_t1319", "raid-sitrep.py")
    monkeypatch.chdir(repo)
    assert sitrep.open_prs() is None


# Ticket 1657: the development-infrastructure dashboard helper.
DEV_INFRA = ROOT / "skills" / "dashboard" / "dev-infra.py"


def run_dev_infra(*repos, path=None, cwd=None):
    env = dict(child_env(), PATH=path) if path else child_env()
    done = subprocess.run([sys.executable, str(DEV_INFRA), *map(str, repos)], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_dev_infra_positive_control_dirty_unpushed_and_orphan_branch(repo, tmp_path):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(origin)], check=True, env=child_env())
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "fetch", "-q", "origin")
    git(repo, "branch", "--set-upstream-to=origin/main", "main")
    git(repo, "switch", "-q", "-c", "unpushed")
    (repo / "f").write_text("x")
    git(repo, "add", "f")
    git(repo, "commit", "-q", "-m", "ahead")
    git(repo, "switch", "-q", "main")
    git(repo, "branch", "orphan")
    (repo / "dirty.txt").write_text("d")
    out = run_dev_infra(repo, path=no_gh_path(tmp_path))
    assert "dirty: 1" in out
    assert "tickets-open: 1" in out
    assert "open-prs: NOT inspected (forge could not look" in out
    assert "branch: unpushed | upstream=none | unpushed=1 | worktree=none" in out
    assert "branch: orphan | upstream=none | unpushed=0 | worktree=none" in out
    assert f"branch: main | upstream=origin/main | unpushed=0 | worktree={repo}" in out


def test_dev_infra_unreadable_repository_is_not_inspected(tmp_path):
    out = run_dev_infra(tmp_path / "nowhere")
    assert "checkout: NOT inspected" in out


def test_dev_infra_no_origin_says_so(repo, tmp_path):
    out = run_dev_infra(repo, path=no_gh_path(tmp_path))
    assert "fetch: NOT fetched (no origin remote)" in out
    assert "origin/main: missing" in out
    assert "tickets-open: NOT inspected (no origin/main)" in out
    assert "open-prs: NOT inspected (no forge)" in out


def test_dev_infra_discovers_by_keyword_in_bounded_roots(repo, tmp_path):
    (repo / "CITATION.cff").write_text("keywords:\n  - idh-infrastructure\n")
    other = tmp_path / "other"
    other.mkdir()
    (other / "CITATION.cff").write_text("keywords:\n  - something\n")
    env = dict(child_env(), IDH_DEV_INFRA_ROOTS=f"{tmp_path}/*")
    done = subprocess.run([sys.executable, str(DEV_INFRA)], env=env, capture_output=True, text=True, timeout=120)
    assert f"== repo {repo}" in done.stdout
    assert str(other) not in done.stdout


def test_dev_infra_prints_stack_top_down_by_layer_keyword(tmp_path):
    for name, kw in (("hw", "idh-layer-1"), ("app", "idh-layer-4"), ("mid", "idh-layer-2"), ("none", "")):
        (tmp_path / name).mkdir()
        extra = f"  - {kw}\n" if kw else ""
        (tmp_path / name / "CITATION.cff").write_text("keywords:\n  - idh-infrastructure\n" + extra)
    env = dict(child_env(), IDH_DEV_INFRA_ROOTS=f"{tmp_path}/*")
    done = subprocess.run([sys.executable, str(DEV_INFRA)], env=env, capture_output=True, text=True, timeout=120)
    heads = [line for line in done.stdout.splitlines() if line.startswith("== repo ")]
    assert heads == [f"== repo {tmp_path}/{n}" for n in ("app", "mid", "hw", "none")]


def test_dev_infra_discovery_skips_linked_worktrees(repo, tmp_path):
    (repo / "CITATION.cff").write_text("keywords:\n  - idh-infrastructure\n")
    git(repo, "add", "CITATION.cff")
    git(repo, "commit", "-q", "-m", "cff")
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "-q", str(linked), "-b", "side")
    env = dict(child_env(), IDH_DEV_INFRA_ROOTS=f"{tmp_path}/*")
    done = subprocess.run([sys.executable, str(DEV_INFRA)], env=env, capture_output=True, text=True, timeout=120)
    heads = [line for line in done.stdout.splitlines() if line.startswith("== repo ")]
    assert heads == [f"== repo {repo}"]


def test_dev_infra_detached_worktree_and_gone_upstream(repo, tmp_path):
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(origin)], check=True, env=child_env())
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "push", "-q", "origin", "main:topic")
    git(repo, "fetch", "-q", "origin")
    git(repo, "branch", "topic", "--track", "origin/topic")
    git(origin, "branch", "-q", "-D", "topic")
    detached = tmp_path / "det"
    git(repo, "worktree", "add", "-q", "--detach", str(detached))
    out = run_dev_infra(repo, path=no_gh_path(tmp_path))
    assert "upstream=gone" in out
    assert f"worktree: {detached} | branch=- | dirty=0 | state=detached HEAD" in out


def test_dev_infra_repository_without_tickets_directory_says_so(tmp_path):
    root = tmp_path / "bare"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "T")
    (root / "a").write_text("a")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "seed")
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(root), str(origin)], check=True, env=child_env())
    git(root, "remote", "add", "origin", str(origin))
    out = run_dev_infra(root, path=no_gh_path(tmp_path))
    assert "no tickets/ directory" in out
