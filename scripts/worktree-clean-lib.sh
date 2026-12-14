#!/usr/bin/env bash
set -euo pipefail
# Sourced by worktree-gc.sh and worktree-exit-preflight.sh: one definition of
# what a worktree may hold and still be removed without losing work.
#
# The residue rule is git's own (ticket 1500): `git worktree remove` without
# --force refuses modified, staged and untracked files and deletes ignored
# ones, so plain status (no --ignored) is the residue. A git-ignored file is
# disposable in every project, a root .venv or build/ included when the
# project or the venv ignores it; an unignored one is untracked work.
#
# worktree_residue <path> prints every status entry, one per line.
# --untracked-files=all names each lost file instead of folding an untracked
# directory into one entry; --no-optional-locks keeps the status from
# rewriting the index, which would restart the tree's idle clock.
# Returns 1 when git cannot answer (an unreadable tree is never "clean").
worktree_residue() {
    local out
    out=$(git -C "$1" --no-optional-locks status --porcelain=v1 \
        --untracked-files=all 2>/dev/null) || return 1
    [ -z "$out" ] || printf '%s\n' "$out"
    return 0
}

# ownerless_tree_clean <path>: true when worktree_residue finds nothing.
ownerless_tree_clean() {
    local residue
    residue=$(worktree_residue "$1") || return 1
    [ -z "$residue" ]
}

# worktree_nested <path>: prints "nested worktree: <path>" for every other
# registered worktree lying inside <path>, dirty or not (no recursion into its
# state). `/.claude/worktrees/` is ignored (ticket 1495), so status calls the
# outer tree clean while `git worktree remove` deletes the inner one with its
# uncommitted work, which is not an ignored file (7eacadd2). Paths are
# canonical and matched on "<tree>/", so /x/a never matches /x/ab.
# Returns 1 when git cannot answer.
worktree_nested() {
    local tree list line wt
    tree=$(cd -P "$1" 2>/dev/null && pwd -P) || return 1
    list=$(git -C "$1" worktree list --porcelain 2>/dev/null) || return 1
    while IFS= read -r line; do
        case "$line" in
            "worktree "*)
                wt=$(cd -P "${line#worktree }" 2>/dev/null && pwd -P) || continue
                case "$wt/" in
                    "$tree/"?*) printf 'nested worktree: %s\n' "$wt" ;;
                esac ;;
        esac
    done <<<"$list"
    return 0
}

# Liveness rail: snapshot every live process's cwd once (Linux /proc), on the
# first removal candidate — a quiet repo never pays for it. One python3 call
# for all entries, not one fork per process: a host with ~10k processes spent
# ~20 s in the per-process loop. Links it cannot read (other users' entries,
# kernel threads) are skipped and the remaining rails still apply.
# NUL-separated so a newline in a path cannot split an entry. It returns fully
# resolved paths, so candidates are realpath'd before comparison.
declare -a live_cwds=()
live_cwds_loaded=0
load_live_cwds() {
    [ "$live_cwds_loaded" -eq 1 ] && return 0
    live_cwds_loaded=1
    # Not `readlink /proc/[0-9]*/cwd`: uutils readlink stops at the first
    # unreadable link (/proc/1/cwd sorts first), so the batch returned no
    # cwd at all and the live-session rail saw nothing (2026-10-23).
    mapfile -d '' -t live_cwds < <(python3 -I -c '
import glob, os, sys
for link in glob.glob("/proc/[0-9]*/cwd"):
    try:
        sys.stdout.write(os.readlink(link) + "\0")
    except OSError:
        pass
' 2>/dev/null || true)
}

# After load_live_cwds, print the reason to retain a live tree. A scan
# must at least see its own process. An unreadable scan is a separate error.
worktree_activity() {
    local tree lc
    if [ "${#live_cwds[@]}" -eq 0 ]; then
        echo "live-cwd scan read nothing — cannot rule out an active session"
        return 1
    fi
    tree=$(realpath "$1") || { echo "cannot resolve worktree path"; return 1; }
    for lc in "${live_cwds[@]}"; do
        case "$lc" in
            "$tree"|"$tree"/*)
                echo "live process cwd inside — active session"
                return 0 ;;
        esac
    done
    return 0
}
