from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional


class CommitAction(str, Enum):
    PICK = "pick"
    REWORD = "reword"
    EDIT = "edit"
    SQUASH = "squash"
    FIXUP = "fixup"
    DROP = "drop"


@dataclass
class Commit:
    sha: str
    short_sha: str
    author: str
    date: str
    summary: str
    body: str = ""
    action: CommitAction = CommitAction.PICK
    new_summary: Optional[str] = None
    new_body: Optional[str] = None

    @property
    def effective_summary(self) -> str:
        if self.new_summary is not None and self.action in (CommitAction.REWORD, CommitAction.PICK, CommitAction.EDIT, CommitAction.SQUASH):
            return self.new_summary
        return self.summary

    @property
    def effective_body(self) -> str:
        if self.new_body is not None and self.action in (CommitAction.REWORD, CommitAction.PICK, CommitAction.EDIT, CommitAction.SQUASH):
            return self.new_body
        return self.body


@dataclass
class RebasePlan:
    commits: List[Commit] = field(default_factory=list)
    base_sha: Optional[str] = None
    backup_ref: Optional[str] = None


@dataclass
class ValidationResult:
    commit_sha: str
    commit_summary: str
    passed: bool
    command: str
    returncode: int
    output: str
