"""Exercise actual worker Git changes, not instruction wording."""
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration
SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/replicate_handoff.py'


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, 'init', '-q')
    git(tmp_path, 'config', 'user.email', 'fixture@example.invalid')
    git(tmp_path, 'config', 'user.name', 'Fixture')
    for path in ('rep/out/reproduce.csv', 'rep/report/text.md', 'rep/assessment.json'):
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text('original\n')
    git(tmp_path, 'add', '.')
    git(tmp_path, 'commit', '-qm', 'base')
    return tmp_path


def lint(repo, base='HEAD', folder='rep'):
    return subprocess.run([sys.executable, str(SCRIPT), '--repo', str(repo),
                           '--base', base, '--folder', folder], capture_output=True, text=True)


@pytest.mark.parametrize('path', ['out/robustness.csv', 'out/auxiliary.csv',
                                  'report/new.md', 'assessment.json'])
def test_reject_shared_changes(repo, path):
    target = repo / 'rep' / path
    target.write_text('worker output\n')
    result = lint(repo)
    assert result.returncode == 1, result.stderr


def test_private_frozen_rows_allowed(repo):
    private = repo / 'rep/robustness/C1'
    private.mkdir(parents=True)
    (private / 'rows.csv').write_text('frozen\n')
    (private / 'disposition.md').write_text('failed: no estimates produced\n')
    assert lint(repo).returncode == 0


@pytest.mark.parametrize('operation', ['delete', 'rename', 'commit', 'stage'])
def test_all_tracked_states_rejected(repo, operation):
    target = repo / 'rep/out/reproduce.csv'
    if operation == 'delete':
        target.unlink()
    elif operation == 'rename':
        target.rename(repo / 'rep/rows.csv')
        git(repo, 'add', '-A')
    else:
        target.write_text('changed\n')
        git(repo, 'add', '.')
        if operation == 'commit':
            git(repo, 'commit', '-qm', 'worker')
    assert lint(repo, base='HEAD~1' if operation == 'commit' else 'HEAD').returncode == 1


def test_nested_folder_and_similar_names(repo):
    nested = repo / 'rep/nested/out'
    nested.mkdir(parents=True)
    (nested / 'result.csv').write_text('x')
    assert lint(repo, folder='rep/nested').returncode == 1
    assert lint(repo).returncode == 0


@pytest.mark.parametrize('folder', ['../escape', '/tmp', 'missing'])
def test_invalid_folder_fails_closed(repo, folder):
    assert lint(repo, folder=folder).returncode != 0


def test_invalid_ref_fails_closed(repo):
    assert lint(repo, base='missing-ref').returncode != 0


def test_symlink_to_shared_destination_rejected(repo):
    (repo / 'rep/robustness').mkdir()
    (repo / 'rep/robustness/alias').symlink_to('../out', target_is_directory=True)
    assert lint(repo).returncode == 1


def test_folder_escape_symlink_fails_closed(repo, tmp_path):
    (repo / 'escape').symlink_to('/tmp', target_is_directory=True)
    assert lint(repo, folder='escape').returncode != 0


def test_rename_into_shared_destination(repo):
    private = repo / 'rep/private.csv'
    private.write_text('rows\n')
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', 'private')
    private.rename(repo / 'rep/out/result.csv')
    git(repo, 'add', '-A')
    assert lint(repo).returncode == 1


def test_staged_canonical_change_hidden_by_worktree_revert(repo):
    target = repo / 'rep/assessment.json'
    target.write_text('changed\n')
    git(repo, 'add', '.')
    target.write_text('original\n')
    assert lint(repo).returncode == 1


def test_unreadable_repository_fails_closed(repo):
    assert lint(repo / 'nonexistent').returncode == 2


def test_unreadable_untracked_directory_fails_closed(repo):
    private = repo / 'rep/private'
    private.mkdir()
    (private / 'rows.csv').write_text('rows\n')
    private.chmod(0)
    try:
        assert lint(repo).returncode == 2
    finally:
        private.chmod(0o700)
