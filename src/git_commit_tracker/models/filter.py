"""
Filter configuration models

Defines the structure for filtering commits by user, date range, and repository.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional


@dataclass(frozen=True)
class FilterConfig:
    """
    Configuration for filtering commit records.

    Attributes:
        users: List of usernames to filter by (empty means all users)
        start_date: Start of date range (None means no lower bound)
        end_date: End of date range (None means no upper bound)
        repositories: List of repository paths to analyze (empty means use all added repos)
    """
    users: List[str] = field(default_factory=list)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    repositories: List[str] = field(default_factory=list)

    def __post_init__(self):
        """Validate date range if both dates are provided."""
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValueError(
                    f"start_date ({self.start_date}) cannot be after end_date ({self.end_date})"
                )

    def has_user_filter(self) -> bool:
        """Check if user filter is active."""
        return len(self.users) > 0

    def has_date_filter(self) -> bool:
        """Check if date range filter is active."""
        return self.start_date is not None or self.end_date is not None

    def has_repository_filter(self) -> bool:
        """Check if repository filter is active."""
        return len(self.repositories) > 0

    def is_date_in_range(self, target_date: date) -> bool:
        """
        Check if a date falls within the configured range.

        Args:
            target_date: The date to check

        Returns:
            True if the date is within range (or no range is set)
        """
        if self.start_date and target_date < self.start_date:
            return False
        if self.end_date and target_date > self.end_date:
            return False
        return True

    def is_user_in_filter(self, username: str) -> bool:
        """
        Check if a username matches the filter.

        Args:
            username: The username to check

        Returns:
            True if the user matches (or no filter is set)
        """
        if not self.has_user_filter():
            return True
        return username in self.users
