import os
import subprocess
import time
from typing import List, Optional
from git_modifier.core.models import Commit, CommitAction, RebasePlan, ValidationResult


class GitService:
    def __init__(self, repo_path: str = "."):
        self.repo_path = os.path.abspath(repo_path)

    def _run_git(self, args: List[str], cwd: Optional[str] = None) -> str:
        target_dir = cwd or self.repo_path
        res = subprocess.run(
            ["git"] + args,
            cwd=target_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )
        return res.stdout.strip()

    def is_git_repo(self) -> bool:
        try:
            res = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                cwd=self.repo_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            return res.returncode == 0 and res.stdout.strip() == "true"
        except Exception:
            return False

    def get_branches(self) -> List[str]:
        try:
            output = self._run_git(["branch", "--format=%(refname:short)"])
            if not output:
                return []
            return [b.strip() for b in output.splitlines() if b.strip()]
        except Exception:
            return []

    def get_current_branch(self) -> str:
        try:
            return self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])
        except Exception:
            return ""

    def get_commits(self, max_count: int = 50, revision: str = "HEAD") -> List[Commit]:
        """Returns commits in chronological order (oldest first)."""
        try:
            output = self._run_git([
                "log",
                f"-n{max_count}",
                "--format=%H%x1f%h%x1f%an%x1f%ad%x1f%s%x1f%b%x1e",
                revision
            ])
        except Exception:
            return []

        if not output:
            return []

        raw_commits = output.strip("\x1e\n").split("\x1e")
        commits = []
        for raw in raw_commits:
            raw = raw.strip()
            if not raw:
                continue
            parts = raw.split("\x1f")
            if len(parts) >= 5:
                sha = parts[0]
                short_sha = parts[1]
                author = parts[2]
                date = parts[3]
                summary = parts[4]
                body = parts[5].strip() if len(parts) > 5 else ""
                commits.append(Commit(
                    sha=sha,
                    short_sha=short_sha,
                    author=author,
                    date=date,
                    summary=summary,
                    body=body
                ))
        commits.reverse()
        return commits

    def get_base_sha(self, oldest_commit_sha: str) -> Optional[str]:
        try:
            return self._run_git(["rev-parse", f"{oldest_commit_sha}~1"])
        except Exception:
            return None

    def get_commit_diff(self, sha: str) -> str:
        try:
            return self._run_git(["show", "--stat", "-p", sha])
        except Exception as e:
            return f"Error retrieving diff for {sha}: {e}"

    def create_backup_branch(self, prefix: str = "backup") -> str:
        current_branch = self.get_current_branch()
        timestamp = int(time.time())
        backup_name = f"{prefix}/{current_branch if current_branch != 'HEAD' else 'detached'}-{timestamp}"
        self._run_git(["branch", backup_name, "HEAD"])
        return backup_name

    def restore_backup_branch(self, backup_name: str) -> None:
        current_head = self._run_git(["rev-parse", backup_name])
        self._run_git(["reset", "--hard", current_head])

    def list_backup_branches(self) -> List[str]:
        branches = self.get_branches()
        return [b for b in branches if b.startswith("backup/") or b.startswith("safety-backup/")]

    def apply_rebase_plan(self, plan: RebasePlan) -> None:
        """
        Executes history modification based on RebasePlan.
        Creates a safety backup branch automatically before starting.
        Applies changes cherry-pick style on top of base commit.
        """
        if not plan.commits:
            return

        # Create safety backup branch
        backup_ref = self.create_backup_branch("safety-backup")
        plan.backup_ref = backup_ref

        base_sha = plan.base_sha
        current_branch = self.get_current_branch()

        if base_sha:
            self._run_git(["checkout", base_sha])
        else:
            # Plan starts at root commit: checkout orphan branch & create empty temp root commit
            self._run_git(["checkout", "--orphan", f"temp-rebase-{int(time.time())}"])
            self._run_git(["rm", "-rf", "."])
            self._run_git(["commit", "--allow-empty", "-m", "temp-root-init"])

        try:
            for commit in plan.commits:
                action = commit.action
                if action == CommitAction.DROP:
                    continue

                if action in (CommitAction.PICK, CommitAction.REWORD, CommitAction.EDIT):
                    self._run_git(["cherry-pick", commit.sha])
                    if action == CommitAction.REWORD or commit.new_summary is not None or commit.new_body is not None:
                        new_msg = commit.effective_summary
                        if commit.effective_body:
                            new_msg += f"\n\n{commit.effective_body}"
                        self._run_git(["commit", "--amend", "-m", new_msg])

                elif action == CommitAction.SQUASH:
                    self._run_git(["cherry-pick", "-n", commit.sha])
                    prev_msg = self._run_git(["log", "-1", "--format=%B"])
                    added_msg = commit.effective_summary
                    if commit.effective_body:
                        added_msg += f"\n\n{commit.effective_body}"
                    combined_msg = f"{prev_msg.strip()}\n\n{added_msg}"
                    self._run_git(["commit", "--amend", "-m", combined_msg])

                elif action == CommitAction.FIXUP:
                    self._run_git(["cherry-pick", "-n", commit.sha])
                    self._run_git(["commit", "--amend", "--no-edit"])

            # If rebased from root, remove the temporary empty root commit
            if not base_sha:
                commits_on_temp = self._run_git(["rev-list", "--reverse", "HEAD"]).splitlines()
                if len(commits_on_temp) > 1:
                    c0_sha = commits_on_temp[1]
                    c0_tree = self._run_git(["rev-parse", f"{c0_sha}^{{tree}}"])
                    c0_msg = self._run_git(["log", "-1", "--format=%B", c0_sha])
                    new_root_sha = self._run_git(["commit-tree", c0_tree, "-m", c0_msg])

                    if len(commits_on_temp) > 2:
                        self._run_git(["rebase", "--onto", new_root_sha, c0_sha, "HEAD"])
                    else:
                        self._run_git(["checkout", new_root_sha])

            new_head = self._run_git(["rev-parse", "HEAD"])
            if current_branch and current_branch != "HEAD":
                self._run_git(["checkout", current_branch])
                self._run_git(["reset", "--hard", new_head])

        except Exception as err:
            self.restore_backup_branch(backup_ref)
            if current_branch and current_branch != "HEAD":
                self._run_git(["checkout", current_branch])
            raise RuntimeError(f"Rebase application failed: {err}")

    def validate_commits(self, commits: List[Commit], command: str) -> List[ValidationResult]:
        """
        Validates each commit by checking out and running `command`.
        Restores original HEAD upon completion.
        """
        original_head = self._run_git(["rev-parse", "HEAD"])
        results = []

        try:
            for commit in commits:
                self._run_git(["checkout", commit.sha])
                proc = subprocess.run(
                    command,
                    shell=True,
                    cwd=self.repo_path,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True
                )
                passed = proc.returncode == 0
                results.append(ValidationResult(
                    commit_sha=commit.sha,
                    commit_summary=commit.summary,
                    passed=passed,
                    command=command,
                    returncode=proc.returncode,
                    output=proc.stdout
                ))
        finally:
            self._run_git(["checkout", original_head])

        return results
