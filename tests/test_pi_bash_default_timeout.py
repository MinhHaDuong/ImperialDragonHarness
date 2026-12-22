"""Pi bash default timeout (ticket 1648), behavioural.

Loads the real idh-guard.ts under Node against a fake ``pi.on`` registry and
replays scripted bash calls through its ``tool_call`` and ``tool_result``
handlers. Whether Pi honours the mutated input is covered by a live smoke
recorded in the merge request, not here.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[1]
EXTENSION = ROOT / "adapters" / "pi" / "extensions" / "idh-guard.ts"
DRIVER = ROOT / "tests" / "fixtures" / "pi_bash_timeout_driver.mjs"

def _node_strips_typescript() -> bool:
    """True when node is present and built with TypeScript stripping (amaro).

    Distro node builds (e.g. Ubuntu's nodejs package) can lack amaro: the
    driver's --experimental-strip-types then fails with ERR_NO_TYPESCRIPT on
    every call (ticket 1682). Skip rather than fail: the behaviour is covered
    on hosts whose node strips types.
    """
    if shutil.which("node") is None:
        return False
    proc = subprocess.run(
        ["node", "-p", "process.features.typescript"],
        capture_output=True, text=True, timeout=30,
    )
    return proc.returncode == 0 and proc.stdout.strip() not in ("", "false", "undefined")


pytestmark = [pytestmark, pytest.mark.skipif(
    not _node_strips_typescript(),
    reason="node not installed or built without TypeScript stripping support",
)]


def drive(env_value=None):
    env = {k: v for k, v in os.environ.items() if k != "IDH_PI_BASH_TIMEOUT_S"}
    if env_value is not None:
        env["IDH_PI_BASH_TIMEOUT_S"] = env_value
    proc = subprocess.run(
        ["node", "--experimental-strip-types", "--no-warnings", str(DRIVER), str(EXTENSION)],
        capture_output=True, text=True, timeout=60, env=env,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_untimed_bash_gets_default_and_note_on_timeout():
    out = drive()
    assert out["untimed"] == {"timeout": 600, "noted": True}


def test_explicit_timeout_is_kept_and_not_attributed_to_default():
    assert drive()["explicit"] == {"timeout": 30, "noted": False}


def test_no_note_without_timeout_error_and_other_tools_untouched():
    out = drive()
    assert out["untimedOk"] == {"timeout": 600, "noted": False}
    assert out["nonBash"] == {"noted": False}


def test_command_failing_with_its_own_timeout_text_is_not_blamed_on_the_default():
    assert drive()["ownTimeoutText"] == {"timeout": 600, "noted": False}


def test_env_override_applies_when_valid():
    assert drive("7")["untimed"]["timeout"] == 7


def test_override_at_pi_maximum_is_accepted():
    assert drive("2147483")["untimed"]["timeout"] == 2147483


@pytest.mark.parametrize("bad", ["0", "-5", "abc", "Infinity", "", "1e9", "2147484"])
def test_invalid_override_falls_back_to_600(bad):
    assert drive(bad)["untimed"]["timeout"] == 600


def test_leading_inline_timeout_above_default_is_not_cut_at_default():
    out = drive()["inline1200"]
    assert 1200 < out["timeout"] <= 2147483
    assert out["noted"] is False  # the agent's own bound applied, not the default


def test_inline_timeout_with_options_and_minutes_unit():
    out = drive()["inlineMinutes"]
    assert 1200 + 10 < out["timeout"] <= 2147483


def test_inline_timeout_shorter_than_default_keeps_default():
    assert drive()["inline30"] == {"timeout": 600, "noted": True}


def test_inline_timeout_beyond_pi_maximum_is_clamped():
    assert drive()["inlineHuge"]["timeout"] == 2147483


def test_explicit_tool_timeout_beats_inline_timeout():
    assert drive()["inlineExplicit"] == {"timeout": 45, "noted": False}


@pytest.mark.parametrize("key", ["inlineUnknownForm", "inlineNoBound"])
def test_unrecognised_forms_keep_default(key):
    assert drive()[key] == {"timeout": 600, "noted": True}


def test_inline_timeout_scales_with_env_default_floor():
    assert drive("7")["inline30"]["timeout"] > 30


@pytest.mark.parametrize("key,n", [("cdPrefix2400", 2400), ("cdParen1800", 1800), ("cdTwice", 900)])
def test_cd_prefix_and_opening_paren_are_stripped_before_matching(key, n):
    out = drive()[key]
    assert n < out["timeout"] <= 2147483
    assert out["noted"] is False


def test_timeout_after_other_commands_stays_unrecognised():
    assert drive()["cdNoTimeout"] == {"timeout": 600, "noted": True}
