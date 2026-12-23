#!/usr/bin/env python3
"""Find the private session logs and reports referenced by a unit's local review notes."""

import argparse
import glob
import re
from pathlib import Path

import attribution_record
import review_notes
import transcript_spool as spool
from gaze_close import RAW_OUTPUT
from gaze_seat import raw_digest
from launch_line import SEAT_ID, SESSION_REF
from launch_model_probe import writer_cwd, writer_transcripts
from trace_timeline import Tree, read_launches


def publisher_tree(entry, live):
    host = ((entry.get('publisher') or {}).get('host') or '').split('.')[0]
    if re.fullmatch(r'[A-Za-z0-9_-]+', host):
        try:
            return Tree(live, spool.raw_dir(host))
        except RuntimeError:
            pass
    return Tree(live, None)


def session_log(tree, runtime, session, launches, seat=None):
    if runtime == 'claude-code':
        runtime = 'claude'
    if re.fullmatch(SEAT_ID, session):
        rows = [r for r in launches if r.get('seat_id') == session
                and (seat is None or r.get('seat') == seat)]
        if len(rows) != 1 or (runtime and runtime != rows[0].get('child_runtime')):
            return None
        runtime, session = rows[0].get('child_runtime'), rows[0].get('child_session')
        if not isinstance(session, str):
            return None
        if session.startswith('/') and runtime in ('pi', 'aider', 'vibe'):
            return spooled_log(tree, runtime, Path(session))
    if not SESSION_REF.fullmatch(session):
        return None
    if runtime == 'claude':
        parent, dot, child = session.partition('.')
        pattern = f'*/{parent}/subagents/agent-{child}.jsonl' if dot else f'*/{parent}.jsonl'
    elif runtime == 'codex':
        pattern = f'**/rollout-*-{session}.jsonl'
    elif runtime == 'pi':
        pattern = f'**/*_{session}.jsonl'
    else:
        return None
    hit = tree.find(runtime, pattern, live_first=True)
    return hit[1] if hit and hit[1].is_file() else None


def spooled_log(tree, runtime, path):
    if path.is_file() or (runtime == 'vibe' and path.is_dir() and any(path.rglob('*.jsonl'))):
        return path
    roots = list(tree.live.get(runtime, ()))
    # The publisher may have spooled the file under another account or dataset mount.
    parts = path.parts
    roots += [Path(*parts[:i + 3]) for i in range(len(parts) - 3)
              if parts[i] == 'spool' and parts[i + 2] == runtime]
    for root in roots:
        if path.is_relative_to(root):
            relative = path.relative_to(root)
            pattern = glob.escape(relative.as_posix())
            if runtime == 'vibe':
                pattern += '/**/*.jsonl'
            hit = tree.find(runtime, pattern, live_first=True)
            if hit:
                if runtime == 'vibe' and tree.archive and hit[1].is_relative_to(tree.archive):
                    return tree.archive / runtime / relative
                return hit[1]
    return None


def seat_facts(entry):
    """Combine the text and attribution of one answer, with support for pre-session notes."""
    seats = {}
    for line in (entry.get('text') or '').splitlines():
        if match := attribution_record.SEAT.fullmatch(line):
            seats.setdefault(match['seat'], {}).update(runtime=match['runtime'], session=match['session'])
        elif match := RAW_OUTPUT.fullmatch(line):
            facts = match.groupdict()
            seats.setdefault(facts['seat'], {}).update(facts)
    for line in entry.get('attribution') or ():
        if line.startswith('reviewer: '):
            try:
                fields = attribution_record.identity(line[10:])
            except ValueError:
                continue
            seat = seats.setdefault(fields['seat'], {})
            seat['runtime'] = fields['runtime']
            if 'session' in fields:
                seat['session'] = fields['session']
    return seats


def report_file(tree, seat, raw_id, expected):
    if tree.archive is None or not re.fullmatch(SEAT_ID, raw_id) or not re.fullmatch(r'[A-Za-z0-9_-]+', seat):
        return None
    path = tree.archive / 'seat-raw' / f'{raw_id}-{seat}.raw'
    actual = raw_digest(path)
    return path if actual and (expected is None or expected == actual) else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('unit', help='pr:<n> or branch:<name>')
    args = parser.parse_args(argv)
    try:
        rid = attribution_record.review_for('.', args.unit)
        entries = review_notes.entries('.', rid) if rid else []
    except (ValueError, review_notes.Refusal):
        entries = []
    live = {rt: spool.source_roots(rt) for rt in spool.ARCHIVED_RUNTIMES}
    ledgers = {}
    wrote = False
    for entry in entries:
        if entry['kind'] not in {'writer', 'answer', 'verdict'}:
            continue
        tree = publisher_tree(entry, live)
        if tree.archive not in ledgers:
            ledgers[tree.archive] = read_launches(tree.archive / 'launches.jsonl') if tree.archive else []
        launches = ledgers[tree.archive]
        if entry['kind'] == 'writer':
            wrote = True
            try:
                fields = attribution_record.identity(entry.get('line', '')[8:], writer=True)
            except ValueError:
                fields = {}
            log = session_log(tree, fields.get('runtime'), fields.get('session', ''), launches)
            if log is None and (ref := fields.get('session')):
                runtime = fields.get('runtime')
                runtime = 'claude' if runtime == 'claude-code' else runtime
                log = next((path for path in writer_transcripts(runtime, ref) if writer_cwd(runtime, ref, path)), None)
            print(f"writer {fields.get('step', 'not-stated')}: log={log or 'missing'} · report=missing")
        else:
            for seat, fields in seat_facts(entry).items():
                raw_id = fields.get('raw_id', '')
                log = session_log(tree, fields.get('runtime'), fields.get('session') or raw_id, launches, seat)
                report = report_file(tree, seat, raw_id, fields.get('sha256'))
                print(f"seat {seat}: log={log or 'missing'} · report={report or 'missing'}")
    if not wrote:
        print('writer: log=missing · report=missing')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
