#!/usr/bin/env python3
"""dev-infra.py: development-infrastructure snapshot, one parseable block per repository.

    dev-infra.py [REPO ...]

Without arguments the repositories are discovered in bounded roots: ~/.agents,
~/CNRS/code/* and ~/CNRS/projets/actifs/* (override: IDH_DEV_INFRA_ROOTS, a
colon-separated list of directories or globs). A repository qualifies when its
root CITATION.cff lists the keyword `idh-infrastructure`. No inventory is stored:
discovered repositories print in stack order (STACK, by directory name, bottom
layer first), unknown names after them; repositories named on the command line
keep the order given.

Read-only apart from `git fetch --prune origin`. Counts come from git plumbing
(rev-parse, rev-list --count, merge-base --is-ancestor, status --porcelain -z).
Repositories run in parallel; every subprocess has a timeout. Anything not read
prints an explicit `NOT inspected` or named-state line, never a zero.
"""

import glob
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FORGE = Path(__file__).resolve().parents[2] / "scripts" / "forge.py"
KEYWORD = "idh-infrastructure"
DEFAULT_ROOTS = ["~/.agents", "~/CNRS/code/*", "~/CNRS/projets/actifs/*"]
# The stack, bottom up: host, forge, harness, its users.
STACK = ["padme", "git-erg", ".agents", "arena"]
FETCH_TIMEOUT = 25
READ_TIMEOUT = 15
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C")


def run(args, cwd, timeout=READ_TIMEOUT):
    """(returncode, stdout, stderr); returncode None on timeout or spawn failure."""
    try:
        done = subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return None, "", type(exc).__name__
    return done.returncode, done.stdout, done.stderr


def git(repo, *args, timeout=READ_TIMEOUT):
    return run(["git", "-C", str(repo), *args], repo, timeout)


def count_lines_z(text):
    return len([e for e in text.split("\0") if e])


def discover():
    roots = os.environ.get("IDH_DEV_INFRA_ROOTS")
    patterns = roots.split(":") if roots else DEFAULT_ROOTS
    found = []
    for pat in patterns:
        for d in sorted(glob.glob(os.path.expanduser(pat))):
            cff = Path(d) / "CITATION.cff"
            if ".claude/worktrees" in d or not cff.is_file():
                continue
            try:
                text = cff.read_text(errors="replace")
            except OSError:
                continue
            if re.search(r"^\s*-\s*" + re.escape(KEYWORD) + r"\s*$", text, re.M):
                found.append(d)
    return stack_order(found)


def stack_order(paths):
    """Sort by layer in STACK; names not in it follow, in their given order."""
    rank = {name: i for i, name in enumerate(STACK)}
    return sorted(paths, key=lambda d: rank.get(Path(d).name, len(STACK)))


def tickets_line(repo, have_main):
    if not have_main:
        return "tickets-open: NOT inspected (no origin/main)"
    rc, out, _ = git(repo, "ls-tree", "-z", "--name-only", "origin/main", "tickets/")
    if rc != 0:
        return "tickets-open: NOT inspected (git ls-tree failed)"
    names = [os.path.basename(e) for e in out.split("\0") if e]
    if not names:
        rc2, _, _ = git(repo, "cat-file", "-e", "origin/main:tickets")
        return "tickets-open: none (no tickets/ directory on origin/main)" if rc2 != 0 else "tickets-open: 0"
    open_count = sum(1 for n in names if re.match(r"^\d{4}-", n))
    return f"tickets-open: {open_count}"


def forge_line(repo):
    rc, out, _ = run([sys.executable, str(FORGE), "list", "--state", "open"], repo, READ_TIMEOUT)
    if rc == 0:
        try:
            return f"open-prs: {len(json.loads(out))}"
        except ValueError:
            return "open-prs: NOT inspected (forge answered unparseable output)"
    if rc == 3:
        return "open-prs: NOT inspected (no forge)"
    if rc == 2:
        return "open-prs: NOT inspected (forge could not look: forge CLI unavailable or signed out)"
    return f"open-prs: NOT inspected (forge call failed: {'timeout' if rc is None else 'exit ' + str(rc)})"


def worktrees(repo):
    rc, out, _ = git(repo, "worktree", "list", "--porcelain", "-z")
    if rc != 0:
        return None
    entries, cur = [], None
    for field in out.split("\0"):
        if field.startswith("worktree "):
            cur = {"path": field[9:], "branch": None, "detached": False, "prunable": False, "bare": False}
            entries.append(cur)
        elif cur is None:
            continue
        elif field.startswith("branch "):
            cur["branch"] = field[7:].removeprefix("refs/heads/")
        elif field == "detached":
            cur["detached"] = True
        elif field == "bare":
            cur["bare"] = True
        elif field.startswith("prunable"):
            cur["prunable"] = True
    return entries


