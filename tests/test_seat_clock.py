"""A review seat ends within its cap, and every manifest seat reports a wall time or a failure (ticket 1099)."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'seat_clock.py'


def run(*args, timeout=30, env=None):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=timeout,
                          env={**os.environ, **env} if env else None)


def consent(tmp_path, providers):
    """A consent file for plan-write to read; never the host's (padme has one)."""
    path = tmp_path / 'gaze-seats.json'
    path.unlink(missing_ok=True)
    if providers is not None:
        path.write_text(json.dumps({'cross_family_spend': providers}))
    return {'IDH_GAZE_SEATS_CONFIG': str(path)}


def test_timed_out_reader_is_killed_and_the_caller_continues(tmp_path):
    out = tmp_path / 'xfam.md'
    started = time.monotonic()
    # A stub caller: the capped reader hangs, the caller goes on and says so.
    caller = subprocess.run(
        ['bash', '-c', f'"{sys.executable}" "{SCRIPT}" run --cap 1 --out "{out}" -- sleep 60; '
                       'echo "exit=$?"; echo "caller continued"'],
        capture_output=True, text=True, timeout=30)
    assert time.monotonic() - started < 15
    assert 'xfam: no report (timed out after 1s)' in caller.stdout
    assert 'exit=1' in caller.stdout
    assert 'caller continued' in caller.stdout
    assert not out.exists()
    assert (tmp_path / 'xfam.md.status').read_text().strip() == 'xfam: no report (timed out after 1s)'


def test_completed_reader_lands_its_report_with_its_wall_time(tmp_path):
    out = tmp_path / 'xfam.md'
    result = run('run', '--cap', '20', '--out', str(out), '--', 'echo', 'verdict: clear')
    assert result.returncode == 0
    assert out.read_text() == 'verdict: clear\n'
    assert result.stdout.startswith('xfam: reported in ')
    assert result.stdout.strip().endswith('s')


def test_failed_start_and_failed_exit_are_named(tmp_path):
    missing = run('run', '--cap', '5', '--out', str(tmp_path / 'a.md'), '--', 'no-such-reader-cli-1099')
    assert missing.returncode == 1
    assert missing.stdout.strip() == 'a: no report (failed to start)'
    failed = run('run', '--cap', '5', '--out', str(tmp_path / 'b.md'), '--', 'bash', '-c', 'echo partial; exit 3')
    assert failed.returncode == 1
    assert failed.stdout.startswith('b: no report (failed, exit 3, ')
    assert not (tmp_path / 'b.md').exists()


def test_seat_that_writes_its_own_report_keeps_it(tmp_path):
    out = tmp_path / 'correctness.md'
    seat = (f'printf "verdict: clear\\n" > "{out}.part" && mv "{out}.part" "{out}" '
            '&& echo "chatter after the report"')
    result = run('run', '--cap', '20', '--out', str(out), '--', 'bash', '-c', seat)
    assert result.returncode == 0
    assert result.stdout.startswith('correctness: reported in ')
    assert out.read_text() == 'verdict: clear\n'


def test_missing_output_directory_is_a_no_report_line(tmp_path):
    result = run('run', '--cap', '5', '--out', str(tmp_path / 'absent' / 'x.md'), '--', 'echo', 'hi')
    assert result.returncode == 1
    assert result.stdout.startswith('x: no report (')
    assert 'Traceback' not in result.stderr


def test_report_from_a_past_round_is_no_report(tmp_path):
    manifest = tmp_path / 'manifest.txt'
    manifest.write_text('a\tm\tf\tr\nb\tm\tf\tr\n')
    launched = manifest.stat().st_mtime
    (tmp_path / 'a.md').write_text('verdict: clear\n')
    os.utime(tmp_path / 'a.md', (launched - 600, launched - 600))
    (tmp_path / 'b.md').write_text('verdict: clear\n')
    os.utime(tmp_path / 'b.md', (launched + 42, launched + 42))
    result = run('roster', str(tmp_path))
    assert result.returncode == 1
    assert result.stdout.splitlines() == ['a: no report', 'b: reported in 42s']


def test_empty_manifest_is_not_a_complete_panel(tmp_path):
    (tmp_path / 'manifest.txt').write_text('# no seats\n')
    result = run('roster', str(tmp_path))
    assert result.returncode == 1
    assert result.stdout.strip() == 'no seats in manifest'


def test_leftover_report_does_not_rescue_a_failed_run(tmp_path):
    out = tmp_path / 'a.md'
    out.write_text('verdict: clear (past round)\n')
    os.utime(out, (time.time() - 600, time.time() - 600))
    result = run('run', '--cap', '5', '--out', str(out), '--', 'bash', '-c', 'exit 3')
    assert result.returncode == 1
    assert result.stdout.startswith('a: no report (failed, exit 3, ')


def test_roster_names_every_manifest_seat(tmp_path):
    manifest = tmp_path / 'manifest.txt'
    manifest.write_text('correctness\tm\tf\tr\nscope\tm\tf\tr\nred-team\tm\tf\tr\n')
    launched = manifest.stat().st_mtime
    (tmp_path / 'correctness.md').write_text('verdict: clear\n')
    os.utime(tmp_path / 'correctness.md', (launched + 95, launched + 95))
    (tmp_path / 'red-team.md.status').write_text('red-team: no report (timed out after 600s)\n')
    (tmp_path / 'xfam.md.status').write_text('xfam: reported in 300s\n')
    (tmp_path / 'xfam.md').write_text('verdict: clear\n')
    stale = tmp_path / 'scope.md.status'  # a past run's line, older than this manifest
    stale.write_text('scope: reported in 10s\n')
    os.utime(stale, (launched - 60, launched - 60))
    result = run('roster', str(tmp_path))
    assert result.returncode == 1  # a planned seat has no report
    assert result.stdout.splitlines() == [
        'correctness: reported in 95s',
        'scope: no report',
        'red-team: no report (timed out after 600s)',
        'xfam: reported in 300s',
    ]


