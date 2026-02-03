"""
Custom exceptions for Git Commit Tracker

Defines all exception types used throughout the application.
"""


class GitTrackerError(Exception):
    """Base exception for all Git Commit Tracker errors."""

    pass


class InvalidRepositoryError(GitTrackerError):
    """Raised when a Git repository is invalid or cannot be accessed."""

    def __init__(self, path: str, reason: str = ""):
        self.path = path
        self.reason = reason
        if reason:
            message = f"Invalid Git repository at '{path}': {reason}"
        else:
            message = f"Invalid Git repository at '{path}'"
        super().__init__(message)


class ParseError(GitTrackerError):
    """Raised when Git data parsing fails."""

    def __init__(self, message: str, commit_hash: str = ""):
        self.commit_hash = commit_hash
        if commit_hash:
            full_message = f"Parse error for commit '{commit_hash}': {message}"
        else:
            full_message = f"Parse error: {message}"
        super().__init__(full_message)


class FilterValidationError(GitTrackerError):
    """Raised when filter configuration is invalid."""

    pass


class ReportGenerationError(GitTrackerError):
    """Raised when report generation fails."""

    def __init__(self, format: str, reason: str = ""):
        self.format = format
        if reason:
            message = f"Failed to generate {format} report: {reason}"
        else:
            message = f"Failed to generate {format} report"
        super().__init__(message)


class PathValidationError(GitTrackerError):
    """Raised when path validation fails."""

    def __init__(self, path: str, reason: str = ""):
        self.path = path
        if reason:
            message = f"Invalid path '{path}': {reason}"
        else:
            message = f"Invalid path '{path}'"
        super().__init__(message)
