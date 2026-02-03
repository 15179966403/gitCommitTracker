"""
Statistics data models

Defines the structure for aggregated statistics and analysis results.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple

from .filter import FilterConfig
from .commit import CommitRecord


@dataclass
class StatisticsData:
    """
    Aggregated statistics from commit analysis.

    Attributes:
        total_commits: Total number of commits matching the filter
        total_files_changed: Total number of files modified across all commits
        total_lines_added: Total lines added across all commits
        total_lines_deleted: Total lines deleted across all commits
        commit_frequency: Map of date to commit count
        repository_distribution: Map of repository path to commit count
        user_contributions: Map of username to commit count
        time_range: Tuple of (earliest_date, latest_date)
        generation_time: When this statistics data was generated
        filter_config: The filter configuration used
        commits: List of individual commit records
    """
    total_commits: int
    total_files_changed: int
    total_lines_added: int
    total_lines_deleted: int
    commit_frequency: Dict[date, int]
    repository_distribution: Dict[str, int]
    user_contributions: Dict[str, int]
    time_range: Tuple[date, date]
    generation_time: datetime
    filter_config: FilterConfig
    commits: List[CommitRecord] = field(default_factory=list)

    def __post_init__(self):
        """Validate statistics data."""
        if self.total_commits < 0:
            raise ValueError("total_commits must be non-negative")
        if self.total_files_changed < 0:
            raise ValueError("total_files_changed must be non-negative")
        if self.total_lines_added < 0:
            raise ValueError("total_lines_added must be non-negative")
        if self.total_lines_deleted < 0:
            raise ValueError("total_lines_deleted must be non-negative")

    def get_date_range_string(self) -> str:
        """Get formatted date range string."""
        start, end = self.time_range
        return f"{start.strftime('%Y-%m-%d')} to {end.strftime('%Y-%m-%d')}"

    def get_net_lines_changed(self) -> int:
        """Get net line changes (added - deleted)."""
        return self.total_lines_added - self.total_lines_deleted

    def get_average_lines_per_commit(self) -> float:
        """Get average lines changed per commit."""
        if self.total_commits == 0:
            return 0.0
        return (self.total_lines_added + self.total_lines_deleted) / self.total_commits

    def get_top_contributors(self, limit: int = 5) -> List[Tuple[str, int]]:
        """
        Get top contributors by commit count.

        Args:
            limit: Maximum number of contributors to return

        Returns:
            List of (username, commit_count) tuples sorted by count descending
        """
        sorted_contributors = sorted(
            self.user_contributions.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return sorted_contributors[:limit]


@dataclass
class StatisticsResult:
    """
    Result of a statistics analysis operation.

    Attributes:
        success: Whether the analysis completed successfully
        data: The statistics data (if successful)
        errors: List of error messages encountered
        warnings: List of warning messages encountered
        processing_time: Time taken to complete the analysis (in seconds)
    """
    success: bool
    data: Optional[StatisticsData]
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    processing_time: float = 0.0

    def has_errors(self) -> bool:
        """Check if any errors were encountered."""
        return len(self.errors) > 0

    def has_warnings(self) -> bool:
        """Check if any warnings were encountered."""
        return len(self.warnings) > 0

    def add_error(self, error: str) -> None:
        """Add an error message."""
        self.errors.append(error)

    def add_warning(self, warning: str) -> None:
        """Add a warning message."""
        self.warnings.append(warning)
