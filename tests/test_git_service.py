import os
import subprocess
import tempfile
import pytest
from git_modifier.core.models import Commit, CommitAction, RebasePlan
from git_modifier.core.git_service import GitService


@pytest.fixture
def temp_git_repo():
    with tempfile.TemporaryDirectory() as tmpdir:
        # Init git repo with git user config
        subprocess.run(["git", "init"], cwd=tmpdir, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=tmpdir, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmpdir, check=True)

        # Create initial commit 1
        f1 = os.path.join(tmpdir, "file1.txt")
        with open(f1, "w") as f:
            f.write("Line 1\n")
        subprocess.run(["git", "add", "file1.txt"], cwd=tmpdir, check=True)
        subprocess.run(["git", "commit", "-m", "First commit"], cwd=tmpdir, check=True)

        # Create commit 2
        f2 = os.path.join(tmpdir, "file2.txt")
        with open(f2, "w") as f:
            f.write("Line 2\n")
        subprocess.run(["git", "add", "file2.txt"], cwd=tmpdir, check=True)
        subprocess.run(["git", "commit", "-m", "Second commit"], cwd=tmpdir, check=True)

        # Create commit 3
        f3 = os.path.join(tmpdir, "file3.txt")
        with open(f3, "w") as f:
            f.write("Line 3\n")
        subprocess.run(["git", "add", "file3.txt"], cwd=tmpdir, check=True)
        subprocess.run(["git", "commit", "-m", "Third commit"], cwd=tmpdir, check=True)

        yield tmpdir


def test_get_commits(temp_git_repo):
    service = GitService(temp_git_repo)
    assert service.is_git_repo() is True

    commits = service.get_commits()
    assert len(commits) == 3
    # Oldest first
    assert commits[0].summary == "First commit"
    assert commits[1].summary == "Second commit"
    assert commits[2].summary == "Third commit"


def test_reword_commit(temp_git_repo):
    service = GitService(temp_git_repo)
    commits = service.get_commits()
    base_sha = service.get_base_sha(commits[0].sha)

    # Modify second commit's summary
    commits[1].action = CommitAction.REWORD
    commits[1].new_summary = "Updated Second commit message"

    plan = RebasePlan(commits=commits, base_sha=base_sha)
    service.apply_rebase_plan(plan)

    new_commits = service.get_commits()
    assert len(new_commits) == 3
    assert new_commits[1].summary == "Updated Second commit message"
    assert len(service.list_backup_branches()) == 1


def test_reorder_commits(temp_git_repo):
    service = GitService(temp_git_repo)
    commits = service.get_commits()
    base_sha = service.get_base_sha(commits[0].sha)

    # Swap 2nd and 3rd commits (commits[1] and commits[2])
    reordered_commits = [commits[0], commits[2], commits[1]]
    plan = RebasePlan(commits=reordered_commits, base_sha=base_sha)
    service.apply_rebase_plan(plan)

    new_commits = service.get_commits()
    assert len(new_commits) == 3
    assert new_commits[1].summary == "Third commit"
    assert new_commits[2].summary == "Second commit"


def test_reorder_top_commit(temp_git_repo):
    service = GitService(temp_git_repo)
    commits = service.get_commits()
    base_sha = service.get_base_sha(commits[0].sha)

    # Move 3rd commit to top
    reordered_commits = [commits[2], commits[0], commits[1]]
    plan = RebasePlan(commits=reordered_commits, base_sha=base_sha)
    service.apply_rebase_plan(plan)

    new_commits = service.get_commits()
    assert len(new_commits) == 3
    assert new_commits[0].summary == "Third commit"
    assert new_commits[1].summary == "First commit"


def test_squash_commits(temp_git_repo):
    service = GitService(temp_git_repo)
    commits = service.get_commits()
    base_sha = service.get_base_sha(commits[0].sha)

    # Squash commit 3 into commit 2
    commits[2].action = CommitAction.SQUASH
    commits[2].new_summary = "Squashed commit 3"

    plan = RebasePlan(commits=commits, base_sha=base_sha)
    service.apply_rebase_plan(plan)

    new_commits = service.get_commits()
    assert len(new_commits) == 2
    assert "Second commit" in new_commits[1].summary
    assert "Squashed commit 3" in new_commits[1].body


def test_validate_commits(temp_git_repo):
    service = GitService(temp_git_repo)
    commits = service.get_commits()

    # Simple command that checks file1.txt exists on all commits
    results = service.validate_commits(commits, "test -f file1.txt")
    assert len(results) == 3
    assert all(r.passed for r in results)