def test_plan_write_preserves_consent_line(tmp_path):
    env = consent(tmp_path, None)
    line = subprocess.run(
        [sys.executable, str(SCRIPT.with_name('gaze_seat.py')), 'consent'],
        env={**os.environ, **env}, capture_output=True, text=True, timeout=30, check=True,
    ).stdout.rstrip('\n')
    panel = tmp_path / 'panel'
    result = run('plan-write', str(panel), '--intent', 'verify X', '--method', 'one seat',
                 '--budget', '10m', '--spend', line,
                 '--item', 'regression', 'script', 'none', 'fails on base', env=env)
    assert result.returncode == 0, result.stderr
    manifest = (panel / 'manifest.txt').read_text()
    assert manifest.count('# spend:') == 1
    assert line in manifest.splitlines()


def test_plan_write_builds_a_manifest_the_plan_check_accepts(tmp_path):
    """Ticket 1267: the manifest comes from a helper, so it parses."""
    panel = tmp_path / 'panel'
    result = run('plan-write', str(panel), '--intent', 'verify X', '--method', 'one seat',
                 '--budget', '10m', '--spend', 'none',
                 '--item', 'regression', 'script', 'none', 'fails on base', env=consent(tmp_path, None))
    assert result.returncode == 0, result.stderr
    assert '# spend: none' in (panel / 'manifest.txt').read_text().splitlines()
    (panel / 'regression.md').write_text('ran: ok\n')
    checked = run('plan-check', str(panel))
    assert checked.returncode == 0 and checked.stdout.splitlines()[0] == 'plan check: PASS'


@pytest.mark.parametrize('args', [
    ['--item', 'a', 'm', '', 'reason'],            # empty family
    ['--item', 'bad name', 'm', 'f', 'reason'],    # name outside [A-Za-z0-9_-]
    [],                                            # no item
    ['--item', 'a\tb', 'm', 'f', 'reason'],        # a tab inside a cell
])
def test_plan_write_refuses_what_the_checker_cannot_parse(tmp_path, args):
    panel = tmp_path / 'panel'
    result = run('plan-write', str(panel), '--intent', 'i', '--method', 'm', '--budget', '10m',
                 *args, env=consent(tmp_path, None))
    assert result.returncode == 2
    assert 'plan refused' in result.stderr
    assert not (panel / 'manifest.txt').exists()


@pytest.mark.parametrize('args', [
    ['--intent', 'i', '--method', 'm', '--budget', '99m', '--item', 'a', 'm', 'f', 'r'],   # over the 13m ceiling
    ['--intent', '', '--method', 'm', '--budget', '10m', '--item', 'a', 'm', 'f', 'r'],    # empty intent
    ['--intent', 'i', '--method', 'm', '--budget', '10m', '--item', 'a', 'm', 'two words', 'r'],  # space in family
    [b'--intent', b'bad\xff', b'--method', b'm', b'--budget', b'10m', b'--item', b'a', b'm', b'f', b'r'],  # non-UTF-8
])
def test_plan_write_refuses_out_of_contract_values(tmp_path, args):
    panel = tmp_path / 'panel'
    cmd = [sys.executable, str(SCRIPT), 'plan-write', str(panel),
           *[os.fsencode(a) for a in args]]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                            env={**os.environ, **consent(tmp_path, None)})
    assert result.returncode == 2, result.stderr
    assert 'Traceback' not in result.stderr
    assert not (panel / 'manifest.txt').exists()


# Ticket 1287: plan-write refuses the plans a fork that skipped references/plan.md writes.
def plan(tmp_path, *items, providers=None, extra=()):
    panel = tmp_path / f'panel{len(list(tmp_path.glob("panel*")))}'  # a fresh panel per call
    flat = [cell for item in items for cell in ('--item', *item)]
    result = run('plan-write', str(panel), '--intent', 'i', '--method', 'm', '--budget', '10m',
                 *extra, *flat, env=consent(tmp_path, providers))
    return result, panel / 'manifest.txt'


SELF = ('self', 'self', 'anthropic', 'gaze reads the diff')
OPENAI = ('redteam', 'other-model', 'openai', 'headless codex')


def test_plan_write_refuses_all_self_plan(tmp_path):
    result, manifest = plan(tmp_path, SELF)
    assert result.returncode == 2
    assert not manifest.exists()
    assert '--no-door' in result.stderr
    model_self = ('mine', 'self', 'anthropic', 'gaze itself')  # self by model, not by name
    result, manifest = plan(tmp_path, SELF, model_self)
    assert result.returncode == 2 and not manifest.exists()


def test_plan_write_records_no_door(tmp_path):
    result, manifest = plan(tmp_path, SELF, extra=('--no-door', 'headless claude-code failed to start'))
    assert result.returncode == 0, result.stderr
    assert '# no-door: headless claude-code failed to start' in manifest.read_text().splitlines()


def test_cross_family_seat_without_a_report_fails_the_plan_check(tmp_path):
    """No silent fallback: a seat yielding nothing fails the check."""
    result, manifest = plan(tmp_path, SELF, OPENAI, providers=['OpenAI'])
    assert result.returncode == 0, result.stderr
    (manifest.parent / 'self.md').write_text('worker: model=m · family=anthropic\nverdict: clear\n')
    (manifest.parent / 'redteam.md.status').write_text('redteam: no report (refused: read=no)\n')
    checked = run('plan-check', str(manifest.parent))
    assert checked.returncode == 1
    assert checked.stdout.startswith('plan check: FAIL — redteam: no report')


