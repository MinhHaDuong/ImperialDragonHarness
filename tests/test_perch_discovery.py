"""Does a clean Claude Code, Codex or Pi profile actually discover perch? (ticket 0802)

The ticket asks for checks that fail because a clean profile cannot find the
skill, and then pass through the native installation mechanism. A structural
assertion about where a file sits cannot make that distinction -- it would pass
against a harness that ignores the directory entirely.

So each harness is asked, offline and with no model call:

* Claude Code lists commands through initialization, without a user prompt.
* Codex renders the model-visible prompt with ``codex debug prompt-input``;
  a discovered skill appears in its ``<skills_instructions>`` block.
* Pi answers ``get_commands`` over its RPC mode; a discovered skill appears as
  ``skill:<name>`` with the location it was loaded from.

Both run against a throwaway ``$HOME``, so nothing here touches the author's
profile, and both carry their own negative control: the same probe runs first
on the clean profile and must come back empty. A probe that answers "no perch"
because it cannot see anything is the failure mode this guards against.

Live *invocation* is a different claim and is not automated anywhere: it costs
a paid model call on a third-party account. Those three assertions are recorded
in ``adapters/pilot-support.json`` as ``manual-smoke`` with ``result:
pending``, and the PR body names them.

Integration tier: subprocesses, and each probe takes seconds.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from child_env import child_env

REPO = Path(__file__).resolve().parent.parent
TIMEOUT = 120


def _module():
    spec = importlib.util.spec_from_file_location(
        "perch_pilot_probe", REPO / "adapters" / "perch.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


perch = _module()

pytestmark = pytest.mark.integration


def _require_supported(harness: str) -> None:
    try:
        perch.check_version(harness)
    except perch.Refusal as exc:
        pytest.skip(str(exc))


@pytest.fixture
def profile(tmp_path, monkeypatch):
    """A throwaway harness profile: empty $HOME, a cwd outside any project."""
    home = tmp_path / "home"
    (home / ".codex").mkdir(parents=True)
    workdir = tmp_path / "work"
    workdir.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("USERPROFILE", raising=False)
    monkeypatch.chdir(workdir)
    return home


def _env(home: Path, **extra: str) -> dict[str, str]:
    env = dict(child_env())
    env["HOME"] = str(home)
    env.update(extra)
    return env


def _claude_commands(home: Path) -> list[dict]:
    # SDK initialization lists commands before any user prompt/model request.
    # Use an empty profile, no inherited credentials, and a disabled API route.
    env = {
        "PATH": os.environ["PATH"], "HOME": str(home),
        "CLAUDE_CONFIG_DIR": str(home / ".claude"),
        "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "ANTHROPIC_BASE_URL": "http://127.0.0.1:9",
    }
    done = subprocess.run(
        ["claude", "--print", "--input-format", "stream-json",
         "--output-format", "stream-json", "--verbose", "--no-session-persistence",
         "--setting-sources", "user"],
        input=json.dumps({"type": "control_request", "request_id": "discovery",
                          "request": {"subtype": "initialize"}}) + "\n",
        capture_output=True, text=True, timeout=TIMEOUT, env=env,
    )
    assert done.returncode == 0, "Claude initialization failed"
    for line in done.stdout.splitlines():
        message = json.loads(line)
        if message.get("type") == "control_response":
            response = message["response"]
            assert response["subtype"] == "success", "Claude initialization refused"
            return response["response"]["commands"]
    raise AssertionError("no Claude initialization response")


def _codex_skills(home: Path) -> str:
    done = subprocess.run(
        ["codex", "debug", "prompt-input"],
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env=_env(home, CODEX_HOME=str(home / ".codex")),
    )
    assert done.returncode == 0, done.stderr[-2000:]
    _, start, rest = done.stdout.partition("<skills_instructions>")
    skills, end, _ = rest.partition("</skills_instructions>")
    assert start and end and "- " in skills, "Codex must report a skills list"
    return skills


def _pi_commands(home: Path) -> list[dict]:
    done = subprocess.run(
        ["pi", "--mode", "rpc", "--no-session"],
        input='{"id":"c1","type":"get_commands"}\n',
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env=_env(home, PI_OFFLINE="1"),
    )
    assert done.returncode == 0, done.stderr[-2000:]
    for line in done.stdout.splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        if payload.get("command") == "get_commands":
            assert payload["success"], payload
            return payload["data"]["commands"]
    raise AssertionError(f"no get_commands response in: {done.stdout[:2000]}")


@pytest.mark.skipif(shutil.which("claude") is None, reason="claude CLI not installed")
def test_a_clean_claude_profile_gains_perch_only_after_install(profile):
    before = {command["name"] for command in _claude_commands(profile)}
    assert "perch" not in before, "negative control failed: perch already there"
    assert before, "positive control: Claude must list built-in commands"
    perch.install("claude", "perch")
    after = {command["name"]: command for command in _claude_commands(profile)}
    assert "perch" in after
    canonical = perch.frontmatter(REPO / "skills" / "perch" / "SKILL.md")
    assert after["perch"]["description"].startswith(canonical["description"])


@pytest.mark.skipif(shutil.which("codex") is None, reason="codex CLI not installed")
def test_a_clean_codex_profile_gains_perch_only_after_install(profile):
    before = _codex_skills(profile)
    assert "- perch:" not in before, "negative control failed: perch already there"

    perch.install("codex", "perch")

    # Codex can list just the name and an aliased file path, without a description.
    after = _codex_skills(profile)
    assert "- perch:" in after
    installed = perch.target_path("codex", "perch") / "SKILL.md"
    assert installed.samefile(REPO / "skills" / "perch" / "SKILL.md")


@pytest.mark.skipif(shutil.which("pi") is None, reason="pi CLI not installed")
def test_a_clean_pi_profile_gains_perch_only_after_install(profile):
    _require_supported("pi")
    before = {command["name"] for command in _pi_commands(profile)}
    assert "skill:perch" not in before, "negative control failed"

    perch.install("pi", "perch")

    after = {command["name"]: command for command in _pi_commands(profile)}
    assert "skill:perch" in after, sorted(after)
    entry = after["skill:perch"]
    canonical = perch.frontmatter(REPO / "skills" / "perch" / "SKILL.md")
    assert entry["description"] == canonical["description"], (
        "pi must be reading the canonical body, not a copy"
    )


@pytest.mark.skipif(shutil.which("pi") is None, reason="pi CLI not installed")
def test_pi_reads_perch_through_the_neutral_home_symlink(profile):
    _require_supported("pi")
    perch.install("pi", "perch")
    entry = {c["name"]: c for c in _pi_commands(profile)}["skill:perch"]
    path = Path(entry.get("path") or entry["sourceInfo"]["path"])
    assert path.is_relative_to(perch.neutral_home())
    assert path.resolve() == (REPO / "skills" / "perch" / "SKILL.md").resolve()


@pytest.mark.skipif(shutil.which("pi") is None, reason="pi CLI not installed")
def test_uninstall_takes_perch_back_out_of_a_pi_profile(profile):
    _require_supported("pi")
    perch.install("pi", "perch")
    assert "skill:perch" in {c["name"] for c in _pi_commands(profile)}
    perch.uninstall("pi", "perch")
    assert "skill:perch" not in {c["name"] for c in _pi_commands(profile)}
    assert not perch.neutral_home().exists()


@pytest.mark.parametrize("harness", perch.HARNESSES)
def test_the_recorded_probe_command_is_the_one_that_ran(harness):
    """The inventory's probe_command must be runnable, not decorative.

    Routed through ``check_version`` rather than run directly, so the binary
    ``_probe`` resolves is asserted to be the binary the inventory names --
    the two could drift silently otherwise.
    """
    command = perch.policy(harness)["probe_command"]
    binary = command.split()[0]
    if shutil.which(binary) is None:
        pytest.skip(f"{binary} not installed")
    assert command.split()[1:] == ["--version"], command
    assert binary == harness, f"{command} does not probe {harness}"
    _require_supported(harness)
    probed = perch.parse_version(perch.check_version(harness))
    assert probed >= perch.parse_version(perch.policy(harness)["minimum_version"])


def _fake_cli(tmp_path: Path, name: str, body: str) -> Path:
    """A stand-in CLI, so the odd outputs below need no odd real binary."""
    script = tmp_path / name
    script.write_bytes(b"#!/bin/sh\n" + body.encode("utf-8"))
    script.chmod(0o755)
    return script


def test_invalid_utf8_from_a_cli_stays_inside_the_refusal_contract(
    tmp_path, monkeypatch
):
    """Strict decoding raised through `_probe`'s except clause as a traceback.

    UnicodeDecodeError is neither OSError nor SubprocessError, so `main()`,
    which catches only Refusal, exited 1 with a traceback where the module
    documents exit 2 and one line.
    """
    script = _fake_cli(tmp_path, "badcodex", r"printf 'codex-cli \377\376 0.154.0\n'")
    monkeypatch.setenv("PERCH_CODEX_BIN", str(script))
    assert perch.check_version("codex") == "0.154.0"

    mute = _fake_cli(tmp_path, "mutecodex", r"printf '\377\376\n'")
    monkeypatch.setenv("PERCH_CODEX_BIN", str(mute))
    with pytest.raises(perch.Refusal):
        perch.check_version("codex")


def test_the_cli_reports_a_refusal_as_one_line_and_exit_two(tmp_path):
    mute = _fake_cli(tmp_path, "mutecodex", r"printf '\377\376\n'")
    done = subprocess.run(
        [sys.executable, str(REPO / "bin" / "idh"), "check", "harness", "codex"],
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env={**child_env(), "PERCH_CODEX_BIN": str(mute)},
    )
    assert done.returncode == 2, done
    assert done.stderr.startswith("idh: ")
    assert "Traceback" not in done.stderr


@pytest.mark.parametrize(
    "body",
    (
        "echo 'bundled with node 20.11.0' >&2\necho 'codex-cli 0.154.0'\n",
        "echo '' >&2\necho 'codex-cli 0.154.0'\n",
    ),
    ids=("banner-on-stderr", "empty-stderr"),
)
def test_a_decoy_version_on_the_other_stream_is_not_adopted(
    tmp_path, monkeypatch, body
):
    script = _fake_cli(tmp_path, "noisycodex", body)
    monkeypatch.setenv("PERCH_CODEX_BIN", str(script))
    assert perch.check_version("codex") == "0.154.0"


@pytest.mark.parametrize(
    "body",
    (
        "echo 'bundled with node 20.11.0'\necho 'codex-cli 0.154.0'\n",
        "echo 'codex-cli 0.154.0'\necho 'see 1.2.3 for details'\n",
    ),
    ids=("decoy-first", "decoy-after"),
)
def test_an_ambiguous_version_answer_refuses_rather_than_picking(
    tmp_path, monkeypatch, body
):
    """A decoy ahead of the real answer flipped the floor.

    `parse_version` takes the first semver it is handed, so codex 0.154.0
    behind a "node 20.11.0" banner read as 20.11.0 — which clears a 0.154.0
    minimum. Two candidate lines is an unknown version, and this module does
    not pass unknown versions.
    """
    script = _fake_cli(tmp_path, "noisycodex", body)
    monkeypatch.setenv("PERCH_CODEX_BIN", str(script))
    with pytest.raises(perch.Refusal, match="version-like"):
        perch.check_version("codex")
