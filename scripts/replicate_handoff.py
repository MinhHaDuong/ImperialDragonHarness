"""Reject Git-visible worker changes to a replication's canonical destinations.

Measures base-to-HEAD, staged, unstaged, and nonignored untracked paths.
Does not observe ignored files, external runtime writes, or concurrent changes.
Run in the stopped worker's isolated worktree before coordinator integration.
"""
import argparse
import logging
from pathlib import Path
import subprocess


def git(repo, *args):
    result = subprocess.run(['git', '-C', str(repo), *args], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.stderr:
        raise ValueError('Git inspection emitted diagnostics; path coverage unavailable')
    return result.stdout


def check(repo, base, folder):
    repo = Path(repo).resolve(strict=True)
    root = Path(git(repo, 'rev-parse', '--show-toplevel').decode().strip()).resolve(strict=True)
    relative = Path(folder)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('folder must be repository-relative without parent traversal')
    folder = (root / relative).resolve(strict=True)
    if not folder.is_dir() or not folder.is_relative_to(root):
        raise ValueError('folder must be a directory contained in the repository')
    base = git(root, 'rev-parse', '--verify', '--end-of-options', base + '^{commit}').decode().strip()
    paths = set()
    for args in [('diff', '--name-only', '-z', '--no-renames', base, 'HEAD', '--'),
                 ('diff', '--name-only', '-z', '--no-renames', 'HEAD', '--'),
                 ('diff', '--cached', '--name-only', '-z', '--no-renames', 'HEAD', '--'),
                 ('ls-files', '--others', '--exclude-standard', '-z')]:
        paths.update(p.decode(errors='strict') for p in git(root, *args).split(b'\0') if p)
    forbidden = []
    for name in sorted(paths):
        lexical = root / name
        resolved = lexical.resolve()  # Deleted paths still have a destination.
        if not resolved.is_relative_to(root):
            raise ValueError(f'changed path escapes repository: {name!r}')
        for path in (lexical, resolved):
            if not path.is_relative_to(folder):
                continue
            local = path.relative_to(folder)
            if (local == Path('assessment.json') or local.parts[:1] == ('report',)
                    or (local.parts[:1] == ('out',) and local.suffix == '.csv')):
                forbidden.append(name)
                break
        # An alias to a canonical directory can conceal later worker writes.
        if lexical.is_symlink() and resolved in (folder / 'out', folder / 'report', folder):
            forbidden.append(name)
    return sorted(set(forbidden))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, help='stopped worker worktree')
    parser.add_argument('--base', required=True, help='dispatch commit')
    parser.add_argument('--folder', required=True, help='repository-relative replication folder')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    try:
        forbidden = check(args.repo, args.base, args.folder)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        logging.error('UNAVAILABLE: handoff could not be inspected (%s)', error)
        return 2
    if forbidden:
        logging.error('REJECT: canonical worker changes: %s', ', '.join(repr(p) for p in forbidden))
        return 1
    logging.info('PASS: Git-visible handoff paths only; runtime isolation remains unmeasured')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