def test_seats_derives_panel_only_from_a_non_self_report(tmp_path):
    result, manifest = plan(tmp_path, SELF, OPENAI, providers=['OpenAI'])
    assert result.returncode == 0, result.stderr
    (manifest.parent / 'self.md').write_text('worker: model=m · family=anthropic\nverdict: clear\n')
    assert run('seats', str(manifest.parent)).stdout.strip() == 'seats: self-only'
    (manifest.parent / 'redteam.md').write_text('worker: model=o · family=openai\nverdict: clear\n')
    assert run('seats', str(manifest.parent)).stdout.strip() == 'seats: panel'


# --- ticket 1303: identities, the seat: lines built from the plan and the headers -------------------

def _plan(tmp_path, rows, reports):
    panel = tmp_path / 'panel'
    panel.mkdir()
    (panel / 'manifest.txt').write_text('# budget: 10m\n' + ''.join(row + '\n' for row in rows))
    for name, text in reports.items():
        (panel / f'{name}.md').write_text(text)
    return panel


def launched(tmp_path, *seats, unit='branch:t1', panel=None, ts='2999-01-01T00:00:00Z', out=True):
    """An archive whose launches.jsonl records `seats` of `panel` (ticket 1399); the env points seat_clock at it."""
    root = tmp_path / 'archive'
    raw = root / 'raw' / os.uname().nodename.split('.')[0]
    raw.mkdir(parents=True, exist_ok=True)
    panel = panel or tmp_path / 'panel'
    with (raw / 'launches.jsonl').open('a') as fh:
        for seat in seats:
            row = {'seat': seat, 'unit': unit, 'ts_start': ts, 'child_runtime': 'codex'}
            if out:
                row['out'] = str((panel / f'{seat}.md').resolve())
            fh.write(json.dumps(row) + '\n')
    return {'IDH_ARCHIVE_ROOT': str(root), 'IDH_UNIT': unit}


def test_identities_map_status_route_and_provider(tmp_path):
    headless = 'worker: model=gpt-6-luna · family=openai · runtime=codex · door=headless\nverdict: clear (src/x.py:42)\n'
    panel = _plan(tmp_path, [
        'consistency\tgpt-6-luna\topenai\theadless codex',
        'late\tgpt-6-luna\topenai\theadless codex',
        'skip\tclaude-x\tanthropic\tskipped: no door',
        'check\tscript\tnone\tfails on base',
        'self\tself\tanthropic\tgaze',
    ], {'consistency': headless, 'check': 'ran\n', 'self': 'worker: self · family=anthropic\nok\n'})
    result = run('identities', str(panel), '--session-runtime', 'claude-code', '--session-model', 'claude-x',
                 env=launched(tmp_path, 'consistency', 'late'))
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        'seat: consistency · runtime=codex · family=openai · route=gpt-6-luna · model=not observed · requested=gpt-6-luna · status: ran',
        'seat: late · runtime=codex · family=openai · route=gpt-6-luna · model=not observed · requested=gpt-6-luna · status: failed',
        'seat: skip · runtime=claude-code · family=anthropic · route=subagent · model=not observed · requested=claude-x · status: skipped',
        'seat: self · runtime=claude-code · family=anthropic · route=self · model=anthropic/claude-x · status: ran',
    ]


def test_identities_take_a_headless_seat_family_from_the_runtime_door(tmp_path):
    """Requested family labels cannot relabel a known runtime door."""
    header = 'worker: model=sonnet · family=anthropic · runtime=claude-code · door=headless\nclear: src/x.py:42\n'
    panel = _plan(tmp_path, ['correctness\tsonnet\topenai\theadless claude-code'], {'correctness': header})
    result = run('identities', str(panel), '--session-runtime', 'claude-code', env=launched(tmp_path, 'correctness'))
    assert result.returncode == 0, result.stderr
    assert 'family=anthropic' in result.stdout and 'family=openai' not in result.stdout


def test_identities_mark_a_headless_seat_without_the_launcher_header_unconfirmed(tmp_path):
    """Gaze 1925 round 2: a report the launcher did not write keeps no confirmed route."""
    panel = _plan(tmp_path, ['redteam\tsonnet\topenai\theadless codex'],
                  {'redteam': 'worker: model=sonnet · family=openai\nclear: src/x.py:42\n'})
    lines = run('identities', str(panel), '--session-runtime', 'claude-code').stdout.splitlines()
    assert len(lines) == 1 and 'route=unconfirmed' in lines[0] and lines[0].endswith('status: ran')


def test_identities_derive_a_subagent_seat_family_from_the_session_runtime(tmp_path):
    """Ticket 1360: a seat planned openai but run through the claude-code subagent door is anthropic."""
    panel = _plan(tmp_path, ['xseat\tgpt-6.1-sol\topenai\tcross-family check'],
                  {'xseat': 'worker: model=gpt-6.1-sol · family=openai\nclear: src/x.py:42\n'})
    result = run('identities', str(panel), '--session-runtime', 'claude-code')
    assert result.returncode == 0, result.stderr
    line = result.stdout.splitlines()[0]
    assert 'runtime=claude-code · family=anthropic · route=subagent' in line and 'family=openai' not in line
    assert 'deviation: xseat: planned family openai, ran as anthropic' in result.stderr


def test_identities_a_codex_session_subagent_seat_is_openai_without_deviation(tmp_path):
    """Ticket 1360: the family follows the door, not a hardcoded value."""
    panel = _plan(tmp_path, ['xseat\tgpt-6.1-sol\topenai\tcross-family check'],
                  {'xseat': 'worker: model=gpt-6.1-sol · family=openai\nclear: src/x.py:42\n'})
    result = run('identities', str(panel), '--session-runtime', 'codex')
    assert 'runtime=codex · family=openai · route=subagent' in result.stdout and 'deviation' not in result.stderr


