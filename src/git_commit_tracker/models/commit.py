"""
Commit-related data models

Defines the structure for Git commit records and statistics.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class CommitStats:
    """
    Statistics for a single commit.

    Attributes:
        files_changed: Number of files modified in this commit
        lines_added: Number of lines added in this commit
        lines_deleted: Number of lines deleted in this commit
    """
    files_changed: int
    lines_added: int
    lines_deleted: int

    def __post_init__(self):
        """Validate that stats are non-negative."""
        if self.files_changed < 0:
            raise ValueError("files_changed must be non-negative")
        if self.lines_added < 0:
            raise ValueError("lines_added must be non-negative")
        if self.lines_deleted < 0:
            raise ValueError("lines_deleted must be non-negative")


@dataclass(frozen=True)
class CommitRecord:
    """
    A single Git commit record.

    Attributes:
        hash: The commit hash (full SHA-1)
        author_name: Name of the author
        author_email: Email of the author
        commit_date: Timestamp of when the commit was made
        message: Commit message
        stats: Commit statistics (files/lines changed)
        repository_path: Path to the Git repository
        branch: Branch name where this commit belongs
    """
    hash: str
    author_name: str
    author_email: str
    commit_date: datetime
    message: str
    stats: CommitStats
    repository_path: str
    branch: str = "main"

    def __post_init__(self):
        """Validate commit record fields."""
        if not self.hash:
            raise ValueError("hash cannot be empty")
        if not self.author_name:
            raise ValueError("author_name cannot be empty")
        if not self.author_email:
            raise ValueError("author_email cannot be empty")
        if not self.repository_path:
            raise ValueError("repository_path cannot be empty")

    def get_short_hash(self) -> str:
        """Get short version of commit hash (first 7 characters)."""
        return self.hash[:7]

    def is_merge_commit(self) -> bool:
        """Check if this is a merge commit (has two parents)."""
        # This would need to be determined during parsing
        # Placeholder for future implementation
        return False
