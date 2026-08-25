import os
import subprocess
import tempfile
import pytest
from git_modifier.core.git_service import GitService
from git_modifier.core.models import CommitAction, RebasePlan


@pytest.fixture
def repo_with_history():
    with tempfile.TemporaryDirectory() as tmpdir:
        subprocess.run(["git", "init"], cwd=tmpdir, check=True)
        subprocess.run(["git", "config", "user.name", "Tester"], cwd=tmpdir, check=True)
        subprocess.run(["git", "config", "user.email", "tester@example.com"], cwd=tmpdir, check=True)

        # Commit 1
        with open(os.path.join(tmpdir, "test.py"), "w") as f:
            f.write("def func(): return 1\n")
        subprocess.run(["git", "add", "test.py"], cwd=tmpdir, check=True)
        subprocess.run(["git", "commit", "-m", "feat: initial function"], cwd=tmpdir, check=True)

        # Commit 2
        with open(os.path.join(tmpdir, "test_test.py"), "w") as f:
            f.write("from test import func\ndef test_func(): assert func() == 1\n")
        subprocess.run(["git", "add", "test_test.py"], cwd=tmpdir, check=True)
        subprocess.run(["git", "commit", "-m", "test: add test for func"], cwd=tmpdir, check=True)

        # Commit 3
        with open(os.path.join(tmpdir, "test.py"), "w") as f:
            f.write("def func(): return 2\n")
        with open(os.path.join(tmpdir, "test_test.py"), "w") as f:
            f.write("from test import func\ndef test_func(): assert func() == 2\n")
        subprocess.run(["git", "add", "test.py", "test_test.py"], cwd=tmpdir, check=True)
        subprocess.run(["git", "commit", "-m", "feat: update func to return 2"], cwd=tmpdir, check=True)

        yield tmpdir


def test_full_rebase_and_validation_flow(repo_with_history):
    service = GitService(repo_with_history)

    # 1. Fetch commits
    commits = service.get_commits()
    assert len(commits) == 3

    # 2. Run validation on initial commits (validating test.py presence)
    val_results = service.validate_commits(commits, "python3 -c 'import test; assert hasattr(test, \"func\")'")
    assert len(val_results) == 3
    assert all(res.passed for res in val_results)

    # 3. Modify history: Reword commit 2 and Squash commit 3
    commits[1].action = CommitAction.REWORD
    commits[1].new_summary = "test: add unit test suite"

    commits[2].action = CommitAction.SQUASH
    commits[2].new_summary = "feat: updated func logic"

    plan = RebasePlan(commits=commits)
    service.apply_rebase_plan(plan)

    # 4. Check new history
    new_commits = service.get_commits()
    assert len(new_commits) == 2
    assert new_commits[1].summary == "test: add unit test suite"

    # 5. Check non-destructive safety backup creation
    backups = service.list_backup_branches()
    assert len(backups) >= 1

    # 6. Restore safety backup
    safety_backup = backups[0]
    service.restore_backup_branch(safety_backup)

    restored_commits = service.get_commits()
    assert len(restored_commits) == 3
    assert restored_commits[1].summary == "test: add test for func"