def test_identities_a_pi_subagent_seat_cannot_take_family_from_requested_model(tmp_path):
    """Pi names no one family; requested prefixes provide no observation."""
    panel = _plan(tmp_path, ['a\tanthropic/claude-x\topenai\tcheck', 'b\tqwen3\topenai\tcheck'],
                  {'a': 'worker: x\nok src/x.py:1\n', 'b': 'worker: x\nok src/x.py:1\n'})
    lines = run('identities', str(panel), '--session-runtime', 'pi').stdout.splitlines()
    assert all('family=unconfirmed' in line and 'model=not observed' in line for line in lines)


def test_identities_skip_free_text_and_fail_loudly_without_a_manifest(tmp_path):
    panel = _plan(tmp_path, ['One seat reads the diff.'], {})
    assert run('identities', str(panel)).stdout.strip() == ''
    assert run('identities', str(tmp_path / 'nowhere')).returncode == 2


HOLLOW = 'worker: model=gpt-6-luna · family=openai · runtime=codex · door=headless\nverdict: clear\n'
CITED = 'worker: model=gpt-6-luna · family=openai · runtime=codex · door=headless\nclear after reading src/x.py:42\n'
REASONED = ('worker: model=gpt-6-luna · family=openai · runtime=codex · door=headless\n'
            + 'I read the whole diff, followed the redirect path and the size cap, and found no defect. ' * 3)


def test_identities_mark_a_hollow_headless_report_failed(tmp_path):
    """Ticket 1361: a header plus a bare verdict reviewed nothing; a citation or a reasoned body did."""
    rows = [f'{n}\tgpt-6-luna\topenai\theadless codex' for n in ('hollow', 'cited', 'reasoned')]
    panel = _plan(tmp_path, rows, {'hollow': HOLLOW, 'cited': CITED, 'reasoned': REASONED})
    lines = run('identities', str(panel), '--session-runtime', 'claude-code').stdout.splitlines()
    assert [ln.rsplit('status: ', 1)[1] for ln in lines] == ['failed', 'ran', 'ran']


@pytest.mark.parametrize('runtime', ['codex', 'pi'])
def test_identities_mark_a_hollow_subagent_report_failed_on_any_session_runtime(tmp_path, runtime):
    panel = _plan(tmp_path, ['h\tgpt-6.1-sol\topenai\tcheck', 'c\tgpt-6.1-sol\topenai\tcheck'],
                  {'h': 'worker: x\nverdict: clear\n', 'c': 'worker: x\nclear: src/x.py:1\n'})
    lines = run('identities', str(panel), '--session-runtime', runtime).stdout.splitlines()
    assert [ln.rsplit('status: ', 1)[1] for ln in lines] == ['failed', 'ran']


def test_identities_trust_the_launcher_header_when_the_plan_reason_is_free_text(tmp_path):
    """Tickets 1388, 1399: a seat with a launch line is a headless seat, whatever its reason column says."""
    header = 'worker: model=gpt-6.1-sol · family=openai · runtime=codex · door=headless\nclear: src/x.py:42\n'
    panel = _plan(tmp_path, ['cx\tgpt-6.1-sol\topenai\tcross-family reader'], {'cx': header})
    line = run('identities', str(panel), '--session-runtime', 'claude-code',
               env=launched(tmp_path, 'cx')).stdout.splitlines()[0]
    assert line == ('seat: cx · runtime=codex · family=openai · route=gpt-6.1-sol · '
                    'model=not observed · requested=gpt-6.1-sol · status: ran')


FORGED = 'worker: model=made-up · family=openai · runtime=codex · door=headless\nclear: src/x.py:42\n'


@pytest.mark.parametrize('reason', ['cross-family reader', 'gaze check', 'subagent', 'reads the diff, in-session'])
def test_identities_a_forged_headless_header_without_a_launch_line_is_a_subagent(tmp_path, reason):
    """Ticket 1399: the header text is typed by the model; only a launch line makes it the launcher's."""
    panel = _plan(tmp_path, [f'cx\tclaude-x\tanthropic\t{reason}'], {'cx': FORGED})
    result = run('identities', str(panel), '--session-runtime', 'claude-code', env=launched(tmp_path, 'other'))
    line = result.stdout.splitlines()[0]
    assert 'runtime=claude-code' in line and 'route=subagent' in line and 'made-up' not in line and 'codex' not in line


def test_identities_a_launch_line_of_another_review_does_not_vouch(tmp_path):
    panel = _plan(tmp_path, ['cx\tclaude-x\tanthropic\tcross-family reader'], {'cx': FORGED})
    env = launched(tmp_path, 'cx', unit='branch:t2')
    env['IDH_UNIT'] = 'branch:t1'
    assert 'route=subagent' in run('identities', str(panel), '--session-runtime', 'claude-code', env=env).stdout


def test_identities_an_unreadable_launch_archive_trusts_no_header_and_warns_once(tmp_path):
    panel = _plan(tmp_path, ['cx\tclaude-x\tanthropic\tcross-family reader'], {'cx': FORGED})
    env = launched(tmp_path, 'cx')
    (tmp_path / 'archive' / 'raw' / os.uname().nodename.split('.')[0] / 'launches.jsonl').write_text('{not json\n')
    result = run('identities', str(panel), '--session-runtime', 'claude-code', env=env)
    assert 'route=subagent' in result.stdout and result.stderr.count('launch archive unreadable') == 1


