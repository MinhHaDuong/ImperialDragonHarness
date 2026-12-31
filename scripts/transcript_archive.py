#!/usr/bin/env python3
"""Compress every runtime's transcripts into the archive (ticket 1383).

One zstd file per source file, original relative path kept, contents unmodified, under
`<archive>/raw/<host>/<runtime>/` (path convention: transcript_spool.py). A source
touched within the last day is skipped (it may still grow). The archived copy carries its
source's mtime: a transcript only appends, appending moves mtime, so "dest mtime equals source
mtime" means unchanged and anything else is copied again. Plain files only, never a manifest.

    transcript_archive.py [--level N] [--now EPOCH] [--min-age SECONDS] [--verify]
                          [--prune] [--prune-dry] [--keep-months N]

`--verify` prints `eligible: N files B bytes` and `archived: N files B bytes` (B read back by
decompressing every archived copy) and exits 1 when they differ.

`--prune` (ticket 1688) deletes, in the same pass after archiving, each source whose mtime
falls before the cutoff — the first day of the month `--keep-months` (default 3, env
IDH_TRANSCRIPT_KEEP_MONTHS) months back, local time — and whose archived copy is current.
A source the archive failed to copy is never pruned: the archive stays the complete record.
Empty directories under a source root are removed, the source roots never are.
`--prune-dry` prints
the deletion set and changes nothing.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import transcript_spool as spool  # noqa: E402

DAY = 86400
SUFFIX = '.zst'


def eligible(root: Path, now: float, min_age: float):
    """Yield (path, stat) for each plain file under root untouched for min_age seconds."""
    for base, dirs, names in os.walk(root):
        dirs.sort()
        for name in sorted(names):
            path = Path(base) / name
            try:
                st = path.lstat()
            except OSError:
                continue
            if path.is_symlink() or not path.is_file() or now - st.st_mtime < min_age:
                continue
            yield path, st


def destination(runtime: str, root: Path, path: Path) -> Path:
    dest = spool.archive_dir(runtime) / path.relative_to(root)
    return dest.with_name(dest.name + SUFFIX)


def current(dest: Path, st: os.stat_result) -> bool:
    try:
        return dest.stat().st_mtime_ns == st.st_mtime_ns
    except OSError:
        return False


def archive_one(path: Path, st: os.stat_result, dest: Path, level: int) -> bool:
    """Compress path to dest via a temp file; False when the source moved under us."""
    spool.mkdir_private(dest.parent)
    tmp = dest.with_name(dest.name + f'.tmp.{os.getpid()}')
    try:
        subprocess.run(['zstd', '-q', '-T1', f'-{level}', '-f', '-o', str(tmp), str(path)], check=True)
        after = path.stat()
        if (after.st_mtime_ns, after.st_size) != (st.st_mtime_ns, st.st_size):
            return False  # grew while being read; the next run takes it
        os.chmod(tmp, 0o600)
        os.utime(tmp, ns=(st.st_atime_ns, st.st_mtime_ns))
        os.replace(tmp, dest)
        return True
    finally:
        tmp.unlink(missing_ok=True)


def decompressed_size(dest: Path) -> int:
    process = subprocess.Popen(['zstd', '-dc', str(dest)], stdout=subprocess.PIPE)
    total = 0
    while chunk := process.stdout.read(1 << 20):
        total += len(chunk)
    process.wait()
    if process.returncode:
        raise OSError(f'zstd -d failed on {dest}')
    return total


def cutoff(now: float, keep_months: int) -> float:
    """Epoch of the first day (local) of the month `keep_months - 1` months before `now`'s:
    keep_months 3 in December keeps October, November and December live."""
    if keep_months < 1:
        raise ValueError('keep-months must be at least 1')
    dt = datetime.fromtimestamp(now)
    year, month = divmod(dt.year * 12 + dt.month - 1 - (keep_months - 1), 12)
    return datetime(year, month + 1, 1).timestamp()


def prune_empty_dirs(root: Path) -> None:
    """Remove, bottom-up, the empty directories under root; root itself stays.
    Pre-existing empty directories go too."""
    for base, _dirs, _names in os.walk(root, topdown=False):
        path = Path(base)
        if path == root:
            continue
        try:
            if not any(path.iterdir()):
                path.rmdir()
        except OSError:
            pass  # a seat still writing: the next run cleans it


def _source_unchanged(path: Path, st: os.stat_result) -> bool:
    """The source has not changed since eligible()'s snapshot: a change leaves it for the
    next run, so an append landing mid-pass is never deleted unarchived."""
    try:
        live = path.stat()
    except OSError:
        return False
    return (live.st_mtime_ns, live.st_size) == (st.st_mtime_ns, st.st_size)


def run(now: float, min_age: float, level: int, do_verify: bool,
        prune: bool, dry: bool, keep_months: int) -> int:
    copied = kept = failed = pruned = 0
    pruned_bytes = 0
    want_files = want_bytes = have_files = have_bytes = 0
    cut = cutoff(now, keep_months) if prune else 0.0
    walked = []
    for runtime in spool.ARCHIVED_RUNTIMES:
        for root in spool.source_roots(runtime):
            if not root.is_dir():
                continue
            walked.append(root)
            for path, st in eligible(root, now, min_age):
                if dry:
                    if st.st_mtime < cut:
                        print(f'would prune: {path} ({st.st_size} bytes)')
                        pruned += 1
                        pruned_bytes += st.st_size
                    continue
                dest = destination(runtime, root, path)
                want_files += 1
                want_bytes += st.st_size
                archived = False
                verify_ok = True
                try:
                    if current(dest, st):
                        kept += 1
                        archived = True
                    elif archive_one(path, st, dest, level):
                        copied += 1
                        archived = True
                    else:
                        failed += 1
                except (OSError, subprocess.CalledProcessError) as error:
                    failed += 1
                    print(f'transcript_archive: {path}: {error}', file=sys.stderr)
                if do_verify and archived:
                    verify_ok = False
                    try:
                        have_files += 1
                        n = decompressed_size(dest)
                        have_bytes += n
                        verify_ok = n == st.st_size
                        if not verify_ok:
                            print(f'transcript_archive: {path}: archive holds {n} bytes, '
                                  f'source has {st.st_size}', file=sys.stderr)
                    except (OSError, subprocess.CalledProcessError) as error:
                        failed += 1
                        print(f'transcript_archive: {path}: {error}', file=sys.stderr)
                if (prune and archived and verify_ok and st.st_mtime < cut
                        and current(dest, st) and _source_unchanged(path, st)):
                    try:
                        path.unlink()
                        pruned += 1
                        pruned_bytes += st.st_size
                    except OSError as error:
                        failed += 1
                        print(f'transcript_archive: {path}: {error}', file=sys.stderr)
    if prune and not dry:
        for root in walked:
            prune_empty_dirs(root)
    print(f'copied: {copied} files; unchanged: {kept}; failed: {failed}')
    if prune:
        print(f'{"would prune" if dry else "pruned"}: {pruned} files {pruned_bytes} bytes'
              f' (keep-months {keep_months}, cutoff {datetime.fromtimestamp(cut).date():%Y-%m-%d})')
    if do_verify:
        print(f'eligible: {want_files} files {want_bytes} bytes')
        print(f'archived: {have_files} files {have_bytes} bytes')
        return 0 if (want_files, want_bytes) == (have_files, have_bytes) and not failed else 1
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--level', type=int, default=int(os.environ.get('IDH_ARCHIVE_LEVEL', '10')))
    parser.add_argument('--now', type=float, default=None, help='epoch seconds standing for "now"')
    parser.add_argument('--min-age', type=float, default=DAY)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--prune', action='store_true',
                        help='delete sources older than the retention window once their archive copy is current')
    parser.add_argument('--prune-dry', action='store_true',
                        help='print the files --prune would delete and change nothing')
    parser.add_argument('--keep-months', type=int,
                        default=int(os.environ.get('IDH_TRANSCRIPT_KEEP_MONTHS', '3')),
                        help='months kept live, current month included (default 3)')
    args = parser.parse_args(argv)
    os.umask(0o077)
    return run(args.now if args.now is not None else time.time(), args.min_age, args.level, args.verify,
               args.prune or args.prune_dry, args.prune_dry, args.keep_months)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
