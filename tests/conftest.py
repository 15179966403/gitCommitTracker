"""
Shared fixtures and configuration for pytest.
"""

import pytest
from datetime import date, datetime, timedelta
from typing import List

from git_commit_tracker.models import (
    CommitRecord,
    CommitStats,
    FilterConfig,
    StatisticsData,
    StatisticsResult,
)


@pytest.fixture
def sample_commit_stats() -> CommitStats:
    """Create a sample commit stats object."""
    return CommitStats(
        files_changed=3,
        lines_added=100,
        lines_deleted=50
    )


@pytest.fixture
def sample_commit_record(sample_commit_stats: CommitStats) -> CommitRecord:
    """Create a sample commit record."""
    return CommitRecord(
        hash="abc123def456789",
        author_name="John Doe",
        author_email="john@example.com",
        commit_date=datetime(2024, 1, 15, 10, 30, 0),
        message="Fix bug in authentication module",
        stats=sample_commit_stats,
        repository_path="/path/to/repo",
        branch="main"
    )


@pytest.fixture
def sample_commit_records(sample_commit_record: CommitRecord) -> List[CommitRecord]:
    """Create a list of sample commit records."""
    records = []
    base_date = datetime(2024, 1, 1, 12, 0, 0)

    for i in range(10):
        record = CommitRecord(
            hash=f"commit{i:040d}",
            author_name=f"User{i % 3}",
            author_email=f"user{i % 3}@example.com",
            commit_date=base_date + timedelta(days=i),
            message=f"Commit number {i}",
            stats=CommitStats(
                files_changed=i + 1,
                lines_added=(i + 1) * 10,
                lines_deleted=i * 5
            ),
            repository_path=f"/repo{j}" if (j := i % 2) == 0 else "/repo1",
            branch="main"
        )
        records.append(record)

    return records


@pytest.fixture
def sample_filter_config() -> FilterConfig:
    """Create a sample filter configuration."""
    return FilterConfig(
        users=["John Doe", "Jane Smith"],
        start_date=date(2024, 1, 1),
        end_date=date(2024, 12, 31),
        repositories=["/path/to/repo1", "/path/to/repo2"]
    )


@pytest.fixture
def sample_statistics_data(sample_commit_records: List[CommitRecord], sample_filter_config: FilterConfig) -> StatisticsData:
    """Create a sample statistics data object."""
    return StatisticsData(
        total_commits=len(sample_commit_records),
        total_files_changed=sum(c.stats.files_changed for c in sample_commit_records),
        total_lines_added=sum(c.stats.lines_added for c in sample_commit_records),
        total_lines_deleted=sum(c.stats.lines_deleted for c in sample_commit_records),
        commit_frequency={date(2024, 1, 1 + i): 1 for i in range(10)},
        repository_distribution={"/repo0": 5, "/repo1": 5},
        user_contributions={"User0": 4, "User1": 3, "User2": 3},
        time_range=(date(2024, 1, 1), date(2024, 1, 10)),
        generation_time=datetime.now(),
        filter_config=sample_filter_config,
        commits=sample_commit_records
    )


@pytest.fixture
def sample_statistics_result(sample_statistics_data: StatisticsData) -> StatisticsResult:
    """Create a sample statistics result."""
    return StatisticsResult(
        success=True,
        data=sample_statistics_data,
        errors=[],
        warnings=[],
        processing_time=1.5
    )