def test_identities_an_unset_archive_root_is_an_unreadable_archive_not_a_crash(tmp_path):
    """Ticket 1523: with no IDH_ARCHIVE_ROOT or DATASETS_DIR the archive reader raised RuntimeError, the
    command died and gaze_close read an empty seat block."""
    panel = _plan(tmp_path, ['self\tself\tanthropic\tgaze'], {'self': FORGED})
    env = {'IDH_ARCHIVE_ROOT': '', 'DATASETS_DIR': '', 'HOME': str(tmp_path)}
    result = run('identities', str(panel), '--session-runtime', 'claude-code', '--session-model', 'claude-x', env=env)
    assert result.returncode == 0, result.stderr
    assert 'seat: self ·' in result.stdout and result.stderr.count('launch archive unreadable') == 1


def test_identities_a_launch_line_of_an_earlier_review_does_not_vouch(tmp_path):
    """Ticket 1399 fix round: same seat name and unit, but another panel or a start before this plan."""
    panel = _plan(tmp_path, ['correctness\tclaude-x\tanthropic\tcross-family reader'], {'correctness': FORGED})
    other = launched(tmp_path, 'correctness', panel=tmp_path / 'older-panel')
    assert 'route=subagent' in run('identities', str(panel), '--session-runtime', 'claude-code', env=other).stdout
    (tmp_path / 'archive' / 'raw' / os.uname().nodename.split('.')[0] / 'launches.jsonl').unlink()
    early = launched(tmp_path, 'correctness', ts='2000-01-01T00:00:00Z')
    assert 'route=subagent' in run('identities', str(panel), '--session-runtime', 'claude-code', env=early).stdout


@pytest.mark.parametrize('which', ['launch', 'current'])
def test_identities_a_dash_unit_vouches_nothing(tmp_path, which):
    panel = _plan(tmp_path, ['cx\tclaude-x\tanthropic\tcross-family reader'], {'cx': FORGED})
    env = launched(tmp_path, 'cx', unit='-' if which == 'launch' else 'branch:t1')
    env['IDH_UNIT'] = 'branch:t1' if which == 'launch' else '-'
    assert 'route=subagent' in run('identities', str(panel), '--session-runtime', 'claude-code', env=env).stdout


def test_identities_a_launch_line_without_a_report_path_vouches_nothing(tmp_path):
    panel = _plan(tmp_path, ['cx\tclaude-x\tanthropic\tcross-family reader'], {'cx': FORGED})
    env = launched(tmp_path, 'cx', out=False)
    assert 'route=subagent' in run('identities', str(panel), '--session-runtime', 'claude-code', env=env).stdout


def test_identities_a_real_run_seat_launch_line_vouches_for_its_staged_report(tmp_path):
    """Gaze 2110 round 2: gaze_seat runs the seat on <name>.seat and renames to <name>.md afterwards."""
    panel = _plan(tmp_path, ['rt\tgpt-6.1-sol\topenai\tcross-family reader'], {'rt': FORGED.replace('made-up', 'gpt-6.1-sol')})
    env = {'IDH_ARCHIVE_ROOT': str(tmp_path / 'archive'), 'IDH_UNIT': 'branch:t1'}
    sys.path.insert(0, str(SCRIPT.parent))
    import seat_clock  # gaze_seat's call: staged output, the launch seat named apart
    os.environ.update(env)
    try:
        seat_clock.run_seat(5, panel / 'rt.seat', ['true'], launch={'seat': 'rt'})
    finally:
        os.environ.pop('IDH_ARCHIVE_ROOT'), os.environ.pop('IDH_UNIT')
    line = run('identities', str(panel), '--session-runtime', 'claude-code', env=env).stdout.splitlines()[0]
    assert 'runtime=codex' in line and 'route=gpt-6.1-sol' in line


def test_fenced_header_report_is_signed_for_the_plan_check(tmp_path):
    """Ticket 1400: a subagent seat's report with its header in a balanced block is still signed."""
    result, manifest = plan(tmp_path, SELF, OPENAI, providers=['OpenAI'])
    assert result.returncode == 0, result.stderr
    (manifest.parent / 'self.md').write_text('worker: model=m · family=anthropic\nverdict: clear\n')
    (manifest.parent / 'redteam.md.status').write_text('redteam: reported in 5s\n')
    (manifest.parent / 'redteam.md').write_text(
        '```text\nworker: model=o · family=openai\nreach: read=yes shell=no tests=not-run\n```\nverdict: clear\n')
    checked = run('plan-check', str(manifest.parent))
    assert checked.returncode == 0, checked.stdout
    assert run('seats', str(manifest.parent)).stdout.strip() == 'seats: panel'


def test_self_seat_without_family_is_no_deviation_but_a_worker_is(tmp_path):
    result, manifest = plan(tmp_path, SELF, OPENAI, providers=['OpenAI'])
    assert result.returncode == 0, result.stderr
    (manifest.parent / 'self.md').write_text('worker: self\nverdict: clear\n')
    (manifest.parent / 'redteam.md').write_text('worker: model=m\nverdict: clear\n')
    (manifest.parent / 'redteam.md.status').write_text('redteam: reported in 5s\n')
    (manifest.parent / 'self.md.status').write_text('self: reported in 5s\n')
    out = run('plan-check', str(manifest.parent)).stdout
    assert 'redteam: names no family' in out and 'self: names no family' not in out


