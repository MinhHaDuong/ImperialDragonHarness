"""Test-session hooks shared by every test file."""
import os
import re
import stat
import subprocess
import tempfile
from pathlib import Path


# --- split-skill contract view ------------------------------------------------
# skills/gaze/SKILL.md (ticket 1153) and skills/raid/SKILL.md (ticket 1131) are
# a core plus references/*.md. The tests pin the *contract*, not its file
# layout, so reading either SKILL.md through Path.read_text returns the
# contract with every `<!-- inline: references/x.md -->` marker replaced by
# that reference's body (its H1 and intro line dropped). Only these paths are
# affected; layout tests read the files directly through other means
# (test_skill_reference_pointers.py walks the directory).
_SKILLS = Path(__file__).resolve().parents[1] / "skills"
_SPLIT_SKILLS = {_SKILLS / name / "SKILL.md" for name in ("gaze", "raid")}
_INLINE = re.compile(r"<!-- inline: (references/[\w.-]+\.md) -->")
_read_text = Path.read_text


def _split_contract_read_text(self, *args, **kwargs):
    text = _read_text(self, *args, **kwargs)
    skill = self.resolve()
    if skill not in _SPLIT_SKILLS:
        return text

    def body(match: re.Match) -> str:
        ref = _read_text(skill.parent / match.group(1), encoding="utf-8")
        return ref.split("\n\n", 2)[2]

    return _INLINE.sub(body, text)


Path.read_text = _split_contract_read_text


# --- archive isolation (ticket 1383) --------------------------------------------
# Headless doors spool session files under IDH_ARCHIVE_ROOT (scripts/transcript_spool.py).
# No test may write the real store: every test gets its own root, and a test that wants a
# specific one overrides it with monkeypatch.setenv.
import pytest  # noqa: E402


def _outside_git(path):
    # A new --basetemp may not exist yet. Git discovers the same repository
    # from its closest existing parent. Ignore the caller's GIT_DIR and friends.
    path = path.resolve()
    while not path.exists():
        path = path.parent
    probe = subprocess.run(["git", "-C", path, "rev-parse", "--git-dir"],
                           env={"PATH": os.getenv("PATH", os.defpath), "LC_ALL": "C"}, capture_output=True)
    return probe.returncode == 128 and probe.stderr.startswith(b"fatal: not a git repository (")


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """Keep the per-user pool and test subprocesses outside Git (1665)."""
    patch = pytest.MonkeyPatch()
    config.add_cleanup(patch.undo)
    for name in ("TMPDIR", "TEMP", "TMP"):
        value = os.getenv(name)
        if value:
            try:
                path = Path(value).resolve()
            except (OSError, RuntimeError):
                patch.delenv(name)
                continue
            if path.is_dir() and os.access(path, os.W_OK | os.X_OK) and _outside_git(path):
                patch.setenv(name, str(path))
            else:
                patch.delenv(name)
    # A plugin may have populated the cache before this hook.
    patch.setattr(tempfile, "tempdir", None)
    base = Path(tempfile.gettempdir())
    if not _outside_git(base):
        raise pytest.UsageError(f"Expected a temporary directory outside Git at {base}")

    given = config.option.basetemp
    debug = os.environ.get("PYTEST_DEBUG_TEMPROOT")
    # Match pytest's lexical normalization before it clears --basetemp.
    if given and not _outside_git(Path(os.path.abspath(given))):
        raise pytest.UsageError(f"--basetemp must be outside Git repositories: {given}")
    if debug and not _outside_git(Path(debug)):
        raise pytest.UsageError(f"PYTEST_DEBUG_TEMPROOT must be outside Git repositories: {debug}")
    if given or debug:
        return
    root = base / f"idh-pytest-{os.getuid()}"
    if not _outside_git(root):
        raise pytest.UsageError(f"Expected a pytest pool outside Git at {root}")
    root.mkdir(mode=0o700, exist_ok=True)
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise pytest.UsageError(f"Expected a private pytest directory at {root}")
    patch.setenv("PYTEST_DEBUG_TEMPROOT", str(root))


@pytest.fixture(autouse=True)
def _isolated_archive_root(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("IDH_ARCHIVE_ROOT", str(tmp_path_factory.mktemp("archive")))


@pytest.fixture(autouse=True)
def _no_ambient_session_identity(monkeypatch):
    """Ticket 1396: `raid_land.py --session-model` exports IDH_SESSION_MODEL, and the
    after-merge runner it starts inherits it; a test that expects no session identity
    then passes or fails by who landed the last merge. Tests that need one set it."""
    monkeypatch.delenv("IDH_SESSION_MODEL", raising=False)
    monkeypatch.delenv("IDH_SESSION_RUNTIME", raising=False)


@pytest.fixture(autouse=True)
def _no_desktop_popup(monkeypatch):
    """Ticket 1550: a red after-merge run in a fixture repository raised real `main is red`
    popups. runtime_notify skips notify-send while IDH_NO_POPUP is set; it is set here, inside
    the pytest process only (children inherit it through os.environ), never in a wider
    environment, since the detached runner would carry it into real alerts. A test of the popup
    itself deletes it."""
    monkeypatch.setenv("IDH_NO_POPUP", "1")
