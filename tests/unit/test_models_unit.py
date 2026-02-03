"""
Unit tests for data models

Tests specific examples, edge cases, and error conditions for core data models.
"""

import pytest
from datetime import date, datetime

from git_commit_tracker.models import (
    CommitRecord,
    CommitStats,
    FilterConfig,
    StatisticsData,
    StatisticsResult,
    InvalidRepositoryError,
)


class TestCommitStats:
    """Unit tests for CommitStats model."""

    def test_create_valid_stats(self):
        """Test creating a valid CommitStats object."""
        stats = CommitStats(
            files_changed=5,
            lines_added=100,
            lines_deleted=50
        )
        assert stats.files_changed == 5
        assert stats.lines_added == 100
        assert stats.lines_deleted == 50

    def test_zero_stats(self):
        """Test creating CommitStats with all zeros."""
        stats = CommitStats(0, 0, 0)
        assert stats.files_changed == 0
        assert stats.lines_added == 0
        assert stats.lines_deleted == 0

    def test_negative_files_raises_error(self):
        """Test that negative files_changed raises ValueError."""
        with pytest.raises(ValueError, match="files_changed must be non-negative"):
            CommitStats(files_changed=-1, lines_added=0, lines_deleted=0)

    def test_negative_added_raises_error(self):
        """Test that negative lines_added raises ValueError."""
        with pytest.raises(ValueError, match="lines_added must be non-negative"):
            CommitStats(files_changed=0, lines_added=-1, lines_deleted=0)

    def test_negative_deleted_raises_error(self):
        """Test that negative lines_deleted raises ValueError."""
        with pytest.raises(ValueError, match="lines_deleted must be non-negative"):
            CommitStats(files_changed=0, lines_added=0, lines_deleted=-1)

    def test_immutability(self):
        """Test that CommitStats is immutable (frozen dataclass)."""
        stats = CommitStats(1, 2, 3)
        # Frozen dataclasses raise FrozenInstanceError (subclass of ValueError)
        with pytest.raises(Exception):  # Can be FrozenInstanceError or similar
            stats.files_changed = 5


class TestCommitRecord:
    """Unit tests for CommitRecord model."""

    @pytest.fixture
    def sample_stats(self):
        return CommitStats(files_changed=3, lines_added=100, lines_deleted=50)

    def test_create_valid_record(self, sample_stats):
        """Test creating a valid CommitRecord."""
        record = CommitRecord(
            hash="abc123def456",
            author_name="John Doe",
            author_email="john@example.com",
            commit_date=datetime(2024, 1, 15, 10, 30),
            message="Fix bug",
            stats=sample_stats,
            repository_path="/path/to/repo"
        )
        assert record.hash == "abc123def456"
        assert record.author_name == "John Doe"
        assert record.author_email == "john@example.com"

    def test_default_branch(self, sample_stats):
        """Test that default branch is 'main'."""
        record = CommitRecord(
            hash="abc123",
            author_name="Test",
            author_email="test@example.com",
            commit_date=datetime.now(),
            message="Test",
            stats=sample_stats,
            repository_path="/repo"
        )
        assert record.branch == "main"

    def test_short_hash(self, sample_stats):
        """Test get_short_hash method."""
        record = CommitRecord(
            hash="abcdef123456789",
            author_name="Test",
            author_email="test@example.com",
            commit_date=datetime.now(),
            message="Test",
            stats=sample_stats,
            repository_path="/repo"
        )
        assert record.get_short_hash() == "abcdef1"

    def test_short_hash_less_than_7_chars(self, sample_stats):
        """Test get_short_hash with hash shorter than 7 characters."""
        record = CommitRecord(
            hash="abc",
            author_name="Test",
            author_email="test@example.com",
            commit_date=datetime.now(),
            message="Test",
            stats=sample_stats,
            repository_path="/repo"
        )
        assert record.get_short_hash() == "abc"

    def test_empty_hash_raises_error(self, sample_stats):
        """Test that empty hash raises ValueError."""
        with pytest.raises(ValueError, match="hash cannot be empty"):
            CommitRecord(
                hash="",
                author_name="Test",
                author_email="test@example.com",
                commit_date=datetime.now(),
                message="Test",
                stats=sample_stats,
                repository_path="/repo"
            )

    def test_empty_author_name_raises_error(self, sample_stats):
        """Test that empty author_name raises ValueError."""
        with pytest.raises(ValueError, match="author_name cannot be empty"):
            CommitRecord(
                hash="abc123",
                author_name="",
                author_email="test@example.com",
                commit_date=datetime.now(),
                message="Test",
                stats=sample_stats,
                repository_path="/repo"
            )

    def test_empty_author_email_raises_error(self, sample_stats):
        """Test that empty author_email raises ValueError."""
        with pytest.raises(ValueError, match="author_email cannot be empty"):
            CommitRecord(
                hash="abc123",
                author_name="Test",
                author_email="",
                commit_date=datetime.now(),
                message="Test",
                stats=sample_stats,
                repository_path="/repo"
            )

    def test_empty_repository_path_raises_error(self, sample_stats):
        """Test that empty repository_path raises ValueError."""
        with pytest.raises(ValueError, match="repository_path cannot be empty"):
            CommitRecord(
                hash="abc123",
                author_name="Test",
                author_email="test@example.com",
                commit_date=datetime.now(),
                message="Test",
                stats=sample_stats,
                repository_path=""
            )