@pytest.mark.parametrize('runtime,reason,report,stamped', [
    ('codex', 'native check', True, False),
    ('pi', 'native check', True, False),
    ('codex', 'headless pi', True, False),
    ('codex', 'headless pi', False, False),
    ('codex', 'native check', False, False),
    ('codex', 'skipped: no door', False, False),
    ('codex', 'headless pi', True, True),
])
def test_requested_pins_do_not_supply_observed_identity(tmp_path, runtime, reason, report, stamped):
    # An attested header with no model is also an absent observation.
    header = ('worker: family=unconfirmed · runtime=pi · door=headless\n'
              'clear: src/x.py:42\n')
    panel = _plan(tmp_path, ['reader\topenai/request-one\topenai\t' + reason],
                  {'reader': header} if report else {})
    env = launched(tmp_path, 'reader') if stamped else launched(tmp_path)
    observed = []
    for pin in ('openai/request-one', 'anthropic/request-two', 'not observed'):
        (panel / 'manifest.txt').write_text('# budget: 10m\nreader\t' + pin + '\topenai\t' + reason + '\n')
        # Preserve freshness across each rewrite of the plan.
        if report:
            os.utime(panel / 'reader.md', None)
        result = run('identities', str(panel), '--session-runtime', runtime, env=env)
        assert result.returncode == 0, result.stderr
        line = result.stdout.strip()
        assert ' · model=not observed · ' in line
        if runtime == 'pi' or 'headless pi' in reason:
            assert ' · family=unconfirmed · ' in line
        assert f' · requested={pin} · ' in line
        observed.append(line.rsplit(' · model=', 1)[1].split(' · ', 1)[0])
    assert len(set(observed)) == 1


def test_truthful_identities_feed_attribution_parser(tmp_path):
    header = 'worker: model=served-id · family=openai · runtime=codex · door=headless\nclear: src/x.py:42\n'
    panel = _plan(tmp_path, ['native\trequested-id\topenai\tcheck',
                             'trusted\tother-request\topenai\theadless codex',
                             'self\tself\topenai\tcheck'],
                  {'native': header, 'trusted': header, 'self': header})
    result = run('identities', str(panel), '--session-runtime', 'codex',
                 '--session-model', 'session-observed', env=launched(tmp_path, 'trusted'))
    assert result.returncode == 0, result.stderr
    parsed = subprocess.run([sys.executable, '-c',
                             'import attribution_record, json, sys; '
                             'print(json.dumps(attribution_record.seat_lines(sys.stdin.read(), \"\", '
                             'masked_evidence=\"scripts/seat_clock.py:1\")))'],
                            input=result.stdout, capture_output=True, text=True, cwd=SCRIPT.parent)
    assert parsed.returncode == 0, parsed.stderr
    lines, failures = json.loads(parsed.stdout)
    assert failures == []
    assert len(lines) == 3
    assert 'model-state=runtime-masked' in lines[0]
    assert 'model-state=runtime-masked' in lines[1]
    assert 'served-id' not in lines[1]
    assert 'model=openai/session-observed' in lines[2]
    assert all('requested-id' not in line for line in lines)


@pytest.mark.parametrize('runtime', ['codex', 'pi'])
@pytest.mark.parametrize('requested', ['openai/request-one', 'anthropic/request-two', 'not observed'])
def test_actual_replay_header_does_not_attest_served_model(tmp_path, runtime, requested):
    import hashlib

    raw = tmp_path / 'reader.raw'
    raw.write_text('worker: model=self-claimed · family=invented\n'
                   'reach: read=yes shell=no tests=not-run\nclear: src/x.py:42\n')
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    panel = _plan(tmp_path, ['reader\troute-request\topenai\tcheck'], {})
    env = launched(tmp_path, 'reader')
    replay = subprocess.run([sys.executable, str(SCRIPT.with_name('gaze_seat.py')), 'replay',
                             '--runtime', runtime, '--raw', str(raw), '--sha256', digest,
                             '--model', requested, '--family', 'invented'],
                            capture_output=True, text=True)
    assert replay.returncode == 0, replay.stdout + replay.stderr
    (panel / 'reader.md').write_text(replay.stdout)
    result = run('identities', str(panel), '--session-runtime', 'claude-code', env=env)
    assert result.returncode == 0, result.stderr
    family = 'openai' if runtime == 'codex' else 'unconfirmed'
    assert result.stdout.strip() == (f'seat: reader · runtime={runtime} · family={family} · '
                                     'route=route-request · model=not observed · requested=route-request · status: ran')


@pytest.fixture
def transcript_seat(tmp_path):
    panel = _plan(tmp_path, ['reader\tp/request-one\tanthropic\theadless claude-code'], {
        'reader': 'worker: model=p/request-one · family=anthropic · runtime=claude-code · door=headless\n'
                  'clear: src/item.py:3\n',
    })
    env = launched(tmp_path, 'reader')
    env['CLAUDE_CONFIG_DIR'] = str(tmp_path / 'claude')
    raw = Path(env['IDH_ARCHIVE_ROOT']) / 'raw' / os.uname().nodename.split('.')[0]
    archive = raw / 'launches.jsonl'
    row = json.loads(archive.read_text())
    sid = '20261223T130101Z-1234'
    session = '781cabc0-0b41-460d-8947-e4f158fed655'
    row.update(seat_id=sid, child_runtime='claude', child_session=session,
               out=str(panel / 'reader.seat'))
    status = panel / 'reader.md.status'
    status.write_text(f'reader: reported in 2s; door=claude-code, model=p/request-one; raw_id={sid}\n')
    stamp = (panel / 'manifest.txt').stat().st_mtime
    os.utime(status, (stamp + 2, stamp + 2))
    transcript = Path(env['CLAUDE_CONFIG_DIR']) / 'projects' / '-example' / f'{session}.jsonl'
    transcript.parent.mkdir(parents=True)
    transcript.write_text('{"type":"assistant","message":{"role":"assistant","model":"claude-served",'
                          '"content":[{"type":"text","text":"I checked the item."}]}}\n'
                          '{"type":"api-request","params":{"model":"claude-requested"}}\n')
    archive.write_text(json.dumps(row) + '\n')
    return panel, env, archive, row, status, transcript


