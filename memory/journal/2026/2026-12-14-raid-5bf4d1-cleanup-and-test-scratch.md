# Raid 5bf4d1 on worktree cleanup and test scratch

PR #2743 filed tickets 1664 and 1665 after raid e18451. Both passed their first gate and landed in #2744 and #2745.

In a disposable repository on the project filesystem, Git 2.53.0 visited the tracked files and ignored `.venv` before an ignored `.tmp` containing a mode-000 directory with a file. With no worker running, `git worktree remove` exited 255, dropped registration, and left only `.tmp`. In a fixture under `/tmp`, the listing started with `.tmp` and tracked files survived the same error. A writable control there exited 0 and removed the tree. The file sets differed across the trials.

PR #2744 checks visible process working directories before unlocking. A waiting shell in the target kept the lock. The idle control used a subshell that replaced itself with the lander. The local red-team process failed to connect. The review used the behavioral tests, and an independent gate checked both registered and unregistered failure states.

PR #2745 moved the gate's temporary parent and test scratch outside repositories. With two pytest workers, an in-repository `--basetemp` produced exit 4 and left a marker intact. The local reviewer returned a report without a confirmed model identity. A narrow invocation exposed an import error in `test_actor_model_reuses_attribution_vocabulary` that also reproduced at b1280344. The affected and full suites passed.

The after-merge suite went from 4058 passes on b1280344 to 4063 on 989e06d1 and 4076 on 81bfebd8, each with three skips. The last run also passed 191 adherence tests.