class TestFilterConfig:
    """Unit tests for FilterConfig model."""

    def test_default_config(self):
        """Test creating FilterConfig with default values."""
        config = FilterConfig()
        assert config.users == []
        assert config.start_date is None
        assert config.end_date is None
        assert config.repositories == []

    def test_config_with_users(self):
        """Test FilterConfig with user filter."""
        config = FilterConfig(users=["Alice", "Bob"])
        assert config.has_user_filter()
        assert config.is_user_in_filter("Alice")
        assert config.is_user_in_filter("Bob")
        assert not config.is_user_in_filter("Charlie")

    def test_config_with_date_range(self):
        """Test FilterConfig with date range."""
        start = date(2024, 1, 1)
        end = date(2024, 12, 31)
        config = FilterConfig(start_date=start, end_date=end)
        assert config.has_date_filter()
        assert config.is_date_in_range(date(2024, 6, 15))
        assert not config.is_date_in_range(date(2023, 12, 31))
        assert not config.is_date_in_range(date(2025, 1, 1))

    def test_invalid_date_range_raises_error(self):
        """Test that start_date > end_date raises ValueError."""
        with pytest.raises(ValueError, match="start_date.*cannot be after end_date"):
            FilterConfig(
                start_date=date(2024, 12, 31),
                end_date=date(2024, 1, 1)
            )

    def test_same_start_and_end_date(self):
        """Test that same start and end date is valid."""
        d = date(2024, 6, 15)
        config = FilterConfig(start_date=d, end_date=d)
        assert config.is_date_in_range(d)

    def test_no_user_filter_matches_all(self):
        """Test that with no user filter, all users match."""
        config = FilterConfig()
        assert not config.has_user_filter()
        assert config.is_user_in_filter("Anyone")

    def test_no_date_filter_matches_all(self):
        """Test that with no date filter, all dates match."""
        config = FilterConfig()
        assert not config.has_date_filter()
        assert config.is_date_in_range(date(2000, 1, 1))
        assert config.is_date_in_range(date(2050, 12, 31))