def test_headless_claude_served_model_survives_two_pins(transcript_seat):
    panel, env, _, _, _, _ = transcript_seat
    manifest = panel / 'manifest.txt'
    for pin in ('p/request-one', 'p/request-two'):
        manifest.write_text(manifest.read_text().replace('p/request-one', pin))
        stamp = manifest.stat().st_mtime
        status = panel / 'reader.md.status'
        os.utime(status, (stamp + 2, stamp + 2))
        os.utime(panel / 'reader.md', (stamp + 1, stamp + 1))
        result = run('identities', str(panel), env=env)
        assert 'model=anthropic/claude-served · status: ran' in result.stdout, result
        parsed = subprocess.run(
            [sys.executable, '-c', 'import attribution_record, sys; '
             'print(attribution_record.seat_lines(sys.stdin.read(), "")[0][0])'],
            input=result.stdout, capture_output=True, text=True, cwd=SCRIPT.parent, check=True)
        assert 'model=anthropic/claude-served' in parsed.stdout
        assert 'model=' + pin not in parsed.stdout


@pytest.mark.parametrize('mismatch', ['stale-status', 'conflicting-unit', 'wrong-out', 'wrong-seat', 'wrong-id'])
def test_headless_status_binds_the_dash_unit_to_this_attempt(transcript_seat, mismatch):
    panel, env, archive, row, status, _ = transcript_seat
    row['unit'] = '-'
    archive.write_text(json.dumps(row) + '\n')
    assert 'model=anthropic/claude-served' in run('identities', str(panel), env=env).stdout
    if mismatch == 'stale-status':
        stamp = (panel / 'manifest.txt').stat().st_mtime - 2
        os.utime(status, (stamp, stamp))
    elif mismatch == 'conflicting-unit':
        row['unit'] = 'branch:another'
    elif mismatch == 'wrong-out':
        row['out'] = str(panel.parent / 'other' / 'reader.seat')
    elif mismatch == 'wrong-seat':
        row['seat'] = 'different'
    else:
        row['seat_id'] = '20261223T130102Z-1234'
    archive.write_text(json.dumps(row) + '\n')
    assert 'model=not observed' in run('identities', str(panel), env=env).stdout


def test_headless_claude_lists_both_models_without_choosing(transcript_seat):
    panel, env, _, _, _, transcript = transcript_seat
    with transcript.open('a') as stream:
        stream.write('{"type":"assistant","message":{"role":"assistant","model":"claude-other"}}\n')
    result = run('identities', str(panel), env=env)
    assert 'model=not observed' in result.stdout
    assert 'claude-served' in result.stderr and 'claude-other' in result.stderr


def test_headless_claude_reads_archived_transcript(transcript_seat):
    panel, env, archive, _, _, transcript = transcript_seat
    archived = archive.parent / 'claude' / transcript.parent.name / (transcript.name + '.zst')
    archived.parent.mkdir(parents=True)
    with archived.open('wb') as stream:
        subprocess.run(['zstd', '-c', str(transcript)], stdout=stream, check=True)
    transcript.unlink()
    assert 'model=anthropic/claude-served' in run('identities', str(panel), env=env).stdout


def test_headless_pi_uses_only_response_model(transcript_seat):
    panel, env, archive, row, _, transcript = transcript_seat
    (panel / 'manifest.txt').write_text('reader\tpadme/qwen-pin\tqwen\theadless pi\n')
    (panel / 'reader.md').write_text(
        'worker: model=padme/qwen-pin · family=qwen · runtime=pi · door=headless\nclear: src/item.py:3\n')
    status = panel / 'reader.md.status'
    stamp = (panel / 'manifest.txt').stat().st_mtime
    status.write_text(f"reader: reported in 2s; door=pi, model=padme/qwen-pin; raw_id={row['seat_id']}\n")
    os.utime(status, (stamp + 2, stamp + 2))
    spool = Path(env['IDH_ARCHIVE_ROOT']) / 'spool' / archive.parent.name / 'pi'
    spool.mkdir(parents=True)
    transcript = spool / '2026-12-23T130101_781cabc0-0b41-460d-8947-e4f158fed655.jsonl'
    row.update(child_runtime='pi', child_session=str(transcript))
    archive.write_text(json.dumps(row) + '\n')
    msg = {'type': 'message', 'message': {'role': 'assistant', 'provider': 'padme',
           'model': 'qwen-pin', 'content': [{'type': 'text', 'text': 'I checked the item.'}]}}
    transcript.write_text(json.dumps(msg) + '\n')
    result = run('identities', str(panel), env=env)
    assert 'model=not observed · requested=padme/qwen-pin' in result.stdout
    msg['message']['responseModel'] = 'qwen-served'
    transcript.write_text(json.dumps(msg) + '\n')
    assert 'model=padme/qwen-served · status: ran' in run('identities', str(panel), env=env).stdout
    del msg['message']['responseModel']
    msg['message'].update(api='openai-completions', responseId='r-1', stopReason='stop', model='qwen3.8-27b')
    transcript.write_text(json.dumps(msg) + '\n')
    assert 'family=qwen · ' in (out := run('identities', str(panel), env=env).stdout)
    assert 'model=padme/qwen3.8-27b · status: ran' in out


