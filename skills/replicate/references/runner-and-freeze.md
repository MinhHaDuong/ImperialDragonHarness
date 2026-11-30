# Runner and freeze evidence

## Runner provenance

Start from the recorded author environment and untouched deposited files.
Suppose an entry script expects its input under a fixed directory. An external
wrapper can map that directory to the verified input tree inside the isolated
runner and send output to a separate writable directory. Preserve the source
and data hashes. Record the original path, actual path, mapping direction,
read/write mode, wrapper path and SHA-256, exact command, runtime version,
dependencies, and resulting log in the rerun record. Verify that the executed
script and input bytes still match the deposit. A change to sample selection,
estimation, or other scientific logic falls outside a path repair.

If the package omits the interpreter, distinguish package contents from runner
availability. With an authorized, suitably licensed interpreter supplied by
the execution environment, record its source, version, and differences from
the author environment. Running the original script with that interpreter
and only the path mapping is an original-language run of the author's code.
Record actual completion or failure. A wrapper cannot supply a missing
interpreter. When no authorized compatible interpreter is available, record
the blocked native route and its evidence. A separately authorized port is
a translation: retain the port's code and hash, executed environment,
equivalence evidence, and limits under [assessment](assessment.md). A port's
result belongs to the translation even when both routes use the same inputs.

## Preserving a freeze through rebase

At freeze time, record the original commit OID, artifact path and SHA-256 in
the evidence ledger. Before rebasing the working branch, create a uniquely
named retention tag pointing to that commit. Keep the tag for the evidence
lifetime. For handoff, retain the tag and its reachable history in an authorized
repository or archival Git bundle. Verify that the receiving copy resolves the
tag to the recorded OID and reproduces the recorded digest. Check sharing
rights over the reachable history before transferring it. A local tag survives
branch cleanup but cannot by itself survive loss of its repository.

This example runs in a **fresh, empty scratch directory** with Git and
`sha256sum`. All payloads are synthetic. The independent base change causes
the ordinary rebase to rewrite the freeze commit on the working branch.

```sh
set -eu
git init -q -b main
git config user.name Example
git config user.email example@invalid.example
git commit -q --allow-empty -m 'Initialize example'
git switch -qc analysis
printf 'target=12\n' > targets.txt
git add targets.txt
git commit -qm 'Freeze synthetic target'
original=$(git rev-parse HEAD)
sha256sum targets.txt > expected.sha256
git tag freeze/example-v1 "$original"
git switch -q main
git commit -q --allow-empty -m 'Advance base'
git switch -q analysis
git rebase main
test "$(git rev-parse HEAD)" != "$original"
test "$(git rev-parse 'refs/tags/freeze/example-v1^{commit}')" = "$original"
git show "$original:targets.txt" > targets.txt
sha256sum -c expected.sha256
git show HEAD:targets.txt > targets.txt
sha256sum -c expected.sha256
printf 'target=13\n' > targets.txt
if sha256sum -c expected.sha256; then exit 1; fi
```

Both committed versions must pass the recorded byte check. The deliberately
altered working copy must fail it. A changed commit OID alone says nothing
about changed artifact bytes. If the rebased artifact differs, retain the
original evidence and document the change separately.
