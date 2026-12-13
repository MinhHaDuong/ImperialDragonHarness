#!/usr/bin/env python3
"""Per-project state probe. JSON on stdout, exit 0 always."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from git_utils import _default_branch
from session_scratch import scan as _scratch_scan
from tmp_report import disk_readings as _disk_readings, disk_warnings as _disk_warnings

THRESHOLD_HOURS = 12.0
# Orphan session directories reported per run. The count and the total are
# always exact; the list is a sample for the human-readable line, and the sweep
# recomputes its own list anyway.
SCRATCH_ORPHAN_SAMPLE = 20

# Budgets for run(): git/erg porcelain probes are subsecond, but a test suite
# is not (check-fast: ~805 tests, ~2 min on this machine). The 30 s default
# fit the probes and silently timed out every --tests run, reporting
# "fail"/"timeout" for suites that pass (2026-09-28 healthcheck); test runs
# pass their own budget.
PROBE_TIMEOUT = 30
# Fallback only: the caller that owns the outer wall-clock limit passes its own
# budget with --tests-timeout (ticket 1493); no constant here tracks that limit.
TEST_TIMEOUT = 300
# Exit code run() reports for a timed-out subprocess (the `timeout(1)` value).
TIMEOUT_RC = 124


def run(args, cwd, timeout=PROBE_TIMEOUT):
    try:
        return subprocess.run(
            args, capture_output=True, text=True, check=False, cwd=cwd, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        import sys

        print(f"WARNING: subprocess timed out: {args}", file=sys.stderr)
        return subprocess.CompletedProcess(
            args=args, returncode=TIMEOUT_RC, stdout="", stderr="timeout"
        )


def git_state(project):
    branch_r = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], project)
    branch = branch_r.stdout.strip() if branch_r.returncode == 0 else None

    porcelain = run(["git", "status", "--porcelain"], project)
    clean = porcelain.returncode == 0 and porcelain.stdout.strip() == ""
    dirty_files = (
        [line.strip() for line in porcelain.stdout.splitlines() if line.strip()]
        if not clean
        else []
    )

    lr = run(["git", "rev-list", "--left-right", "--count", "HEAD...@{u}"], project)
    ahead, behind = 0, 0
    upstream = False  # an unresolvable @{u} is not "0/0 synced"
    if lr.returncode == 0:
        parts = lr.stdout.strip().split()
        if len(parts) == 2:
            ahead, behind = int(parts[0]), int(parts[1])
            upstream = True

    log_r = run(
        ["git", "log", "--since=12 hours ago", "--format=%H\t%ct\t%s"],
        project,
    )
    now = time.time()
    recent_commits = []
    for line in log_r.stdout.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            h, ct, subject = parts
            try:
                age_minutes = int((now - int(ct)) / 60)
            except ValueError:
                age_minutes = -1
            recent_commits.append(
                {"hash": h[:8], "subject": subject, "age_minutes": age_minutes}
            )

    return {
        "branch": branch,
        "clean": clean,
        "dirty_files": dirty_files,
        "ahead": ahead,
        "behind": behind,
        "upstream": upstream,
        "diverged": ahead > 0 and behind > 0,
        "recent_commits": recent_commits,
    }


HOUSEKEEPING_MARKER = "molt-last-run"


def _marker_epoch(project):
    """mtime of the git-common-dir marker a commit-less molt touches, or None.

    The common dir is shared by every worktree and survives the housekeeping
    worktree's removal; a molt with nothing to commit leaves no commit to date.
    """
    r = run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], project
    )
    if r.returncode != 0 or not r.stdout.strip():
        return None
    try:
        return int((Path(r.stdout.strip()) / HOUSEKEEPING_MARKER).stat().st_mtime)
    except OSError:
        return None


def housekeeping_state(project):
    br = run(["git", "branch", "--list", "claude/housekeeping-*"], project)
    branches = [
        line.strip().lstrip("* ") for line in br.stdout.splitlines() if line.strip()
    ]
    hk_branch = branches[0] if branches else None

    log_r = run(["git", "log", "--grep=housekeeping", "-1", "--format=%ct"], project)
    ts_raw = log_r.stdout.strip()
    last_ts = None
    age_hours = None
    epochs = []
    if ts_raw:
        try:
            epochs.append(int(ts_raw))
        except ValueError:
            pass
    marker = _marker_epoch(project)
    if marker is not None:
        epochs.append(marker)
    if epochs:
        try:
            epoch = max(epochs)
            last_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))
            age_hours = round((time.time() - epoch) / 3600, 1)
        except ValueError:
            pass

    if hk_branch:
        state = "tidying"
    elif last_ts is None or (age_hours is not None and age_hours > THRESHOLD_HOURS):
        state = "needed"
    else:
        state = "clean"

    return {
        "state": state,
        "branch": hk_branch,
        "last_housekeeping_ts": last_ts,
        "age_hours": age_hours,
    }


def _scan_top_level_tickets(tickets_dir):
    """Scan tickets/*.erg (non-recursive — tickets/closed/ is excluded).

    Returns (open_count, closed_unarchived_ids). A .erg file sitting directly in
    tickets/ with a `Closed:` header is a closed ticket that was never archived
    into tickets/closed/. Current erg moves files on close; older erg left them
    at top level for a later archive call. This check still catches a missed
    archive from an older binary or a manually edited ticket. It is a narrow
    structural check, not the full `erg check` folder/header warning.
    """
    open_count = 0
    closed_unarchived = []
    for f in sorted(tickets_dir.glob("*.erg")):
        text = f.read_text(errors="replace")
        if any(line.startswith("Closed:") for line in text.splitlines()[:10]):
            closed_unarchived.append(f.stem.split("-")[0])
        else:
            open_count += 1
    return open_count, closed_unarchived


def ticket_state(project):
    tickets_dir = project / "tickets"
    if not tickets_dir.is_dir():
        return {
            "ready": None,
            "open": None,
            "ready_ids": [],
            "closed_unarchived": [],
            "error": "no tickets/ directory",
        }

    # The project's vendored binary first: it reads the format the project's
    # tickets use, where an older erg on PATH reports false violations.
    vendored = project / "tickets/erg"
    if vendored.is_file() and os.access(vendored, os.X_OK):
        erg_bin = str(vendored)
    else:
        erg_bin = shutil.which("erg") or str(vendored)

    try:
        r = run([erg_bin, "ready", "--json", str(tickets_dir)], project)
        if r.returncode != 0:
            return {
                "ready": None,
                "open": None,
                "ready_ids": [],
                "closed_unarchived": [],
                "error": f"erg failed: {r.stderr.strip()}",
            }
        ready_list = json.loads(r.stdout)
    except FileNotFoundError:
        open_count, closed_unarchived = _scan_top_level_tickets(tickets_dir)
        return {
            "ready": None,
            "open": open_count,
            "ready_ids": [],
            "closed_unarchived": closed_unarchived,
            "error": "erg not found",
        }

    ready_ids = [t["id"] for t in ready_list]
    open_count, closed_unarchived = _scan_top_level_tickets(tickets_dir)

    return {
        "ready": len(ready_ids),
        "open": open_count,
        "ready_ids": ready_ids,
        "closed_unarchived": closed_unarchived,
    }


def branch_state(project):
    default = _default_branch(project)

    local_r = run(["git", "branch", "--format=%(refname:short)"], project)
    remote_r = run(["git", "branch", "-r", "--format=%(refname:short)"], project)

    local = [b.strip() for b in local_r.stdout.splitlines() if b.strip()]
    remote = [b.strip() for b in remote_r.stdout.splitlines() if b.strip()]
    non_default = [b for b in local if b != default]

    def _count(branch):
        r = run(["git", "rev-list", "--count", f"{default}..{branch}"], project)
        try:
            return int(r.stdout.strip())
        except ValueError:
            return 0

    if non_default:
        with ThreadPoolExecutor(max_workers=min(8, len(non_default))) as pool:
            counts = list(pool.map(_count, non_default))
    else:
        counts = []

    details = [
        {"name": b, "commits_beyond_default": c} for b, c in zip(non_default, counts)
    ]

    return {"local": local, "remote": remote, "details": details}


def worktree_state(project):
    r = run(["git", "worktree", "list", "--porcelain"], project)
    if r.returncode != 0:
        return []

    worktrees: list[dict] = []
    current: dict = {}
    for line in r.stdout.splitlines():
        if not line:
            if current:
                worktrees.append(current)
                current = {}
        elif line.startswith("worktree "):
            current["path"] = line[9:]
        elif line.startswith("HEAD "):
            current["head"] = line[5:][:8]
        elif line.startswith("branch "):
            current["branch"] = line[7:].removeprefix("refs/heads/")
        elif line == "locked":
            current["locked"] = True
            current["lock_reason"] = ""
        elif line.startswith("locked "):
            current["locked"] = True
            current["lock_reason"] = line[7:]
        elif line == "detached":
            current["branch"] = None
        elif line == "bare":
            current["bare"] = True
    if current:
        worktrees.append(current)

    return worktrees


_MAKE_TARGETS = ("check-fast", "check", "test")


def _pick_runner(project):
    """(argv, runner name) the project declares, else (None, None).

    Order: Makefile target (check-fast, check, test), then `uv run pytest` when
    uv.lock or pyproject.toml exists and uv is on PATH, then bare pytest, then
    npm. Bare pytest in a uv project fails collection on missing dependencies.
    """
    makefile = project / "Makefile"
    if makefile.exists():
        content = makefile.read_text(errors="replace")
        for target in _MAKE_TARGETS:
            if re.search(rf"^{re.escape(target)}\s*:", content, re.M):
                return ["make", target], "make"
    pyproject = (project / "pyproject.toml").exists()
    if pyproject or (project / "setup.py").exists() or (project / "uv.lock").exists():
        if (pyproject or (project / "uv.lock").exists()) and shutil.which("uv"):
            frozen = ["--frozen"] if (project / "uv.lock").exists() else []
            return ["uv", "run", *frozen, "pytest", "--tb=no", "-q"], "uv"
        return ["pytest", "--tb=no", "-q"], "pytest"
    if (project / "package.json").exists():
        return ["npm", "test"], "npm"
    return None, None


def test_state(project, budget=TEST_TIMEOUT):
    # Yawn relies on the project's clean-checkout test-target contract. Check
    # here, immediately before runner selection, rather than reuse an older
    # git_state snapshot collected by another thread.
    status = run(["git", "status", "--porcelain"], project)
    if status.returncode != 0:
        return {"runner": "none", "status": "skip", "detail": "git status unreadable"}
    if status.stdout.strip():
        return {"runner": "none", "status": "skip", "detail": "dirty tree"}
    argv, runner = _pick_runner(project)
    if argv is None:
        return {"runner": "none", "status": "skip", "detail": "no test runner detected"}
    try:
        r = run(argv, project, timeout=budget)
    except FileNotFoundError:
        return {"runner": runner, "status": "skip", "detail": f"{argv[0]} not found"}
    if r.returncode == TIMEOUT_RC and r.stderr.strip() == "timeout":
        return {"runner": runner, "status": "timeout", "detail": f"timeout after {budget}s"}
    lines = r.stdout.strip().splitlines() or r.stderr.strip().splitlines()
    return {
        "runner": runner,
        "status": "pass" if r.returncode == 0 else "fail",
        "detail": lines[-1] if lines else "",
    }


def hooks_state(project):
    """Stale-hook-in-worktree trap (ticket 0260). A ``core.hooksPath`` inside
    the working tree resolves to an absolute path under the MAIN checkout, so
    every worktree runs the main checkout's hooks — a merged hook fix takes
    effect only once the main checkout's working tree carries it. Report drift
    between the working-tree hooks and the tracked default branch. Advisory
    only; silent when hooksPath is unset or lives under the git dir."""
    silent = {"hooks_path": None, "in_worktree": False, "stale_files": []}
    r = run(["git", "config", "core.hooksPath"], project)
    hooks_path = r.stdout.strip() if r.returncode == 0 else ""
    if not hooks_path:
        return silent

    top_r = run(["git", "rev-parse", "--show-toplevel"], project)
    if top_r.returncode != 0:
        return silent
    top = Path(top_r.stdout.strip())
    git_r = run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], project
    )
    git_dir = Path(git_r.stdout.strip()) if git_r.returncode == 0 else top / ".git"
    abs_hooks = Path(hooks_path)
    if not abs_hooks.is_absolute():
        abs_hooks = top / hooks_path

    def _under(child, parent):
        try:
            child.relative_to(parent)
            return True
        except ValueError:
            return False

    if _under(abs_hooks, git_dir) or not _under(abs_hooks, top):
        return {**silent, "hooks_path": hooks_path}

    rel = abs_hooks.relative_to(top).as_posix()
    default = _default_branch(project)
    diff = run(["git", "diff", "--name-only", f"origin/{default}", "--", rel], project)
    if diff.returncode != 0:
        return {
            "hooks_path": rel,
            "in_worktree": True,
            "stale_files": [],
            "error": f"cannot diff against origin/{default}: {diff.stderr.strip()[:80]}",
        }
    return {
        "hooks_path": rel,
        "in_worktree": True,
        "stale_files": [ln.strip() for ln in diff.stdout.splitlines() if ln.strip()],
    }


ERG_PIN_FILE = Path(__file__).resolve().parent / "erg-pin"
_LEGACY_BLOCK = re.compile(r"# --- git-erg --- begin\n(.*?)# --- git-erg --- end", re.S)
_ERG_PATH = re.compile(r"(?<![\w./-])(tickets/[\w./-]*erg)(?![\w./-])")


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _erg_vs_pin(path, pin):
    """pinned | drifted | n/a (no binary, or no pin to compare with)."""
    if not pin or not path or not Path(path).is_file():
        return "n/a"
    try:
        return "pinned" if _sha256_file(path) == pin["sha256"] else "drifted"
    except OSError:
        return "n/a"


def erg_state(project):
    """Optional git-erg pin report (ticket 1479). Everything absent is "n/a";
    only a present erg differing from the pin, a dead core.hooksPath, or a
    legacy per-clone pre-commit block (superseded, or naming a missing path)
    is a finding. Advisory only."""
    pin = None
    try:
        kv = dict(
            ln.split("=", 1)
            for ln in ERG_PIN_FILE.read_text().splitlines()
            if "=" in ln and not ln.startswith("#")
        )
        if kv.get("sha256"):
            pin = {"sha256": kv["sha256"].strip(), "rev": kv.get("rev", "").strip()}
    except OSError:
        pass
    project = Path(project)
    out = {
        "pin": pin,
        "tickets_erg": _erg_vs_pin(project / "tickets" / "erg", pin),
        "path_erg": _erg_vs_pin(shutil.which("erg"), pin),
        "claims": (project / "tickets" / ".claims").is_dir(),
        "hooks_path_dead": None,
        "legacy_block": None,
    }
    hp = run(["git", "config", "core.hooksPath"], project)
    hooks_path = hp.stdout.strip() if hp.returncode == 0 else ""
    hook_dirs = []
    if hooks_path:
        d = Path(hooks_path).expanduser()
        d = d if d.is_absolute() else project / d
        out["hooks_path_dead"] = not d.is_dir()
        hook_dirs.append(d)
    gc = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], project)
    if gc.returncode == 0:
        hook_dirs.append(Path(gc.stdout.strip()) / "hooks")
    for d in hook_dirs:
        hook = d / "pre-commit"
        try:
            text = hook.read_text()
        except OSError:
            continue
        m = _LEGACY_BLOCK.search(text)
        if not m:
            continue
        superseded = "# >>> erg managed >>>" in text
        dead = sorted({p for p in _ERG_PATH.findall(m.group(1)) if not (project / p).exists()})
        if superseded or dead:
            out["legacy_block"] = {"file": str(hook), "superseded": superseded, "dead_paths": dead}
            break
    out["findings"] = [
        f
        for f, hit in (
            ("tickets_erg drifted", out["tickets_erg"] == "drifted"),
            ("path_erg drifted", out["path_erg"] == "drifted"),
            ("hooksPath dead", out["hooks_path_dead"] is True),
            ("legacy block", out["legacy_block"] is not None),
        )
        if hit
    ]
    return out


def session_scratch_state(project):
    """Host-level session scratch usage and orphan directories (ticket 0854).

    The only collector that is not about the repo: session scratch directories
    live under the user's temp root and are shared by every project, but they
    are what kills the Bash tool when the temp filesystem fills, so the
    yawn reads them here rather than growing a second probe. `project` is
    accepted for the collector signature and deliberately unused.
    """
    del project
    state = _scratch_scan()
    sample = state["orphans"][:SCRATCH_ORPHAN_SAMPLE]
    return {
        **state,
        "orphans": sample,
        "orphans_truncated": len(state["orphans"]) > len(sample),
    }


def disk_space_state(project):
    """Warn at healthcheck time when temporary or home storage is nearly full."""
    del project
    readings = _disk_readings()
    warnings = _disk_warnings(readings)
    return {"readings": readings, "warnings": warnings, "status": "warn" if warnings else "ok"}


def pr_state(project):
    """Open requests through the forge adapter (ticket 1319). No forge: open None, never an empty all-clear."""
    import forge
    try:
        rows = forge.get_forge_listing(cwd=str(project)).list_requests("open", None, 50)
    except forge.ForgeRefusal as exc:
        return {"open": None, "items": [], "error": f"forge unavailable: {str(exc)[:80]}"}
    if rows is forge.NOOP:
        return {"open": None, "items": [], "error": "not inspected: no forge"}
    items = [{"number": p["number"], "title": p["title"], "branch": p["branch"]} for p in rows]
    return {"open": len(items), "items": items}


def state_fingerprint(project):
    """Hash of the repository state a yawn report describes: HEAD, working
    tree, refs and worktrees. Branch names and molt's own housekeeping-<date>
    branch are left out (claude/housekeeping-* stays: yawn check 8 reads it), so molt's step-1 branch cut alone does not change it; a
    fetch that moved a ref, a commit, an edit or a removed worktree does."""
    parts = []
    for args in (
        ["git", "rev-parse", "HEAD"],
        ["git", "status", "--porcelain"],
        ["git", "for-each-ref", "--format=%(objectname) %(refname)"],
        ["git", "worktree", "list", "--porcelain"],
    ):
        r = run(args, project)
        if r.returncode != 0:
            return None
        parts.append(r.stdout)
    # A linked sweep adds a whole porcelain record, including its lock.
    # Only normalize our own record when the primary is still clean.
    primary, *linked = parts[3].rstrip("\n").split("\n\n")
    for record in linked:
        lines = record.splitlines()
        if (lines[0] == f"worktree {Path(project).resolve()}"
                and any(re.fullmatch(r"branch refs/heads/housekeeping-\d{8}", line) for line in lines)
                and any(line.startswith("locked molt housekeeping ") for line in lines)):
            original = primary.splitlines()[0].removeprefix("worktree ")
            status = run(["git", "status", "--porcelain"], original)
            if status.returncode or status.stdout:
                return None
            linked.remove(record)
            parts[3] = "\n\n".join([primary, *linked]) + "\n\n"
            break
    parts[2] = "".join(
        line + "\n"
        for line in parts[2].splitlines()
        if not line.split(" ", 1)[-1].startswith("refs/heads/housekeeping-")
    )
    parts[3] = "".join(
        line + "\n"
        for line in parts[3].splitlines()
        if not line.startswith("branch ")
    )
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:16]


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Per-project state probe. JSON on stdout, exit 0 always."
    )
    parser.add_argument("path", help="Project path")
    parser.add_argument(
        "--tests", action="store_true", help="Run test suite (may be slow)"
    )
    parser.add_argument(
        "--tests-timeout",
        type=int,
        default=TEST_TIMEOUT,
        metavar="SECONDS",
        help="Budget for the test run; the caller sets it below its own outer limit",
    )
    parser.add_argument(
        "--fingerprint",
        action="store_true",
        help="Print only the state fingerprint (fast; molt compares it)",
    )
    args = parser.parse_args()

    project = Path(args.path).expanduser().resolve()

    if args.fingerprint:
        print(state_fingerprint(project) or "unavailable")
        return

    out = {"path": str(project), "fingerprint": state_fingerprint(project)}

    collectors: dict = {
        "git": git_state,
        "housekeeping": housekeeping_state,
        "tickets": ticket_state,
        "branches": branch_state,
        "worktrees": worktree_state,
        "hooks": hooks_state,
        "erg": erg_state,
        "prs": pr_state,
        "session_scratch": session_scratch_state,
        "disk_space": disk_space_state,
    }

    with ThreadPoolExecutor(max_workers=len(collectors)) as pool:
        futures = {key: pool.submit(fn, project) for key, fn in collectors.items()}
        for key, future in futures.items():
            try:
                out[key] = future.result()
            except Exception as e:
                out[key] = {"error": repr(e)}

    if args.tests:
        try:
            out["tests"] = test_state(project, args.tests_timeout)
        except Exception as e:
            out["tests"] = {"error": repr(e)}
    else:
        out["tests"] = {
            "runner": "none",
            "status": "skip",
            "detail": "pass --tests to include",
        }

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
