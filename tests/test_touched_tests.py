"""touched-tests.py: a review runs the tests that name what the change touched (ticket 1283).

Raid 2026-10-27: PR #1799 moved `GhForge` out of raid_land.py; an integration
test still used the old name, and every review that day ran check-fast only.
The script selects the tests whose text names a changed file (import, path or
file name), runs them with no marker filter, and falls back to the whole
integration tier for a changed source file no test names. Real git, real
pytest, a throwaway project.
"""

import fcntl
import subprocess
import sys
import time
from pathlib import Path

import pytest

from child_env import child_env

pytestmark = pytest.mark.integration

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "touched-tests.py"

PYTEST_INI = """[pytest]
markers =
    integration: spawns subprocesses
"""

USES_ALPHA = '''import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from {module} import Thing

pytestmark = pytest.mark.integration


def test_thing():
    assert Thing().ok
'''

# Unmarked and failing: selected by nothing the branch touches, outside the integration tier.
OTHER = "def test_unrelated_and_red():\n    assert False\n"


def git(cwd, *args):
    return subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True, env=child_env()
    ).stdout.strip()


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def commit(root, message):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def project(tmp_path, files):
    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    for key, value in (("user.email", "t@example.com"), ("user.name", "Fixture"), ("commit.gpgsign", "false")):
        git(root, "config", key, value)
    write(root, files)
    commit(root, "base")
    git(root, "switch", "-q", "-c", "change")
    return root


def touched(root, *args):
    env = child_env()
    env.pop("VIRTUAL_ENV", None)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--base", "main", *args],
        cwd=root, capture_output=True, text=True, env=env, timeout=300,
    )
    return proc.returncode, proc.stdout, proc.stderr


def line(out, key):
    return next(x for x in out.splitlines() if x.startswith(f"{key}:"))


def alpha_project(tmp_path):
    return project(tmp_path, {
        "pytest.ini": PYTEST_INI,
        "scripts/alpha.py": "class Thing:\n    ok = True\n",
        "tests/test_uses_alpha.py": USES_ALPHA.format(module="alpha"),
        "tests/test_other.py": OTHER,
    })


def test_moved_symbol_fails_the_touched_check(tmp_path):
    """The #1799 shape: a symbol moves to a new file; the integration test still importing it fails the run."""
    root = alpha_project(tmp_path)
    (root / "scripts" / "alpha.py").write_text("# Thing moved to beta.py\n", encoding="utf-8")
    write(root, {"scripts/beta.py": "class Thing:\n    ok = True\n"})
    commit(root, "move Thing to beta")

    code, out, err = touched(root)
    assert code == 1, out + err
    selected = line(out, "selected")
    assert "tests/test_uses_alpha.py" in selected
    assert "test_other.py" not in selected
    assert "scripts/beta.py" in line(out, "fallback")  # a new file no test names: the integration tier runs
    assert line(out, "result").startswith("result: fail")

    # Positive control: fix the stale import and the same run passes.
    write(root, {"tests/test_uses_alpha.py": USES_ALPHA.format(module="beta")})
    commit(root, "import Thing from beta")
    code, out, err = touched(root)
    assert code == 0, out + err
    assert "tests/test_uses_alpha.py" in line(out, "selected")
    assert line(out, "result").startswith("result: pass")


def test_a_named_change_runs_its_tests_and_no_fallback(tmp_path):
    root = alpha_project(tmp_path)
    (root / "scripts" / "alpha.py").write_text("class Thing:\n    ok = False\n", encoding="utf-8")
    commit(root, "break Thing")
    code, out, err = touched(root)
    assert code == 1, out + err
    assert line(out, "selected") == "selected: tests/test_uses_alpha.py"
    assert line(out, "fallback") == "fallback: none"


def test_a_multi_commit_branch_is_judged_from_the_merge_base(tmp_path):
    root = alpha_project(tmp_path)
    (root / "scripts" / "alpha.py").write_text("class Thing:\n    ok = False\n", encoding="utf-8")
    commit(root, "break Thing")
    write(root, {"notes.md": "unrelated\n"})
    commit(root, "a later docs-only commit")
    code, out, err = touched(root)
    assert code == 1, out + err
    assert "tests/test_uses_alpha.py" in line(out, "selected")


