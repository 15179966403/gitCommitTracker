"""
FilterManager - Filter commit records based on user criteria.

This module provides functionality to filter commit records by
user, date range, and repository.
"""

import logging
from datetime import date
from typing import List

from git_commit_tracker.models import (
    CommitRecord,
    FilterConfig,
    FilterValidationError,
)


logger = logging.getLogger(__name__)


class FilterManager:
    """
    Manager for filtering commit records.

    This class provides methods to filter commits based on:
    - Username/author
    - Date range
    - Repository path

    Attributes:
        config: The filter configuration to apply
    """

    def __init__(self, config: FilterConfig):
        """
        Initialize the FilterManager.

        Args:
            config: Filter configuration to use
        """
        self.config = config
        self._validate_config()

    def _validate_config(self) -> None:
        """
        Validate the filter configuration.

        Raises:
            FilterValidationError: If configuration is invalid
        """
        # Date range is validated by FilterConfig.__post_init__
        # Additional validation can be added here
        pass

    def filter_commits(self, commits: List[CommitRecord]) -> List[CommitRecord]:
        """
        Filter a list of commits based on the configured criteria.

        Args:
            commits: List of commits to filter

        Returns:
            Filtered list of commits
        """
        filtered = commits

        # Apply user filter
        if self.config.has_user_filter():
            filtered = self._filter_by_users(filtered)
            logger.debug(f"After user filter: {len(filtered)} commits")

        # Apply date filter
        if self.config.has_date_filter():
            filtered = self._filter_by_date_range(filtered)
            logger.debug(f"After date filter: {len(filtered)} commits")

        # Apply repository filter
        if self.config.has_repository_filter():
            filtered = self._filter_by_repositories(filtered)
            logger.debug(f"After repository filter: {len(filtered)} commits")

        logger.info(f"Filtered {len(commits)} commits down to {len(filtered)}")
        return filtered

    def _filter_by_users(self, commits: List[CommitRecord]) -> List[CommitRecord]:
        """
        Filter commits by author name.

        Args:
            commits: List of commits to filter

        Returns:
            Filtered list of commits
        """
        users_set = set(self.config.users)

        def matches_user(commit: CommitRecord) -> bool:
            # Check exact match
            if commit.author_name in users_set:
                return True
            # Check email match (username part before @)
            email_username = commit.author_email.split('@')[0]
            return email_username in users_set

        return [c for c in commits if matches_user(c)]

    def _filter_by_date_range(self, commits: List[CommitRecord]) -> List[CommitRecord]:
        """
        Filter commits by date range.

        Args:
            commits: List of commits to filter

        Returns:
            Filtered list of commits
        """
        def matches_date_range(commit: CommitRecord) -> bool:
            commit_date = commit.commit_date.date()

            if self.config.start_date and commit_date < self.config.start_date:
                return False
            if self.config.end_date and commit_date > self.config.end_date:
                return False
            return True

        return [c for c in commits if matches_date_range(c)]

    def _filter_by_repositories(self, commits: List[CommitRecord]) -> List[CommitRecord]:
        """
        Filter commits by repository path.

        Args:
            commits: List of commits to filter

        Returns:
            Filtered list of commits
        """
        repos_set = set(str(r) for r in self.config.repositories)

        def matches_repository(commit: CommitRecord) -> bool:
            # Check for exact match
            if commit.repository_path in repos_set:
                return True

            # Check if commit's repo is a subdirectory of any filtered repo
            for repo in repos_set:
                if commit.repository_path.startswith(repo):
                    return True

            return False

        return [c for c in commits if matches_repository(c)]

    def update_config(self, config: FilterConfig) -> None:
        """
        Update the filter configuration.

        Args:
            config: New filter configuration

        Raises:
            FilterValidationError: If configuration is invalid
        """
        self.config = config
        self._validate_config()
        logger.info("Updated filter configuration")

    def get_filter_summary(self) -> str:
        """
        Get a summary of the current filter configuration.

        Returns:
            String description of the filter
        """
        parts = []

        if self.config.has_user_filter():
            users_str = ", ".join(self.config.users)
            parts.append(f"Users: {users_str}")

        if self.config.has_date_filter():
            if self.config.start_date and self.config.end_date:
                parts.append(f"Date range: {self.config.start_date} to {self.config.end_date}")
            elif self.config.start_date:
                parts.append(f"Since: {self.config.start_date}")
            elif self.config.end_date:
                parts.append(f"Until: {self.config.end_date}")

        if self.config.has_repository_filter():
            repos_count = len(self.config.repositories)
            parts.append(f"Repositories: {repos_count} selected")

        if parts:
            return " | ".join(parts)
        else:
            return "No filters applied"

    def commit_passes_filter(self, commit: CommitRecord) -> bool:
        """
        Check if a single commit passes all configured filters.

        Args:
            commit: Commit to check

        Returns:
            True if the commit passes all filters
        """
        # User filter
        if self.config.has_user_filter():
            users_set = set(self.config.users)
            if (commit.author_name not in users_set and
                commit.author_email.split('@')[0] not in users_set):
                return False

        # Date filter
        if self.config.has_date_filter():
            commit_date = commit.commit_date.date()
            if not self.config.is_date_in_range(commit_date):
                return False

        # Repository filter
        if self.config.has_repository_filter():
            repos_set = set(str(r) for r in self.config.repositories)
            if (commit.repository_path not in repos_set and
                not any(commit.repository_path.startswith(r) for r in repos_set)):
                return False

        return True