class TestStatisticsData:
    """Unit tests for StatisticsData model."""

    @pytest.fixture
    def sample_config(self):
        return FilterConfig()

    def test_create_valid_statistics(self, sample_config):
        """Test creating valid StatisticsData."""
        data = StatisticsData(
            total_commits=100,
            total_files_changed=500,
            total_lines_added=10000,
            total_lines_deleted=5000,
            commit_frequency={date(2024, 1, 1): 10},
            repository_distribution={"/repo1": 50, "/repo2": 50},
            user_contributions={"Alice": 60, "Bob": 40},
            time_range=(date(2024, 1, 1), date(2024, 12, 31)),
            generation_time=datetime.now(),
            filter_config=sample_config
        )
        assert data.total_commits == 100
        assert data.total_files_changed == 500

    def test_negative_total_commits_raises_error(self, sample_config):
        """Test that negative total_commits raises ValueError."""
        with pytest.raises(ValueError, match="total_commits must be non-negative"):
            StatisticsData(
                total_commits=-1,
                total_files_changed=0,
                total_lines_added=0,
                total_lines_deleted=0,
                commit_frequency={},
                repository_distribution={},
                user_contributions={},
                time_range=(date(2024, 1, 1), date(2024, 12, 31)),
                generation_time=datetime.now(),
                filter_config=sample_config
            )

    def test_get_net_lines_changed(self, sample_config):
        """Test get_net_lines_changed calculation."""
        data = StatisticsData(
            total_commits=10,
            total_files_changed=10,
            total_lines_added=100,
            total_lines_deleted=30,
            commit_frequency={},
            repository_distribution={},
            user_contributions={},
            time_range=(date(2024, 1, 1), date(2024, 1, 10)),
            generation_time=datetime.now(),
            filter_config=sample_config
        )
        assert data.get_net_lines_changed() == 70

    def test_get_average_lines_per_commit(self, sample_config):
        """Test get_average_lines_per_commit calculation."""
        data = StatisticsData(
            total_commits=10,
            total_files_changed=10,
            total_lines_added=100,
            total_lines_deleted=50,
            commit_frequency={},
            repository_distribution={},
            user_contributions={},
            time_range=(date(2024, 1, 1), date(2024, 1, 10)),
            generation_time=datetime.now(),
            filter_config=sample_config
        )
        # (100 + 50) / 10 = 15
        assert data.get_average_lines_per_commit() == 15.0

    def test_get_top_contributors(self, sample_config):
        """Test get_top_contributors method."""
        data = StatisticsData(
            total_commits=100,
            total_files_changed=100,
            total_lines_added=1000,
            total_lines_deleted=500,
            commit_frequency={},
            repository_distribution={},
            user_contributions={"Alice": 50, "Bob": 30, "Charlie": 20, "Dave": 5, "Eve": 3},
            time_range=(date(2024, 1, 1), date(2024, 12, 31)),
            generation_time=datetime.now(),
            filter_config=sample_config
        )
        top = data.get_top_contributors(limit=3)
        assert len(top) == 3
        assert top[0] == ("Alice", 50)
        assert top[1] == ("Bob", 30)
        assert top[2] == ("Charlie", 20)

    def test_get_date_range_string(self, sample_config):
        """Test get_date_range_string method."""
        data = StatisticsData(
            total_commits=10,
            total_files_changed=10,
            total_lines_added=100,
            total_lines_deleted=50,
            commit_frequency={},
            repository_distribution={},
            user_contributions={},
            time_range=(date(2024, 1, 1), date(2024, 12, 31)),
            generation_time=datetime.now(),
            filter_config=sample_config
        )
        range_str = data.get_date_range_string()
        assert "2024-01-01" in range_str
        assert "2024-12-31" in range_str
        assert "to" in range_str


class TestStatisticsResult:
    """Unit tests for StatisticsResult model."""

    def test_successful_result(self):
        """Test creating a successful result."""
        result = StatisticsResult(
            success=True,
            data=None,
            errors=[],
            warnings=[],
            processing_time=1.5
        )
        assert result.success
        assert not result.has_errors()
        assert not result.has_warnings()

    def test_failed_result_with_errors(self):
        """Test creating a failed result with errors."""
        result = StatisticsResult(
            success=False,
            data=None,
            errors=["Error 1", "Error 2"],
            warnings=[],
            processing_time=0.5
        )
        assert not result.success
        assert result.has_errors()
        assert len(result.errors) == 2

    def test_add_error(self):
        """Test adding an error to result."""
        result = StatisticsResult(success=True, data=None)
        assert not result.has_errors()
        result.add_error("New error")
        assert result.has_errors()
        assert "New error" in result.errors

    def test_add_warning(self):
        """Test adding a warning to result."""
        result = StatisticsResult(success=True, data=None)
        assert not result.has_warnings()
        result.add_warning("New warning")
        assert result.has_warnings()
        assert "New warning" in result.warnings
