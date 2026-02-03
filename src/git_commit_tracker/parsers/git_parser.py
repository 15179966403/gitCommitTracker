"""
GitParser - Parse Git repositories to extract commit information.

This module provides functionality to parse Git repositories and extract
commit records with detailed statistics.
"""

import logging
from datetime import datetime, date
from pathlib import Path
from typing import List, Optional, Dict, Any

import git
from git import Repo, GitCommandError, InvalidGitRepositoryError, NoSuchPathError

from git_commit_tracker.models import (
    CommitRecord,
    CommitStats,
    InvalidRepositoryError,
    ParseError,
)


logger = logging.getLogger(__name__)


class GitParser:
    """
    Parser for extracting commit information from Git repositories.

    This class provides methods to:
    - Validate Git repositories
    - Get commit history with optional date filtering
    - Extract commit statistics (files changed, lines added/deleted)
    - Get branch information

    Attributes:
        repo_path: Path to the Git repository
        repo: GitPython Repo object (None if not yet opened)
    """

    def __init__(self, repo_path: str):
        """
        Initialize the GitParser.

        Args:
            repo_path: Path to the Git repository

        Raises:
            InvalidRepositoryError: If the path is not a valid Git repository
        """
        self.repo_path = Path(repo_path).resolve()
        self.repo: Optional[Repo] = None

    def validate_repository(self) -> bool:
        """
        Validate that the path contains a valid Git repository.

        Returns:
            True if the repository is valid

        Raises:
            InvalidRepositoryError: If the repository is invalid
        """
        try:
            if not self.repo_path.exists():
                raise InvalidRepositoryError(
                    str(self.repo_path),
                    reason="Path does not exist"
                )

            self.repo = Repo(str(self.repo_path))

            # Check if it has a valid .git directory
            git_dir = self.repo_path / ".git"
            if not git_dir.exists():
                raise InvalidRepositoryError(
                    str(self.repo_path),
                    reason="No .git directory found"
                )

            logger.info(f"Validated Git repository at: {self.repo_path}")
            return True

        except (InvalidGitRepositoryError, NoSuchPathError) as e:
            raise InvalidRepositoryError(
                str(self.repo_path),
                reason=str(e)
            )
        except Exception as e:
            raise InvalidRepositoryError(
                str(self.repo_path),
                reason=f"Unexpected error: {e}"
            )

    def get_branches(self) -> List[str]:
        """
        Get list of all branch names in the repository.

        Returns:
            List of branch names (local branches)

        Raises:
            InvalidRepositoryError: If repository is not valid
        """
        if self.repo is None:
            self.validate_repository()

        try:
            branches = [head.name for head in self.repo.heads]
            logger.debug(f"Found {len(branches)} branches in {self.repo_path}")
            return branches
        except Exception as e:
            logger.error(f"Error getting branches: {e}")
            raise ParseError(f"Failed to get branches: {e}")

    def get_commit_history(
        self,
        since: Optional[date] = None,
        until: Optional[date] = None,
        branch: str = "main"
    ) -> List[CommitRecord]:
        """
        Get commit history from the repository.

        Args:
            since: Start date filter (inclusive)
            until: End date filter (inclusive)
            branch: Branch to analyze (defaults to "main")

        Returns:
            List of CommitRecord objects

        Raises:
            InvalidRepositoryError: If repository is not valid
            ParseError: If parsing fails
        """
        if self.repo is None:
            self.validate_repository()

        try:
            # Determine the actual branch name to use
            actual_branch = branch
            available_branches = [head.name for head in self.repo.heads]

            # Try to find the specified branch
            if branch not in available_branches:
                if branch == "main" and "master" in available_branches:
                    actual_branch = "master"
                elif branch == "master" and "main" in available_branches:
                    actual_branch = "main"
                elif available_branches:
                    # Use the first available branch as fallback
                    actual_branch = available_branches[0]
                else:
                    raise ParseError(f"No branches found in repository")

            logger.info(f"Analyzing branch: {actual_branch}")

            commits = []
            # Convert dates to datetime for comparison
            since_dt = datetime.combine(since, datetime.min.time()) if since else None
            until_dt = datetime.combine(until, datetime.max.time()) if until else None

            # Iterate over commits using the correct GitPython method
            for commit in self.repo.iter_commits(actual_branch):
                commit_date = datetime.fromtimestamp(commit.committed_date)

                # Apply date filters
                if since_dt and commit_date < since_dt:
                    continue
                if until_dt and commit_date > until_dt:
                    continue

                # Extract commit stats
                try:
                    stats = self.get_commit_stats(commit.hexsha)
                except Exception as e:
                    logger.warning(f"Failed to get stats for commit {commit.hexsha[:7]}: {e}")
                    # Use default stats
                    stats = CommitStats(files_changed=0, lines_added=0, lines_deleted=0)

                # Create commit record
                record = CommitRecord(
                    hash=commit.hexsha,
                    author_name=commit.author.name,
                    author_email=commit.author.email,
                    commit_date=commit_date,
                    message=commit.message.strip(),
                    stats=stats,
                    repository_path=str(self.repo_path),
                    branch=actual_branch
                )
                commits.append(record)

            logger.info(f"Parsed {len(commits)} commits from {actual_branch} branch")
            return commits

        except GitCommandError as e:
            raise ParseError(f"Git command failed: {e}")
        except Exception as e:
            raise ParseError(f"Failed to get commit history: {e}")

    def get_commit_stats(self, commit_hash: str) -> CommitStats:
        """
        Get statistics for a specific commit.

        Args:
            commit_hash: The SHA-1 hash of the commit

        Returns:
            CommitStats object with file change statistics

        Raises:
            ParseError: If stats extraction fails
        """
        if self.repo is None:
            self.validate_repository()

        try:
            commit = self.repo.commit(commit_hash)

            # Get total stats for the commit
            total_insertions = 0
            total_deletions = 0
            files_changed = 0

            # Parse the diff stats
            if commit.parents:
                # Compare with parent
                parent = commit.parents[0]
                diffs = parent.diff(commit, create_patch=False, R=True)
            else:
                # Initial commit - compare with empty tree
                empty_tree = self.repo.tree("HEAD~0" if commit.parents else None)
                diffs = commit.diff(empty_tree, create_patch=False, R=True)

            for diff in diffs:
                files_changed += 1
                # GitPython doesn't directly provide line counts in diff
                # We need to parse the stats differently
                try:
                    # Use git command to get detailed stats
                    stats = self.repo.git.show(
                        commit_hash,
                        "--format=",
                        "--shortstat"
                    ).strip()

                    if stats:
                        # Parse lines like "3 files changed, 100 insertions(+), 50 deletions(-)"
                        parts = stats.split(",")
                        for part in parts:
                            part = part.strip()
                            if "insertion" in part:
                                num = part.split()[0]
                                total_insertions += int(num)
                            elif "deletion" in part:
                                num = part.split()[0]
                                total_deletions += int(num)
                            elif "file" in part:
                                num = part.split()[0]
                                # files_changed is already counted above
                except Exception:
                    # If detailed parsing fails, we still count files
                    pass

            return CommitStats(
                files_changed=files_changed,
                lines_added=total_insertions,
                lines_deleted=total_deletions
            )

        except Exception as e:
            logger.error(f"Error getting stats for commit {commit_hash}: {e}")
            raise ParseError(f"Failed to get commit stats: {e}", commit_hash=commit_hash)

    def get_repository_info(self) -> Dict[str, Any]:
        """
        Get general information about the repository.

        Returns:
            Dictionary with repository information including:
            - path: Repository path
            - branches: List of branch names
            - current_branch: Currently active branch
            - total_commits: Total number of commits (on default branch)

        Raises:
            InvalidRepositoryError: If repository is not valid
        """
        if self.repo is None:
            self.validate_repository()

        try:
            branches = self.get_branches()
            current_branch = self.repo.active_branch.name

            # Get commit count on current branch
            try:
                total_commits = sum(1 for _ in self.repo.iter_commits(current_branch))
            except Exception:
                total_commits = 0

            return {
                "path": str(self.repo_path),
                "branches": branches,
                "current_branch": current_branch,
                "total_commits": total_commits,
            }
        except Exception as e:
            logger.error(f"Error getting repository info: {e}")
            raise ParseError(f"Failed to get repository info: {e}")

    def __enter__(self):
        """Context manager entry."""
        self.validate_repository()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.repo = None
        return False
