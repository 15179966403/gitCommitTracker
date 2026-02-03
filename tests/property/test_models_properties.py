"""
Property-based tests for data models

Tests the correctness properties for core data models using Hypothesis.
"""

from datetime import date, datetime, timedelta
from typing import List

import pytest
from hypothesis import assume, given, settings, HealthCheck
from hypothesis import strategies as st

from git_commit_tracker.models import (
    CommitRecord,
    CommitStats,
    FilterConfig,
    StatisticsData,
    StatisticsResult,
    InvalidRepositoryError,
    FilterValidationError,
)


# Strategies for generating test data
@st.composite
def valid_date_strategy(draw):
    """Generate a valid date within reasonable bounds."""
    # Generate dates between 2000 and 2030
    min_date = date(2000, 1, 1)
    days_offset = draw(st.integers(min_value=0, max_value=10950))  # ~30 years
    return min_date + timedelta(days=days_offset)


@st.composite
def valid_datetime_strategy(draw):
    """Generate a valid datetime within reasonable bounds."""
    base_date = draw(valid_date_strategy())
    hour = draw(st.integers(min_value=0, max_value=23))
    minute = draw(st.integers(min_value=0, max_value=59))
    second = draw(st.integers(min_value=0, max_value=59))
    return datetime.combine(base_date, datetime.min.time()) + timedelta(
        hours=hour, minutes=minute, seconds=second
    )


@st.composite
def non_empty_string_strategy(draw):
    """Generate a non-empty string."""
    return draw(st.text(min_size=1, max_size=100).filter(lambda x: x.strip()))


@st.composite
def email_strategy(draw):
    """Generate a valid-looking email address."""
    username = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(min_codepoint=97, max_codepoint=122)))
    domain = draw(st.sampled_from(["example.com", "test.org", "demo.net"]))
    return f"{username}@{domain}"


@st.composite
def commit_stats_strategy(draw):
    """Generate valid CommitStats objects."""
    return CommitStats(
        files_changed=draw(st.integers(min_value=0, max_value=1000)),
        lines_added=draw(st.integers(min_value=0, max_value=10000)),
        lines_deleted=draw(st.integers(min_value=0, max_value=10000))
    )


@st.composite
def commit_record_strategy(draw):
    """Generate valid CommitRecord objects."""
    return CommitRecord(
        hash=draw(st.text(min_size=7, max_size=40, alphabet=st.characters(min_codepoint=48, max_codepoint=102))),
        author_name=draw(non_empty_string_strategy()),
        author_email=draw(email_strategy()),
        commit_date=draw(valid_datetime_strategy()),
        message=draw(st.text(min_size=1, max_size=200)),
        stats=draw(commit_stats_strategy()),
        repository_path=draw(st.text(min_size=1, max_size=200)),
        branch=draw(st.sampled_from(["main", "develop", "feature", "master"]))
    )


class TestCommitStatsProperties:
    """Property tests for CommitStats model."""

    @settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
    @given(commit_stats_strategy())
    def test_stats_are_non_negative(self, stats: CommitStats):
        """
        Property: All statistics values should be non-negative.

        Validates: Design document - Data Models section (CommitStats validation)
        """
        assert stats.files_changed >= 0
        assert stats.lines_added >= 0
        assert stats.lines_deleted >= 0

    @settings(max_examples=50)
    @given(
        st.integers(min_value=-100, max_value=-1),
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100)
    )
    def test_rejects_negative_files_changed(self, files_changed, lines_added, lines_deleted):
        """
        Property: Creating CommitStats with negative files_changed should raise ValueError.

        Validates: Design document - Data Models section (validation in __post_init__)
        """
        with pytest.raises(ValueError, match="files_changed must be non-negative"):
            CommitStats(files_changed=files_changed, lines_added=lines_added, lines_deleted=lines_deleted)

    @settings(max_examples=50)
    @given(
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=-100, max_value=-1),
        st.integers(min_value=0, max_value=100)
    )
    def test_rejects_negative_lines_added(self, files_changed, lines_added, lines_deleted):
        """
        Property: Creating CommitStats with negative lines_added should raise ValueError.

        Validates: Design document - Data Models section (validation in __post_init__)
        """
        with pytest.raises(ValueError, match="lines_added must be non-negative"):
            CommitStats(files_changed=files_changed, lines_added=lines_added, lines_deleted=lines_deleted)

    @settings(max_examples=50)
    @given(
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=0, max_value=100),
        st.integers(min_value=-100, max_value=-1)
    )
    def test_rejects_negative_lines_deleted(self, files_changed, lines_added, lines_deleted):
        """
        Property: Creating CommitStats with negative lines_deleted should raise ValueError.

        Validates: Design document - Data Models section (validation in __post_init__)
        """
        with pytest.raises(ValueError, match="lines_deleted must be non-negative"):
            CommitStats(files_changed=files_changed, lines_added=lines_added, lines_deleted=lines_deleted)