def test_a_docs_only_change_runs_nothing_and_claims_no_pass(tmp_path):
    root = alpha_project(tmp_path)
    write(root, {"README.md": "docs\n"})
    commit(root, "docs")
    code, out, err = touched(root)
    assert code == 4, out + err
    assert line(out, "result").startswith("result: skipped")


def test_a_project_without_a_test_layout_is_skipped_not_passed(tmp_path):
    root = project(tmp_path, {"src/tool.py": "X = 1\n"})
    write(root, {"src/tool.py": "X = 2\n"})
    commit(root, "change")
    code, out, err = touched(root)
    assert code == 4, out + err
    assert "result: skipped (no test layout)" in out
    assert "pass" not in line(out, "result")


def test_an_uncovered_source_file_without_an_integration_marker_is_not_a_pass(tmp_path):
    root = project(tmp_path, {
        "scripts/alpha.py": "class Thing:\n    ok = True\n",
        "tests/test_uses_alpha.py": USES_ALPHA.format(module="alpha").replace("pytestmark = pytest.mark.integration\n", ""),
    })
    write(root, {"scripts/alpha.py": "class Thing:\n    ok = 1\n", "scripts/gamma.py": "X = 1\n"})
    commit(root, "touch a named and an unnamed file")
    code, out, err = touched(root)
    assert code == 4, out + err
    assert "scripts/gamma.py" in line(out, "fallback")
    assert line(out, "result").startswith("result: incomplete")


def test_a_selection_that_collects_no_test_is_not_a_pass(tmp_path):
    root = alpha_project(tmp_path)
    write(root, {"tests/test_empty.py": "# no test here yet\n"})
    commit(root, "an empty test file")
    code, out, err = touched(root)
    assert code == 4, out + err
    assert line(out, "selected") == "selected: tests/test_empty.py"
    assert line(out, "result") == "result: skipped (no test collected)"


def test_a_module_in_a_comma_import_list_is_named(tmp_path):
    """gaze finding (OpenAI seat): `import os, alpha` was missed, and another test naming alpha hid the fallback."""
    root = project(tmp_path, {
        "pytest.ini": PYTEST_INI,
        "scripts/alpha.py": "OK = True\n",
        "tests/test_comma.py": (
            "import sys\nfrom pathlib import Path\n\n"
            "sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))\n"
            "import os, alpha  # noqa: E401\n\n\ndef test_ok():\n    assert alpha.OK and os.sep\n"
        ),
        "tests/test_unit.py": "def test_names_it():\n    assert 'scripts/alpha.py'\n",
    })
    write(root, {"scripts/alpha.py": "OK = False\n"})
    commit(root, "break alpha")
    code, out, err = touched(root)
    assert code == 1, out + err
    assert "tests/test_comma.py" in line(out, "selected")


UNIT_ALPHA = (
    "import sys\nfrom pathlib import Path\n\n"
    "sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))\n"
    "import alpha\n\n\ndef test_ok():\n    assert alpha.OK\n"
)


def test_an_empty_integration_tier_is_not_a_pass(tmp_path):
    """gaze findings: an empty fallback read 'integration tier' (round 1), then 'no test outside the selection' (round 2)."""
    root = project(tmp_path, {"pytest.ini": PYTEST_INI, "scripts/alpha.py": "OK = True\n", "tests/test_alpha_unit.py": UNIT_ALPHA})
    write(root, {"scripts/alpha.py": "OK = 1\n", "scripts/gamma.py": "X = 1\n"})
    commit(root, "a named and an unnamed file; the integration tier is empty")
    code, out, err = touched(root)
    assert code == 4, out + err
    assert line(out, "result") == "result: incomplete (1 selected file(s) passed; integration tier collected no test)"


def test_a_selection_that_collects_nothing_does_not_hide_behind_the_tier(tmp_path):
    """gaze round 2 (OpenAI seat): selected exit 5 with a passing tier read as a pass."""
    root = alpha_project(tmp_path)
    write(root, {"tests/test_empty.py": "# will name scripts/gamma.py; defines no test\n"})
    commit(root, "an empty test file")
    write(root, {"scripts/gamma.py": "X = 1\n", "scripts/delta.py": "Y = 1\n"})
    commit(root, "gamma named only by the empty file, delta by nothing")
    code, out, err = touched(root)
    assert code == 4, out + err
    assert line(out, "selected") == "selected: tests/test_empty.py"
    assert line(out, "result") == "result: incomplete (integration tier passed; 1 selected file(s) collected no test)"