def worktree_lines(repo):
    wts = worktrees(repo)
    if wts is None:
        return [], {}, ["worktrees: NOT inspected (git worktree list failed)"]
    lines, by_branch = [f"worktrees: {len(wts)}"], {}
    for wt in wts:
        path = wt["path"]
        if wt["branch"]:
            by_branch[wt["branch"]] = path
        state = []
        if not os.path.isdir(path):
            state.append("missing")
        if wt["prunable"]:
            state.append("prunable")
        if wt["detached"]:
            state.append("detached HEAD")
        if wt["bare"]:
            state.append("bare")
        if "missing" in state:
            dirty = "NOT inspected (missing)"
        else:
            rc, out, _ = git(path, "status", "--porcelain", "-z")
            dirty = str(count_lines_z(out)) if rc == 0 else "NOT inspected (status failed)"
        lines.append(f"worktree: {path} | branch={wt['branch'] or '-'} | dirty={dirty} | state={','.join(state) or 'ok'}")
    return lines, by_branch, []


def branch_lines(repo, by_branch):
    rc, out, _ = git(repo, "for-each-ref", "--format=%(refname:short)%00%(upstream)", "refs/heads")
    if rc != 0:
        return ["branches: NOT inspected (git for-each-ref failed)"]
    rows = [r.split("\0") for r in out.splitlines() if r]
    lines = [f"branches: {len(rows)}"]
    for name, upstream in rows:
        if not upstream:
            up = "none"
            n = git(repo, "rev-list", "--count", name, "--not", "--remotes")
            unpushed = n[1].strip() if n[0] == 0 else "NOT inspected"
        else:
            if git(repo, "rev-parse", "--verify", "-q", upstream)[0] == 0:
                up = upstream.removeprefix("refs/remotes/")
                n = git(repo, "rev-list", "--count", f"{upstream}..{name}")
                unpushed = n[1].strip() if n[0] == 0 else "NOT inspected"
            else:
                up = "gone"
                n = git(repo, "rev-list", "--count", name, "--not", "--remotes")
                unpushed = (n[1].strip() + " (not on any remote)") if n[0] == 0 else "NOT inspected"
        merged = git(repo, "merge-base", "--is-ancestor", name, "origin/main")[0]
        merged = {0: "yes", 1: "no"}.get(merged, "unknown")
        wt = by_branch.get(name)
        lines.append(f"branch: {name} | upstream={up} | unpushed={unpushed} | "
                     f"worktree={wt or 'none'} | merged-into-origin/main={merged}")
    return lines


def inspect(repo):
    repo = str(repo)
    head = [f"== repo {repo}"]
    rc, out, _ = git(repo, "rev-parse", "--is-inside-work-tree")
    if rc != 0 or out.strip() != "true":
        return head + ["checkout: NOT inspected (unreadable or not a git work tree)"]
    head.append(f"checkout: {repo}")
    rc, out, _ = git(repo, "status", "--porcelain", "-z")
    head.append(f"dirty: {count_lines_z(out)}" if rc == 0 else "dirty: NOT inspected (git status failed)")
    if git(repo, "remote", "get-url", "origin")[0] != 0:
        head.append("fetch: NOT fetched (no origin remote)")
    else:
        rc = git(repo, "fetch", "-q", "--prune", "origin", timeout=FETCH_TIMEOUT)[0]
        head.append("fetch: ok" if rc == 0 else
                    f"fetch: NOT fetched ({'timeout' if rc is None else 'failed'}); remote state may be stale")
    have_main = git(repo, "rev-parse", "--verify", "-q", "origin/main")[0] == 0
    if not have_main:
        head.append("origin/main: missing")
    head += [tickets_line(repo, have_main), forge_line(repo)]
    wt_lines, by_branch, wt_err = worktree_lines(repo)
    return head + wt_lines + wt_err + branch_lines(repo, by_branch)


def main(argv):
    repos = argv or discover()
    if not repos:
        print("== no repositories found: roots searched: "
              + ", ".join(os.environ.get("IDH_DEV_INFRA_ROOTS", ":".join(DEFAULT_ROOTS)).split(":")))
        return 0
    with ThreadPoolExecutor(max_workers=len(repos)) as pool:
        for lines in pool.map(inspect, repos):
            print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