class TestCommitRecordProperties:
    """Property tests for CommitRecord model."""

    @settings(max_examples=100)
    @given(commit_record_strategy())
    def test_commit_record_has_required_fields(self, record: CommitRecord):
        """
        Property: All commit records should have non-empty required fields.

        Validates: Design document - Data Models section (CommitRecord validation)
        """
        assert record.hash
        assert record.author_name
        assert record.author_email
        assert record.repository_path

    @settings(max_examples=50)
    @given(commit_record_strategy())
    def test_short_hash_length(self, record: CommitRecord):
        """
        Property: Short hash should be exactly 7 characters.

        Validates: Design document - Data Models section (get_short_hash method)
        """
        short_hash = record.get_short_hash()
        assert len(short_hash) == 7
        assert short_hash == record.hash[:7]

    @settings(max_examples=50)
    @given(
        st.text(min_size=0, max_size=0),
        st.text(min_size=1, max_size=50),
        st.text(min_size=1, max_size=50),
        valid_datetime_strategy(),
        st.text(min_size=1, max_size=100),
        commit_stats_strategy(),
        st.text(min_size=1, max_size=100)
    )
    def test_rejects_empty_hash(self, hash_val, name, email, dt, msg, stats, repo):
        """
        Property: CommitRecord with empty hash should raise ValueError.

        Validates: Design document - Data Models section (validation in __post_init__)
        """
        with pytest.raises(ValueError, match="hash cannot be empty"):
            CommitRecord(
                hash=hash_val,
                author_name=name,
                author_email=email,
                commit_date=dt,
                message=msg,
                stats=stats,
                repository_path=repo
            )


class TestFilterConfigProperties:
    """Property tests for FilterConfig model - Property 1: Path Management Integrity."""

    @settings(max_examples=100)
    @given(
        st.lists(st.text(min_size=1, max_size=50), min_size=0, max_size=10, unique=True),
        valid_date_strategy(),
        valid_date_strategy(),
        st.lists(st.text(min_size=1, max_size=100), min_size=0, max_size=10, unique=True)
    )
    def test_filter_config_creation(self, users, start_date, end_date, repos):
        """
        Property: FilterConfig should accept valid inputs and create proper configuration.

        Validates: Property 1: Path Management Integrity
                   Property 3: User Filtering Completeness
                   Property 4: Date Range Filtering Accuracy
        """
        # Ensure start_date <= end_date
        assume(start_date <= end_date)

        config = FilterConfig(
            users=users,
            start_date=start_date,
            end_date=end_date,
            repositories=repos
        )

        # Verify properties
        assert config.has_user_filter() == (len(users) > 0)
        assert config.has_date_filter() == (start_date is not None or end_date is not None)
        assert config.has_repository_filter() == (len(repos) > 0)

    @settings(max_examples=100)
    @given(
        st.lists(st.text(min_size=1, max_size=50), min_size=0, max_size=10),
        valid_date_strategy(),
        valid_date_strategy()
    )
    def test_rejects_invalid_date_range(self, users, start_date, end_date):
        """
        Property: FilterConfig should reject date ranges where start > end.

        Validates: Property 5: Input Validation Consistency
                   Requirements 3.3: Date range validation
        """
        assume(start_date > end_date)

        with pytest.raises(ValueError, match="start_date.*cannot be after end_date"):
            FilterConfig(users=users, start_date=start_date, end_date=end_date)

    @settings(max_examples=100)
    @given(
        st.lists(st.text(min_size=1, max_size=50), min_size=0, max_size=10, unique=True),
        valid_date_strategy(),
        valid_date_strategy(),
        st.text(min_size=1, max_size=50)
    )
    def test_user_filter_matching(self, users, start_date, end_date, test_user):
        """
        Property: User filter should correctly match usernames.

        Validates: Property 3: User Filtering Completeness
                   Requirements 2.2, 2.3, 2.4
        """
        assume(start_date <= end_date)
        config = FilterConfig(users=users, start_date=start_date, end_date=end_date)

        # If user is in filter, should match
        if test_user in users:
            assert config.is_user_in_filter(test_user)
        # If no filter is set, all users match
        elif not users:
            assert config.is_user_in_filter(test_user)
        else:
            assert not config.is_user_in_filter(test_user)

    @settings(max_examples=100)
    @given(
        st.lists(st.text(min_size=1, max_size=50), min_size=0, max_size=10),
        valid_date_strategy(),
        valid_date_strategy()
    )
    def test_date_range_filtering(self, users, start_date, end_date):
        """
        Property: Date range filter should correctly match dates.

        Validates: Property 4: Date Range Filtering Accuracy
                   Requirements 3.2, 3.5
        """
        assume(start_date <= end_date)
        config = FilterConfig(users=users, start_date=start_date, end_date=end_date)

        # Test dates within range
        in_range_date = start_date + timedelta(days=1)
        if start_date < end_date:
            assert config.is_date_in_range(in_range_date)

        # Test dates outside range
        before_range = start_date - timedelta(days=1)
        after_range = end_date + timedelta(days=1)
        assert not config.is_date_in_range(before_range)
        assert not config.is_date_in_range(after_range)

        # Test boundaries
        assert config.is_date_in_range(start_date)
        assert config.is_date_in_range(end_date)