def test_selected_tests_run_whatever_marker_filter_the_project_sets(tmp_path):
    root = alpha_project(tmp_path)
    write(root, {"pytest.ini": PYTEST_INI + 'addopts = -m "not integration"\n'})
    commit(root, "a project that filters integration by default")
    (root / "scripts" / "alpha.py").write_text("class Thing:\n    ok = False\n", encoding="utf-8")
    commit(root, "break Thing")
    code, out, err = touched(root)
    assert code == 1, out + err
    assert line(out, "selected") == "selected: tests/test_uses_alpha.py"


@pytest.mark.parametrize("text, names", [
    ("import alpha\n", True),
    ("import os, alpha\n", True),
    ("import os as o, pkg.alpha as a\n", True),
    ("import os, \\\n    alpha\n", True),
    ("from pkg.alpha import Thing\n", True),
    ('load("alpha", path)\n', True),
    ("import alpha_x\n", False),
    ("the alpha release\n", False),
])
def test_a_python_module_is_named_by_its_import_forms(text, names):
    import importlib.util

    spec = importlib.util.spec_from_file_location("touched_tests", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert any(r.search(text) for r in mod.patterns("scripts/alpha.py")) is names


SLEEPER = '''import time

import pytest

pytestmark = pytest.mark.integration


def test_slow_tier():
    time.sleep({seconds})
'''


def test_a_tier_that_outruns_its_bound_is_incomplete_not_silent(tmp_path):
    """Ticket 1551: a review killed its own shell call at 300 s and got no `result:` line to report.

    With a bound, the script stops the tier itself and says so; without one the run has no end of its own.
    """
    root = project(tmp_path, {
        "pytest.ini": PYTEST_INI,
        "scripts/alpha.py": "X = 1\n",
        "tests/test_slow.py": SLEEPER.format(seconds=120),
    })
    write(root, {"scripts/report.py": "print('a report no test names')\n"})
    commit(root, "add a script no test names")

    start = time.monotonic()
    code, out, err = touched(root, "--integration-timeout", "3")
    assert time.monotonic() - start < 60, "the bound did not stop the run"
    assert code == 4, out + err
    assert "scripts/report.py" in line(out, "fallback")
    result = line(out, "result")
    assert result.startswith("result: incomplete") and "3 s" in result, result

    # Positive control: the same bound lets a tier that fits it pass.
    write(root, {"tests/test_slow.py": SLEEPER.format(seconds=0)})
    commit(root, "a tier that fits the bound")
    code, out, err = touched(root, "--integration-timeout", "60")
    assert code == 0, out + err
    assert line(out, "result").startswith("result: pass")


STUBBORN = '''import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

CHILD = """
import fcntl
import os
import signal
import sys
import time

signal.signal(signal.SIGTERM, signal.SIG_IGN)
with open(sys.argv[1], "w") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    lock.write("ready")
    lock.flush()
    deadline = time.monotonic() + 120
    while os.path.exists(sys.argv[1]) and time.monotonic() < deadline:
        time.sleep(0.1)
"""


def test_spawns_a_child_that_ignores_sigterm():
    # A survivor must not hold touched()'s capture pipes open until it exits.
    subprocess.Popen(
        [sys.executable, "-c", CHILD, Path(__file__).with_name("child.lock")],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(120)
'''


def test_a_stopped_tier_leaves_no_child_behind(tmp_path):
    """Gaze of PR 2490: pytest exits on SIGTERM, and a child that ignores it outlived the stop."""
    root = project(tmp_path, {
        "pytest.ini": PYTEST_INI,
        "scripts/alpha.py": "X = 1\n",
        "tests/test_stubborn.py": STUBBORN,
    })
    write(root, {"scripts/report.py": "print('a report no test names')\n"})
    commit(root, "add a script no test names")

    code, out, err = touched(root, "--integration-timeout", "5")
    assert code == 4, out + err
    # A killed child can retain its PID until reaped. Its lock dies on exit.
    path = root / "tests" / "child.lock"
    with path.open() as lock:
        assert lock.read() == "ready"
        deadline = time.monotonic() + 2
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    path.unlink()  # release the surviving fixture without signaling a PID
                    pytest.fail("child still alive after tier timeout")
                time.sleep(0.02)
