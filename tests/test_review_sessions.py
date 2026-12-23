"""Resolve a unit's evidence without writing notes or opening a forge connection."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import review_sessions as rs  # noqa: E402

SID = '781cabc0-0b41-460d-8947-e4f158fed655'
RAW = '20261223T130101Z-1234'
WRITER = 'writer: step=execute · runtime=codex · model=openai/fixture · effort=not-stated'


def entries(monkeypatch, answer, writer=WRITER):
    monkeypatch.setattr(rs.attribution_record, 'review_for', lambda *args: 'rv-fixture')
    monkeypatch.setattr(rs.attribution_record.review_notes, 'entries', lambda *args: [
        {'kind': 'writer', 'line': writer, 'publisher': {'host': 'writer-host'}},
        {'kind': 'answer', 'publisher': {'host': 'answer-host.example'}, 'text': answer},
    ])


def test_missing_log_and_report_are_printed_and_exit_zero(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('IDH_ARCHIVE_ROOT', str(tmp_path))
    entries(monkeypatch, 'seat: self · runtime=codex · family=openai · route=self · model=not observed · status: ran')
    assert rs.main(['pr:7']) == 0
    assert capsys.readouterr().out.splitlines() == [
        'writer execute: log=missing · report=missing', 'seat self: log=missing · report=missing',
    ]


@pytest.mark.parametrize('digest_matches', [True, False])
def test_reader_uses_publishers_archive_and_checks_digest(tmp_path, monkeypatch, capsys, digest_matches):
    monkeypatch.setenv('IDH_ARCHIVE_ROOT', str(tmp_path))
    monkeypatch.setenv('CODEX_HOME', str(tmp_path / 'codex-live'))
    archived = tmp_path / 'raw/answer-host'
    report = archived / 'seat-raw' / f'{RAW}-reader.raw'
    report.parent.mkdir(parents=True)
    report.write_bytes(b'fixture review\n')
    log = archived / 'codex' / f'rollout-fixture-{SID}.jsonl.zst'
    log.parent.mkdir()
    log.touch()
    (archived / 'launches.jsonl').write_text(json.dumps(
        dict(seat='reader', seat_id=RAW, child_runtime='codex', child_session=SID)) + '\n')
    digest = hashlib.sha256(report.read_bytes()).hexdigest() if digest_matches else '0' * 64
    entries(monkeypatch, f'raw-output: seat=reader · door=codex · model=openai/fixture · raw_id={RAW} · sha256={digest}')
    assert rs.main(['branch:fixture']) == 0
    out = capsys.readouterr()
    [seat] = [line for line in out.out.splitlines() if line.startswith('seat reader: ')]
    assert seat.endswith(f' · report={report if digest_matches else "missing"}')
    assert f'log={log}' in out.out
    live = tmp_path / 'codex-live/sessions' / log.name.removesuffix('.zst')
    live.parent.mkdir(parents=True)
    live.touch()
    assert rs.main(['branch:fixture']) == 0
    assert f'log={live}' in capsys.readouterr().out
