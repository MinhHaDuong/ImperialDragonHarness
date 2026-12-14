"""Run a child pytest to check its actual fixture and Python scratch paths."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from child_env import child_env

pytestmark = pytest.mark.integration


@pytest.fixture
def checkout(tmp_path):
    repo = tmp_path / "work"
    subprocess.run(["git", "init", "-q", repo], check=True, env=child_env())
    shutil.copy(Path(__file__).with_name("conftest.py"), repo)
    (repo / "test_probe.py").write_text("""
import tempfile
from pathlib import Path

def test_probe(tmp_path):
    with tempfile.TemporaryDirectory() as directory:
        Path("paths").write_text(f"{tmp_path.resolve()}\\n{Path(directory).resolve()}")
""")
    return repo


def child(repo, **overrides):
    env = child_env()
    for key in ("TMPDIR", "TMP", "TEMP", "PYTEST_DEBUG_TEMPROOT", "PYTEST_ADDOPTS"):
        env.pop(key, None)
    # Prime the cache before pytest loads the project hook.
    command = "import tempfile, pytest; tempfile.gettempdir(); raise SystemExit(pytest.main())"
    return subprocess.run([sys.executable, "-c", command, "-q"], cwd=repo, env=env | overrides,
                          capture_output=True, text=True, timeout=30)


@pytest.mark.parametrize("variable", ["TMPDIR", "TEMP", "TMP"])
def test_contaminated_pytest_pool(checkout, variable):
    result = child(checkout, **{variable: str(checkout)})
    assert result.returncode == 0, result.stdout + result.stderr
    fixture, scratch = (checkout / "paths").read_text().splitlines()
    assert f"idh-pytest-{os.getuid()}" in Path(fixture).parts
    for path in (fixture, scratch):
        assert not Path(path).is_relative_to(checkout)


@pytest.mark.parametrize("option", ["PYTEST_ADDOPTS", "PYTEST_DEBUG_TEMPROOT"])
@pytest.mark.parametrize("external", [False, True])
def test_pytest_override(checkout, option, external):
    target = (checkout.parent if external else checkout) / "target"
    target.mkdir()
    (checkout.parent / "alias").symlink_to(target)
    relative = "../alias/run"
    run = target / "run"
    run.mkdir()
    marker = run / "marker"
    marker.touch()
    value = f"--basetemp={relative}" if option == "PYTEST_ADDOPTS" else relative
    result = child(checkout, **{option: value})
    if external:
        assert result.returncode == 0, result.stdout + result.stderr
        assert Path((checkout / "paths").read_text().splitlines()[0]).is_relative_to(run)
    else:
        assert result.returncode == pytest.ExitCode.USAGE_ERROR, result.stdout + result.stderr
        assert "Git" in result.stderr
        assert marker.exists()
