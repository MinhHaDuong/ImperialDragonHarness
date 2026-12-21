"""Harness lifecycle on one machine: `idh install | check | status | sync` (0987).

The operator's command, not the runtimes': hooks and skills keep calling
scripts by path. adapters/projections.json is the one list of links, so
install creates exactly what check verifies (and retires the links it
once created that the manifest no longer declares, and prunes dangling
links to harness skills that are gone), and the launch validator
(scripts/validate-projections.py) supplies the per-entry verdict. Links are
built from the structured `path`/`target` fields only; the free-form
`installer` text is display, never executed. Stdlib only, Python 3.12.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _validator():
    spec = importlib.util.spec_from_file_location(
        "validate_projections", REPO / "scripts" / "validate-projections.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


V = _validator()


def root() -> Path:
    """Return the checkout containing this module, independent of install path."""
    return REPO


def entries(runtime=None):
    return V.load_entries(REPO / "adapters" / "projections.json", runtime)


def report(kind, detail, repair) -> None:
    print(f"  {kind}: {detail}\n    repair: {repair}", file=sys.stderr)


def install_links() -> int:
    """Create each absent entry; leave correct ones; refuse anything else."""
    rc = 0
    receipt = Path(os.environ.get("XDG_STATE_HOME") or Path(os.environ["HOME"]) / ".local/state") / "idh/links.json"
    try:
        owned = json.loads(receipt.read_text()) if receipt.exists() else {}
        if not isinstance(owned, dict):
            raise ValueError("link receipt must be an object")
    except (OSError, ValueError) as exc:
        report("REFUSED", f"{receipt}: {exc}", "inspect the link receipt")
        return 1
    declared = set()
    for entry in entries():
        base = root()
        path, target = V.expand(entry["path"], base), V.expand(entry["target"], base)
        declared.add(path)
        try:
            # Only an unchanged link created by a previous install can be
            # refreshed after relocation. Foreign links remain untouched.
            if path.is_symlink() and owned.get(str(path)) == os.readlink(path):
                if V.check_entry(entry, base):
                    replacement = path.with_name(path.name + ".idh-link-tmp")
                    replacement.symlink_to(os.path.relpath(target, path.parent))
                    try:
                        os.replace(replacement, path)
                    finally:
                        replacement.unlink(missing_ok=True)
                    owned[str(path)] = os.readlink(path)
                    print(f"installed: {path} -> {target}")
            if entry.get("registration") == "hooks":
                rc |= register_settings(entry, path, target)
                continue
            if not path.is_symlink() and not path.exists():
                if not entry["required"] and V.resolved(target) is None:
                    continue  # optional, and nothing to point at on this machine
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(os.path.relpath(target, path.parent))
                owned[str(path)] = os.readlink(path)
                print(f"installed: {path} -> {target}")
                continue
        except OSError as exc:  # e.g. a regular file where a parent dir belongs
            report("REFUSED", f"{path}: {exc}", "inspect the path, then rerun idh install")
            rc = 1
            continue
        problem = V.check_entry(entry, base)
        if problem:
            report(*problem)
            rc = 1
    rc |= install_bin(owned, declared, entries())
    rc |= retire_stale(owned, declared)
    rc |= prune_dangling(skill_roots())
    try:
        receipt.parent.mkdir(parents=True, exist_ok=True)
        _replace(receipt, (json.dumps(owned, indent=2) + "\n").encode(), 0o600)
    except OSError as exc:
        report("REFUSED", f"{receipt}: {exc}", "make the state directory writable and rerun install")
        rc = 1
    return rc


def install_bin(owned: dict, declared: set[Path], manifest: list) -> int:
    """Link each curated bin/ command into ~/.local/bin under its own name (1249).

    A command the manifest already links (under any name) is skipped. A name
    that is taken, by anything but our own link, or that resolves on PATH to
    another command, is refused and named; the rest still install.
    """
    rc = 0
    base = root()
    dest = Path(os.environ["HOME"]) / ".local/bin"
    taken = {V.expand(e["target"], base) for e in manifest}
    for src in sorted((base / "bin").iterdir()):
        if not src.is_file() or not os.access(src, os.X_OK) or src in taken:
            continue
        path = dest / src.name
        declared.add(path)
        rel = os.path.relpath(src, dest)
        if path.is_symlink() and os.readlink(path) == rel:
            owned[str(path)] = rel
            continue
        if path.is_symlink() and owned.get(str(path)) == os.readlink(path):
            tmp = path.with_name(path.name + ".idh-link-tmp")  # relocated: refresh our own link
            try:
                tmp.unlink(missing_ok=True)  # a crash leftover must not block the refresh
                tmp.symlink_to(rel)
                os.replace(tmp, path)
            except OSError as exc:
                report("REFUSED", f"{path}: {exc}", "inspect the path, then rerun idh install")
                rc = 1
                continue
            finally:
                tmp.unlink(missing_ok=True)
            owned[str(path)] = rel
            print(f"installed: {path} -> {src}")
            continue
        other = path if (path.is_symlink() or path.exists()) else shutil.which(src.name)
        if other and not path.is_symlink() and Path(other).resolve() == src.resolve():
            other = None  # bin/ itself is on PATH: the hit is our own source
        if other:
            report("REFUSED", f"{path}: name collides with existing command {other}",
                   f"rename bin/{src.name} or remove the existing command, then rerun idh install")
            rc = 1
            continue
        try:
            dest.mkdir(parents=True, exist_ok=True)
            path.symlink_to(rel)
        except OSError as exc:
            report("REFUSED", f"{path}: {exc}", "inspect the path, then rerun idh install")
            rc = 1
            continue
        owned[str(path)] = rel
        print(f"installed: {path} -> {src}")
    return rc


def retire_stale(owned: dict, declared: set[Path]) -> int:
    """Remove links install created that the manifest no longer declares.

    A deleted skill drops out of the `children` expansion and a retired
    projection out of the manifest; either way the receipt still holds the
    link, so it would otherwise dangle or shadow for good. Only a link whose
    text is unchanged since install wrote it, and which points into this
    checkout, is removed. A link edited or replaced since then is no longer
    ours: it leaves the receipt and stays put. Another checkout's link, and
    a receipt path that is the same file as a declared one (HOME spelled
    another way), keep both the link and the record.
    """
    rc = 0
    here = root()
    ids = set()
    for path in declared:
        try:
            st = path.lstat()
        except OSError:
            continue
        ids.add((st.st_dev, st.st_ino))
    for key in sorted(set(owned) - {str(p) for p in declared}):
        path = Path(key)
        try:
            st = path.lstat()
            if (st.st_dev, st.st_ino) in ids:
                continue  # declared under another spelling: keep its record
            text = os.readlink(path) if path.is_symlink() else None
        except OSError:
            text = None  # gone: nothing left to remove
        if text is not None and text == owned[key]:
            points_to = Path(os.path.normpath(Path(os.path.realpath(path.parent)) / text))
            if not points_to.is_relative_to(here):
                continue  # another checkout's link: its own install decides
            try:
                path.unlink()
            except OSError as exc:
                report("REFUSED", f"{path}: {exc}", "remove the retired link by hand")
                rc = 1
                continue
            print(f"retired: {path} (no longer declared)")
        del owned[key]
    return rc


def skill_roots() -> list[Path]:
    """The skills roots the manifest fills with one link per harness skill."""
    return sorted({
        V.expand(e["path"], root())
        for e in json.loads((REPO / "adapters" / "projections.json").read_text())["entries"]
        if e.get("children") is True and e["target"] == "$IDH_ROOT/skills"
    })


def _points_into_harness_skills(link: Path) -> bool:
    """Does this link's text end in ``.agents/skills/<link name>``?

    A foreign checkout (``~/code/arena/skills/arena``) shares the bare
    ``skills/<name>`` tail, so the harness's own ``.agents/skills/<name>`` is
    required, wherever that checkout was. Matching the tail rather than any
    substring keeps ``.agents/skills/x/sub`` or a link whose name differs from
    its target out of the sweep.
    """
    parts = Path(os.path.normpath(os.readlink(link))).parts
    return parts[-3:] == (".agents", "skills", link.name)


def prune_dangling(roots: list[Path]) -> int:
    """Remove links in the skills roots whose harness skill no longer exists.

    Moved from perch (ticket 1128) so the plain install runs it: retire_stale
    only knows links the receipt recorded, and `idh uninstall skill` cannot
    name a skill that left the repo. Shape-based, never the receipt: only a
    dangling link into ``.agents/skills/<same name>``, whose unlinking destroys
    nothing. Foreign dangling links and live links stay. A link that cannot be
    removed does not stop the sweep; each one is reported.
    """
    rc = 0
    for skills_root in roots:
        if not skills_root.is_dir():
            continue
        for entry in sorted(skills_root.iterdir()):
            if entry.is_symlink() and not entry.exists() and _points_into_harness_skills(entry):
                was = os.readlink(entry)
                try:
                    entry.unlink(missing_ok=True)  # gone meanwhile (a concurrent install): done
                except OSError as exc:
                    report("REFUSED", f"could not prune dangling link {entry}: {exc}", "remove it by hand")
                    rc = 1
                    continue
                print(f"pruned dangling link {entry} -> {was}")
    return rc


def _plugin_link_ready() -> bool:
    """The adapter plugin is a working hook source: the manifest's
    claude-code link resolves to this checkout's adapter AND the payload is
    intact. Resolution alone proves the switch, not the source — with a
    broken payload the settings hooks are the only working guards left, so
    removal must refuse (round-3 red-team finding). The payload predicate
    mirrors adapter_payload_ready in adapter-claude-code-activate.sh;
    the link path is looked up in the manifest, never hardcoded."""
    for entry in entries("claude"):
        if entry["target"].endswith("/adapters/claude-code"):
            link = V.expand(entry["path"], root())
            target = V.expand(entry["target"], root())
            try:
                if link.resolve(strict=True) != target.resolve(strict=True):
                    return False
            except (OSError, RuntimeError):
                return False
            return all(
                (
                    (target / ".claude-plugin" / "plugin.json").is_file(),
                    (target / "hooks" / "hooks.json").is_file(),
                    (target / "bin" / "idh-hook").is_file(),
                    os.access(target / "bin" / "idh-hook", os.X_OK),
                )
            )
    return False


def register_settings(entry, path, target) -> int:
    """Merge hook registrations without replacing runtime configuration."""
    try:
        if path.is_symlink():
            # A legacy link to the exact template is already registered. Never
            # write through it: that would edit the checkout or a foreign file.
            problem = V.check_entry(entry, root())
            if problem:
                report(*problem)
                return 1
            return 0
        if path.exists() and not os.access(path, os.W_OK):
            raise PermissionError(f"{path} is not writable; left as it is")
        old = path.read_bytes() if path.exists() else b"{}"
        actual = json.loads(old)
        wanted = json.loads(target.read_text())
        if V.managed_hooks(wanted):
            V.merge_hooks(actual, wanted)
            hooks_message = f"installed: runtime hooks in {path}"
        else:
            # Absence mode (0887 activation): the harness hooks moved to the
            # adapter plugin; remove ours from the live file instead of
            # adding them, or every guard fires twice. Removal is
            # command-granular: an operator command grouped into the same
            # block (Claude Code's /hooks UI groups by matcher) survives;
            # only the harness's own commands go. Everything else in the
            # file stays untouched.
            stale = V.harness_hooks(actual, root())
            if stale and not _plugin_link_ready():
                # Never strand the machine on zero guards: if the plugin
                # link is missing or broken, the settings hooks are the only
                # source left. Leave them firing and say so — the check
                # names the state until the link is repaired.
                report(
                    "REFUSED",
                    f"{path}: stale harness hooks left in place — the adapter "
                    "plugin link is missing or broken, and removing them "
                    "would leave zero guards",
                    "rerun idh install after repairing the plugin link "
                    "(~/.claude/skills/claude-code)",
                )
                return 1
            removed = 0
            for event, blocks in list(actual.get("hooks", {}).items()):
                kept = []
                for block in blocks:
                    survivors = [
                        h for h in block.get("hooks", [])
                        if not V._harness_script(h.get("command", ""), root())
                    ]
                    removed += len(block.get("hooks", [])) - len(survivors)
                    if survivors:
                        kept.append({**block, "hooks": survivors})
                if kept:
                    actual["hooks"][event] = kept
                else:
                    actual["hooks"].pop(event)
            if not actual.get("hooks"):
                actual.pop("hooks", None)
            hooks_message = (
                f"installed: removed {removed} stale harness hook(s) from {path} "
                "(they live in the adapter plugin now)"
            ) if removed else ""
        if "claude" in entry["runtimes"]:
            status = actual.get("statusLine")
            if status == {"type": "command", "command": "$HOME/.idh/scripts/statusline.sh"}:
                actual["statusLine"] = wanted["statusLine"]
            actual.setdefault("statusLine", wanted["statusLine"])
            env = actual.setdefault("env", {})
            if not isinstance(env, dict):
                raise ValueError("env must be an object")
            home = Path(os.environ["HOME"])
            if env.get("BASH_ENV") in (str(home / ".idh/scripts/bash-env.sh"), "$HOME/.idh/scripts/bash-env.sh"):
                env.pop("BASH_ENV")
            if env.get("UV_ENV_FILE") == str(home / ".idh/.env"):
                env.pop("UV_ENV_FILE")
            env.setdefault("BASH_ENV", str(home / ".local/lib/idh/bash-env.sh"))
            wanted_perms = wanted.get("permissions", {})
            perms = actual.setdefault("permissions", {})
            if not isinstance(perms, dict):
                raise ValueError("permissions must be an object")
            # Union, never replace: Claude Code appends "don't ask again"
            # rules to this file, and an operator's own rules must survive.
            for key in ("allow", "deny", "ask", "additionalDirectories"):
                rules = perms.get(key, [])
                missing = [r for r in wanted_perms.get(key, []) if r not in rules]
                if missing:
                    perms[key] = [*rules, *missing]
            if "defaultMode" in wanted_perms:
                perms.setdefault("defaultMode", wanted_perms["defaultMode"])
            if not perms:
                actual.pop("permissions")
        if json.loads(old) == actual:
            return 0
        path.parent.mkdir(parents=True, exist_ok=True)
        mode = path.stat().st_mode & 0o7777 if path.exists() else 0o600
        if path.exists():
            _backup(path, old, mode)
        _replace(path, (json.dumps(actual, indent=2) + "\n").encode(), mode)
        print(hooks_message or f"installed: runtime settings in {path}")
        return 0
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        report("REFUSED", f"{path}: {exc}", "inspect runtime settings, then rerun idh install")
        return 1


def check(runtime=None) -> int:
    failures = [p for e in entries(runtime) if (p := V.check_entry(e, root()))]
    for problem in failures:
        report(*problem)
    stale = check_runtime_rules()
    print(f"idh check: {len(failures)} broken" if failures or stale else "idh check: ok")
    return 1 if failures or stale else 0


BEGIN, END = b"# >>> Imperial Dragon Harness loader", b"# <<< Imperial Dragon Harness loader"


def _span(text: bytes):
    """(start, end) offsets of the one marked block, None when absent; raises
    ValueError when the markers do not delimit exactly one block."""
    start = text.find(BEGIN)
    if start < 0:
        return None
    end = text.find(END, start)
    if end < 0:
        raise ValueError("begin marker without an end marker")
    stop = text.find(b"\n", end)
    stop = len(text) if stop < 0 else stop + 1
    if text.find(BEGIN, stop) >= 0:
        raise ValueError("more than one loader block")
    return start, stop


def _fill(fd: int, data: bytes, mode: int) -> None:
    """Set `mode` (the source's, never wider), write every byte, fsync."""
    os.fchmod(fd, mode)
    view = memoryview(data)
    while view:  # os.write may write less than asked
        view = view[os.write(fd, view):]
    os.fsync(fd)


def _write_new(path: Path, fd: int, data: bytes, mode: int) -> None:
    """Fill a freshly created file; on any failure remove it, since a
    partial copy of ~/.bashrc may hold secrets."""
    try:
        try:
            _fill(fd, data, mode)
        finally:
            os.close(fd)
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def _backup(dest: Path, data: bytes, mode: int) -> Path:
    """O_EXCL with a counter: two installs in one second keep both copies."""
    stem = dest.with_name(f"{dest.name}.idh-bak-{time.strftime('%Y%m%dT%H%M%S')}")
    for n in range(1000):
        path = stem if n == 0 else stem.with_name(f"{stem.name}.{n}")
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            continue
        _write_new(path, fd, data, mode)
        return path
    raise FileExistsError(f"no free backup name beside {stem}")


def _replace(dest: Path, data: bytes, mode: int) -> None:
    """Atomic rewrite: a unique 0600 temp file beside dest, filled, renamed
    over; any failure removes the temp file."""
    prefix = "." + dest.name.lstrip(".") + ".idh-tmp-"  # hidden, never "..bashrc"
    fd, name = tempfile.mkstemp(dir=dest.parent, prefix=prefix)
    tmp = Path(name)
    _write_new(tmp, fd, data, mode)
    try:
        os.replace(tmp, dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def install_loader() -> int:
    """Splice scripts/bashrc-loader.sh into ~/.bashrc between its markers,
    proving every byte outside them unchanged (padme, 2026-09-29). Bytes, not
    text: CRLF and non-UTF-8 lines must survive as they are. A symlinked
    ~/.bashrc is rewritten at its target."""
    rc_file = Path(os.environ["HOME"]) / ".bashrc"
    try:
        return _splice(Path(os.path.realpath(rc_file)))
    except OSError as exc:
        print(f"idh: loader NOT installed: {exc}", file=sys.stderr)
        return 1


def _splice(dest: Path) -> int:
    block = (REPO / "scripts" / "bashrc-loader.sh").read_bytes()
    exists = dest.exists() or dest.is_symlink()
    if exists and not os.access(dest, os.W_OK):
        raise PermissionError(f"{dest} is not writable; left as it is")
    old = dest.read_bytes() if exists else b""
    mode = dest.stat().st_mode & 0o7777 if exists else 0o600
    manual = (f"  remove the old harness loader block(s) from {dest} by hand "
              f"(each ends at `|| _idh_stubs`), then rerun idh install")
    try:
        span = _span(old)
    except ValueError as exc:
        print(f"idh: loader NOT installed: {dest}: {exc}\n{manual}", file=sys.stderr)
        return 1
    base = old
    if span is None:
        if b"_idh_refuse" in old or b"_idh_unreachable" in old:
            print(f"idh: loader NOT installed: {dest} holds a pre-marker "
                  f"loader block\n{manual}", file=sys.stderr)
            return 1
        base += b"\n" if old and not old.endswith(b"\n") else b""
        span = (len(base), len(base))
    if base[span[0]:span[1]] == block:
        return 0
    backup = _backup(dest, old, mode) if exists else None
    outside = (base[: span[0]], base[span[1]:])
    _replace(dest, outside[0] + block + outside[1], mode)
    new = dest.read_bytes()
    kept = _span(new)
    if kept is None or (new[: kept[0]], new[kept[1]:]) != outside:
        _replace(dest, old, mode)
        print(f"idh: loader splice altered lines outside the markers; {dest} "
              f"restored (copy: {backup})", file=sys.stderr)
        return 1
    print(f"installed: loader block in {dest} (previous copy: {backup})")
    return 0



def install_runtime_rules() -> int:
    """Rebuild the generated resident-rules file of each runtime present (1413)."""
    sys.path.insert(0, str(REPO / "scripts"))
    import runtime_rules

    home = Path(os.environ["HOME"])
    rc = 0
    for dest in (home / ".codex" / "AGENTS.md", home / ".pi" / "agent" / "AGENTS.md"):
        try:
            state = runtime_rules.write(REPO / "rules", dest)
        except (OSError, ValueError) as exc:  # ValueError: UnicodeDecodeError on a rule file
            report("REFUSED", f"{dest}: {exc}", "fix the file named, then rerun idh install")
            rc = 1
            continue
        if state == "refused":
            report("REFUSED", f"{dest} is not generated by the harness",
                   "move it aside, then rerun idh install")
            rc = 1
        elif state == "written":
            print(f"installed: {dest} (resident rules)")
    return rc


def check_runtime_rules() -> int:
    """Flag a generated resident-rules file that rules/ has outgrown (1413)."""
    sys.path.insert(0, str(REPO / "scripts"))
    import runtime_rules

    home = Path(os.environ["HOME"])
    rc = 0
    for dest in (home / ".codex" / "AGENTS.md", home / ".pi" / "agent" / "AGENTS.md"):
        try:
            if not dest.is_file():
                continue
            old = dest.read_text(encoding="utf-8")
            if old.startswith(runtime_rules.MARKER) and old != runtime_rules.build(REPO / "rules"):
                report("STALE", f"{dest} is stale against rules/", "run idh install")
                rc = 1
        except (OSError, ValueError) as exc:
            report("UNREADABLE", f"{dest}: {exc}", "fix the file named, then rerun idh check")
            rc = 1
    return rc


def install_pi_subagent() -> int:
    """Refresh managed Pi installations, including the old release-pinned links."""
    home = Path.home() / ".pi/agent"
    if not (home / "install/current-version").is_file():
        return 0
    dest = home / "extensions/subagent"
    agents = dest / "agents.ts"
    index = dest / "index.ts"
    example = "node_modules/@earendil-works/pi-coding-agent/examples/extensions/subagent"
    legacy = (agents.is_symlink()
              and agents.readlink().match(str(home / "install/releases/*" / example / "agents.ts")))
    paired = legacy and index.is_symlink() and index.readlink() == agents.readlink().with_name("index.ts")
    compare = legacy and not index.is_symlink() and index.is_file()
    if dest.is_symlink() or (dest.exists() and not (paired or compare or (dest / ".idh-managed").is_file())):
        report("SKIPPED", f"{dest} is not harness-managed", "keep your extension or move it aside")
        return 0
    command = [REPO / "scripts/pi-subagent-link"]
    if compare:
        command.append("--match-index")
    result = subprocess.run(command, env={**os.environ, "PI_HOME": str(home)})
    return int(result.returncode != 0)


def install() -> int:
    # All steps run; the exit code is non-zero when any refuses.
    return install_links() | install_loader() | install_runtime_rules() | install_pi_subagent()


def _git(*args):
    r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def distance():
    """(ahead, behind) of HEAD against its upstream, as of the last fetch."""
    counts = _git("rev-list", "--left-right", "--count", "HEAD...@{upstream}")
    return tuple(int(n) for n in counts.split()) if counts else None


def sync() -> int:
    """Run sync-local-main.sh unchanged; it fast-forwards the local default
    branch (main) or names what blocks it. Success means that branch now
    equals its origin counterpart, whatever branch HEAD is on."""
    script = REPO / "scripts" / "sync-local-main.sh"
    try:
        run = subprocess.run([str(script), str(REPO)], capture_output=True, text=True)
    except OSError as exc:
        print(f"idh sync: cannot run {script}: {exc}", file=sys.stderr)
        return 1
    print(run.stdout, end="")
    # The script always exits 0 (it serves hooks); its words carry the verdict.
    if any(w in run.stdout for w in ("skipped", "left untouched", "refused", "could not")):
        print("idh sync: the checkout was not synced (see above)", file=sys.stderr)
        return 1
    # The branch the script chose: origin/HEAD's, else main, else master.
    head = _git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if head:
        branch = head.split("/", 1)[1]
    else:
        has_main = _git("show-ref", "--verify", "--quiet", "refs/heads/main") is not None
        branch = "main" if has_main else "master"
    behind = _git("rev-list", "--count", f"refs/heads/{branch}..refs/remotes/origin/{branch}")
    if behind is None:
        print(f"idh sync: cannot compare {branch} with origin/{branch}", file=sys.stderr)
        return 1
    if behind != "0":
        print(f"idh sync: {branch} still {behind} commit(s) behind origin/{branch}",
              file=sys.stderr)
        return 1
    return 0


def status() -> int:
    """Installed vs declared, distance to origin."""
    base, listed, tally = root(), entries(), {"ok": 0, "absent": 0, "broken": 0}
    for entry in listed:
        path, target = V.expand(entry["path"], base), V.expand(entry["target"], base)
        problem = V.check_entry(entry, base)
        if problem:
            state = problem[0]
        else:
            state = "ok" if path.is_symlink() or path.exists() else "absent"
        tally["broken" if problem else state] += 1
        print(f"{state:8} {path} -> {target}")
    gap = distance()
    print("origin   no upstream" if gap is None
          else f"origin   ahead {gap[0]}, behind {gap[1]} (as of the last fetch)")
    print(f"declared {len(listed)}, " + ", ".join(f"{k} {n}" for k, n in tally.items()))
    return 1 if tally["broken"] else 0


def main(argv) -> int:
    command, *rest = argv or [""]
    try:
        if command == "check":
            return check(*rest[:1])
        if command in ("install", "sync", "status") and not rest:
            return globals()[command]()
    except V.ManifestError as exc:
        print(f"idh: adapters/projections.json is unusable: {exc}", file=sys.stderr)
        return 1
    print(f"idh: unknown command {' '.join(argv)!r}", file=sys.stderr)
    return 2