class TestStatisticsDataProperties:
    """Property tests for StatisticsData model."""

    @settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
    @given(
        st.integers(min_value=0, max_value=10000),
        st.integers(min_value=0, max_value=50000),
        st.integers(min_value=0, max_value=100000),
        st.integers(min_value=0, max_value=100000),
        st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 12, 31)),
        st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 12, 31))
    )
    def test_statistics_data_validation(self, commits, files, added, deleted, start, end):
        """
        Property: StatisticsData should validate all non-negative values.

        Validates: Design document - Data Models section (StatisticsData validation)
        """
        assume(start <= end)

        config = FilterConfig()
        data = StatisticsData(
            total_commits=commits,
            total_files_changed=files,
            total_lines_added=added,
            total_lines_deleted=deleted,
            commit_frequency={start: 1},
            repository_distribution={"/repo": 1},
            user_contributions={"user": 1},
            time_range=(start, end),
            generation_time=datetime.now(),
            filter_config=config
        )

        assert data.total_commits >= 0
        assert data.total_files_changed >= 0
        assert data.total_lines_added >= 0
        assert data.total_lines_deleted >= 0

    @settings(max_examples=50)
    @given(
        st.integers(min_value=1, max_value=100),
        st.integers(min_value=1, max_value=1000),
        st.integers(min_value=1, max_value=10000),
        st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 12, 31)),
        st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 12, 31))
    )
    def test_net_lines_calculation(self, commits, files, added, start, end):
        """
        Property: Net lines changed should equal added minus deleted.

        Validates: Design document - Data Models section (get_net_lines_changed method)
        """
        assume(start <= end)
        deleted = added // 2  # Ensure deleted is less than added for positive net

        config = FilterConfig()
        data = StatisticsData(
            total_commits=commits,
            total_files_changed=files,
            total_lines_added=added,
            total_lines_deleted=deleted,
            commit_frequency={start: 1},
            repository_distribution={"/repo": 1},
            user_contributions={"user": 1},
            time_range=(start, end),
            generation_time=datetime.now(),
            filter_config=config
        )

        assert data.get_net_lines_changed() == added - deleted

    @settings(max_examples=50)
    @given(
        st.integers(min_value=1, max_value=100),
        st.integers(min_value=1, max_value=1000),
        st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 12, 31)),
        st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 12, 31))
    )
    def test_average_lines_per_commit(self, commits, added, start, end):
        """
        Property: Average lines per commit should be calculated correctly.

        Validates: Design document - Data Models section (get_average_lines_per_commit method)
        """
        assume(start <= end)
        deleted = added // 3

        config = FilterConfig()
        data = StatisticsData(
            total_commits=commits,
            total_files_changed=commits,
            total_lines_added=added,
            total_lines_deleted=deleted,
            commit_frequency={start: 1},
            repository_distribution={"/repo": 1},
            user_contributions={"user": 1},
            time_range=(start, end),
            generation_time=datetime.now(),
            filter_config=config
        )

        expected = (added + deleted) / commits
        assert abs(data.get_average_lines_per_commit() - expected) < 0.01

    @settings(max_examples=20)
    @given(st.integers(min_value=0, max_value=100))
    def test_zero_commits_returns_zero_average(self, commits):
        """
        Property: When commits is zero, average lines per commit should return 0.

        Validates: Design document - Data Models section (get_average_lines_per_commit edge case)
        """
        config = FilterConfig()
        data = StatisticsData(
            total_commits=commits,
            total_files_changed=commits,
            total_lines_added=100,
            total_lines_deleted=50,
            commit_frequency={},
            repository_distribution={},
            user_contributions={},
            time_range=(date(2024, 1, 1), date(2024, 12, 31)),
            generation_time=datetime.now(),
            filter_config=config
        )

        if commits == 0:
            assert data.get_average_lines_per_commit() == 0.0


class TestStatisticsResultProperties:
    """Property tests for StatisticsResult model."""

    @settings(max_examples=100)
    @given(
        st.booleans(),
        st.lists(st.text(min_size=1, max_size=100), min_size=0, max_size=10),
        st.lists(st.text(min_size=1, max_size=100), min_size=0, max_size=10),
        st.floats(min_value=0.0, max_value=1000.0)
    )
    def test_result_properties(self, success, errors, warnings, processing_time):
        """
        Property: StatisticsResult should correctly report state.

        Validates: Design document - Data Models section (StatisticsResult methods)
        """
        result = StatisticsResult(
            success=success,
            data=None,
            errors=errors,
            warnings=warnings,
            processing_time=processing_time
        )

        assert result.success == success
        assert result.has_errors() == (len(errors) > 0)
        assert result.has_warnings() == (len(warnings) > 0)
        assert result.processing_time == processing_time

        # Test add methods
        if not errors:
            result.add_error("New error")
            assert result.has_errors()

        if not warnings:
            result.add_warning("New warning")
            assert result.has_warnings()
