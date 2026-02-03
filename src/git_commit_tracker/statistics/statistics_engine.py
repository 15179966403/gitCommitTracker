"""
StatisticsEngine - Analyze Git commits and generate statistics.

This module provides the core statistics engine for analyzing
Git commit records and generating aggregated statistics.
"""

import logging
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from git_commit_tracker.models import (
    CommitRecord,
    CommitStats,
    FilterConfig,
    StatisticsData,
    StatisticsResult,
    InvalidRepositoryError,
)
from git_commit_tracker.parsers import GitParser
from git_commit_tracker.filters import FilterManager


logger = logging.getLogger(__name__)


class StatisticsEngine:
    """
    Core engine for analyzing Git repositories and generating statistics.

    This class provides methods to:
    - Analyze multiple Git repositories
    - Parse commit data from repositories
    - Apply filters to commit records
    - Generate aggregated statistics
    - Support parallel processing for performance

    Attributes:
        parallel: Whether to use parallel processing for multiple repos
        max_workers: Maximum number of parallel workers
    """

    def __init__(self, parallel: bool = True, max_workers: int = 4):
        """
        Initialize the StatisticsEngine.

        Args:
            parallel: Enable parallel processing (default: True)
            max_workers: Maximum parallel workers (default: 4)
        """
        self.parallel = parallel
        self.max_workers = max_workers

    def analyze_repositories(
        self,
        paths: List[str],
        filters: FilterConfig
    ) -> StatisticsResult:
        """
        Analyze Git repositories and generate statistics.

        Args:
            paths: List of repository paths to analyze
            filters: Filter configuration to apply

        Returns:
            StatisticsResult with analysis results
        """
        start_time = datetime.now()
        result = StatisticsResult(success=False, data=None)

        try:
            # Parse commits from all repositories
            all_commits = []
            errors = []
            warnings = []

            if self.parallel and len(paths) > 1:
                # Parse in parallel
                all_commits, parse_errors, parse_warnings = self._parse_parallel(paths, filters)
            else:
                # Parse sequentially
                all_commits, parse_errors, parse_warnings = self._parse_sequential(paths, filters)

            errors.extend(parse_errors)
            warnings.extend(parse_warnings)

            # Apply filters
            filter_manager = FilterManager(filters)
            filtered_commits = filter_manager.filter_commits(all_commits)

            if not filtered_commits:
                warnings.append("No commits matched the specified filters")
                result.errors = errors
                result.warnings = warnings
                result.processing_time = (datetime.now() - start_time).total_seconds()
                return result

            # Generate statistics
            stats_data = self.generate_statistics(filtered_commits, filters)

            result.success = True
            result.data = stats_data
            result.errors = errors
            result.warnings = warnings

        except Exception as e:
            logger.error(f"Error during analysis: {e}")
            result.add_error(f"Analysis failed: {e}")

        result.processing_time = (datetime.now() - start_time).total_seconds()
        return result

    def _parse_sequential(
        self,
        paths: List[str],
        filters: FilterConfig
    ) -> Tuple[List[CommitRecord], List[str], List[str]]:
        """Parse repositories sequentially."""
        all_commits = []
        errors = []
        warnings = []

        for path in paths:
            try:
                with GitParser(path) as parser:
                    # Get commits with date filtering
                    commits = parser.get_commit_history(
                        since=filters.start_date,
                        until=filters.end_date
                    )
                    all_commits.extend(commits)
                    logger.info(f"Parsed {len(commits)} commits from {path}")
            except InvalidRepositoryError as e:
                errors.append(str(e))
                logger.error(f"Invalid repository: {e}")
            except Exception as e:
                errors.append(f"Error parsing {path}: {e}")
                logger.error(f"Error parsing {path}: {e}")

        return all_commits, errors, warnings

    def _parse_parallel(
        self,
        paths: List[str],
        filters: FilterConfig
    ) -> Tuple[List[CommitRecord], List[str], List[str]]:
        """Parse repositories in parallel."""
        all_commits = []
        errors = []
        warnings = []

        def parse_repo(path: str) -> Tuple[List[CommitRecord], Optional[str]]:
            try:
                with GitParser(path) as parser:
                    commits = parser.get_commit_history(
                        since=filters.start_date,
                        until=filters.end_date
                    )
                    return commits, None
            except Exception as e:
                return [], str(e)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_path = {
                executor.submit(parse_repo, path): path
                for path in paths
            }

            for future in as_completed(future_to_path):
                path = future_to_path[future]
                try:
                    commits, error = future.result()
                    if error:
                        errors.append(f"Error parsing {path}: {error}")
                        logger.error(error)
                    else:
                        all_commits.extend(commits)
                        logger.info(f"Parsed {len(commits)} commits from {path}")
                except Exception as e:
                    errors.append(f"Unexpected error with {path}: {e}")
                    logger.error(f"Unexpected error with {path}: {e}")

        return all_commits, errors, warnings

    def generate_statistics(
        self,
        commits: List[CommitRecord],
        filters: FilterConfig
    ) -> StatisticsData:
        """
        Generate aggregated statistics from commit records.

        Args:
            commits: List of commit records to analyze
            filters: Filter configuration used

        Returns:
            StatisticsData with aggregated information
        """
        if not commits:
            raise ValueError("Cannot generate statistics from empty commit list")

        # Count totals
        total_commits = len(commits)
        total_files_changed = sum(c.stats.files_changed for c in commits)
        total_lines_added = sum(c.stats.lines_added for c in commits)
        total_lines_deleted = sum(c.stats.lines_deleted for c in commits)

        # Calculate commit frequency by date
        commit_frequency: Dict[date, int] = Counter(
            c.commit_date.date() for c in commits
        )

        # Calculate repository distribution
        repository_distribution: Dict[str, int] = Counter(
            c.repository_path for c in commits
        )

        # Calculate user contributions
        user_contributions: Dict[str, int] = Counter(
            c.author_name for c in commits
        )

        # Determine time range
        dates = [c.commit_date.date() for c in commits]
        time_range = (min(dates), max(dates))

        logger.info(f"Generated statistics for {total_commits} commits")

        return StatisticsData(
            total_commits=total_commits,
            total_files_changed=total_files_changed,
            total_lines_added=total_lines_added,
            total_lines_deleted=total_lines_deleted,
            commit_frequency=dict(commit_frequency),
            repository_distribution=dict(repository_distribution),
            user_contributions=dict(user_contributions),
            time_range=time_range,
            generation_time=datetime.now(),
            filter_config=filters,
            commits=commits
        )

    def apply_filters(
        self,
        commits: List[CommitRecord],
        filters: FilterConfig
    ) -> List[CommitRecord]:
        """
        Apply filters to a list of commits.

        Args:
            commits: List of commits to filter
            filters: Filter configuration

        Returns:
            Filtered list of commits
        """
        filter_manager = FilterManager(filters)
        return filter_manager.filter_commits(commits)

    def parse_commit_data(self, repo_path: str) -> List[CommitRecord]:
        """
        Parse all commit data from a single repository.

        Args:
            repo_path: Path to the Git repository

        Returns:
            List of all commit records

        Raises:
            InvalidRepositoryError: If repository is invalid
        """
        with GitParser(repo_path) as parser:
            return parser.get_commit_history()

    def get_repository_summary(self, path: str) -> Dict:
        """
        Get summary information about a repository.

        Args:
            path: Path to the repository

        Returns:
            Dictionary with repository information
        """
        with GitParser(path) as parser:
            return parser.get_repository_info()
