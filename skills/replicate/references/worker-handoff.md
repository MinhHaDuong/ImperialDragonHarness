# Worker handoff inspection

Read when the skill's § Within-stage execution dispatched workers. Before integration, stop
the worker and inspect its actual Git-visible changes:

```bash
python3 "$IDH_ROOT/scripts/replicate_handoff.py" --repo "$WORKER_TREE" --base "$DISPATCH_COMMIT" --folder "$REPO_RELATIVE_FOLDER"
```

A rejection requires correcting the handoff; unavailable inspection blocks
integration. Private frozen rows such as `robustness/<check>/rows.csv` are
allowed. This lint measures committed, staged, unstaged, and nonignored untracked
paths, including deletion and both rename endpoints. It checks canonical
destinations and folder containment; it cannot observe ignored files, writes
outside Git, discarded runtime writes, or changing files after inspection.
Actual isolation and destination review before dispatch remain required.
Manual alternative: at additional review cost, enumerate those same change sets
against the dispatch commit, with rename detection disabled; inspect nonignored
untracked paths and symlink targets, verify folder containment, and reject any
canonical destination change or unreadable evidence. Preserve the reviewed path
list and disposition before the coordinator integrates private evidence.