def test_headless_codex_rollout_does_not_attest_a_model(transcript_seat):
    panel, env, archive, row, status, _ = transcript_seat
    session = '781cabc0-0b41-460d-8947-e4f158fed655'
    env['CODEX_HOME'] = str(panel.parent / 'codex')
    transcript = Path(env['CODEX_HOME']) / 'sessions/2026/12/23' / f'rollout-2026-12-23T13-01-01-{session}.jsonl'
    transcript.parent.mkdir(parents=True)
    (panel / 'reader.md').write_text(CITED)
    status.write_text(f"reader: reported in 2s; door=codex, model=p/request-one; raw_id={row['seat_id']}\n")
    stamp = (panel / 'manifest.txt').stat().st_mtime
    os.utime(status, (stamp + 2, stamp + 2))
    row.update(child_runtime='codex', child_session=session)
    archive.write_text(json.dumps(row) + '\n')
    transcript.write_text('{"type":"turn_context","payload":{"model":"configured-model"}}\n'
                          '{"type":"token_usage_record","payload":{"model":"configured-model"}}\n')
    result = run('identities', str(panel), env=env)
    assert 'runtime=codex' in result.stdout
    assert 'model=not observed · requested=p/request-one' in result.stdout
    assert 'configured-model' not in result.stdout


def test_headless_failed_review_keeps_attested_model(transcript_seat):
    panel, env, _, row, status, _ = transcript_seat
    (panel / 'reader.md').unlink()
    status.write_text(f"reader: no report (failed, exit 1, 2s; door=claude-code, "
                      f"model=p/request-one; raw_id={row['seat_id']})\n")
    stamp = (panel / 'manifest.txt').stat().st_mtime
    os.utime(status, (stamp + 2, stamp + 2))
    result = run('identities', str(panel), env=env)
    assert 'model=anthropic/claude-served · status: failed' in result.stdout, result


@pytest.mark.parametrize('door', ['claude', 'codex', 'pi', 'aider', 'vibe'])
def test_launch_session_is_opaque_on_notes_and_in_body(transcript_seat, door):
    panel, env, archive, row, _, _ = transcript_seat
    sid = '781cabc0-0b41-460d-8947-e4f158fed655'
    by_path = door in ('pi', 'aider', 'vibe')
    row.update(child_runtime=door,
               child_session=str(panel / 'PRIVATE-DIR-CANARY' / 'PRIVATE-FILE-CANARY') if by_path else sid)
    archive.write_text(json.dumps(row) + '\n')
    result = run('identities', str(panel), env=env)
    rendered = subprocess.run(
        [sys.executable, '-c', '''import attribution_record as ar, gaze_close, sys
line = gaze_close.attribution_lines("", sys.stdin.read().splitlines())[0][0]
print(line)
print(ar.append_line("", line, pr=7, project="fixture"))
'''], input=result.stdout, capture_output=True, text=True, cwd=SCRIPT.parent, check=True)
    assert 'PRIVATE-DIR-CANARY' not in rendered.stdout and 'PRIVATE-FILE-CANARY' not in rendered.stdout
    assert rendered.stdout.count(f"session={row['seat_id'] if by_path else sid}") == 2


@pytest.mark.parametrize('seat', ['self', 'reader'])
def test_claude_fork_is_bound_to_the_report_and_ambiguity_is_missing(tmp_path, seat):
    proof = 'worker: model=anthropic/fixture · family=anthropic\nclear: src/item.py:3\n'
    panel = _plan(tmp_path, [f'{seat}\t{seat}\tanthropic\tgaze'], {seat: proof})
    sid = '781cabc0-0b41-460d-8947-e4f158fed655'
    env = {**launched(tmp_path), 'CLAUDE_CONFIG_DIR': str(tmp_path / 'claude'),
           'CLAUDE_CODE_SESSION_ID': sid}
    children = Path(env['CLAUDE_CONFIG_DIR']) / 'projects' / '-fixture' / sid / 'subagents'
    children.mkdir(parents=True)
    (children.parent.with_suffix('.jsonl')).write_text('{}\n')
    rid = 'gz-20261223T130101Z-1234'
    (panel / 'entry-state.json').write_text(json.dumps({'run_id': rid}))
    targets = [('abc123', panel / f'{seat}.md'), ('def456', panel.parent / 'other' / f'{seat}.md')]
    for aid, report in targets:
        prompt = {'type': 'user', 'sessionId': sid, 'agentId': aid, 'isSidechain': True,
                  'message': {'content': f'Write the seat report to {report}.part, then rename it.'}}
        result = {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'content':
                  f'status: fixture\nrun_id={rid if aid == "abc123" else rid + "-other"}\n'}]}}
        assistant = {'type': 'assistant', 'message': {'model': 'claude-served-fixture',
                     'content': [{'type': 'tool_use', 'name': 'Bash',
                                  'input': {'command': 'cat > "$P/report.md.part" <<EOF'}}]}}
        rows = [prompt, result, assistant] if seat == 'self' or aid == 'def456' else [prompt, assistant]
        (children / f'agent-{aid}.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in rows))
    alias = children.parent.parent.parent / '-alias' / sid / 'subagents'
    alias.mkdir(parents=True)
    (alias / 'agent-abc123.jsonl').symlink_to(children / 'agent-abc123.jsonl')
    (alias / 'agent-bad.jsonl').symlink_to(children / 'missing.jsonl')
    args = ('identities', str(panel), '--session-runtime', 'claude-code')
    found = run(*args, env=env)
    assert f'session={sid}.abc123' in found.stdout, found
    if seat == 'reader':
        assert 'model=anthropic/claude-served-fixture' in found.stdout
    (children / 'agent-def456.jsonl').write_text(
        (children / 'agent-abc123.jsonl').read_text().replace('abc123', 'def456'))
    ambiguous = run(*args, env=env)
    assert sid not in ambiguous.stdout
    if seat == 'self':
        (panel / 'entry-state.json').unlink()
        assert sid not in run(*args, env=env).stdout
