"""
Logger configuration and utilities.

This module provides logging configuration for the Git Commit Tracker application.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, List


# Default log format
DEFAULT_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Log levels
LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def setup_logger(
    name: str = "git_commit_tracker",
    level: str = "INFO",
    log_file: Optional[str] = None,
    log_dir: Optional[str] = None,
    console: bool = True
) -> logging.Logger:
    """
    Set up a logger with file and console handlers.

    Args:
        name: Logger name
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Specific log file name (defaults to app name with timestamp)
        log_dir: Directory for log files (defaults to './logs')
        console: Whether to add console handler

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(LOG_LEVELS.get(level.upper(), logging.INFO))

    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(DEFAULT_FORMAT, datefmt=DEFAULT_DATE_FORMAT)

    # Add console handler
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logger.level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # Add file handler
    if log_dir or log_file:
        # Determine log directory
        if log_dir is None:
            log_dir = "./logs"

        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)

        # Determine log file name
        if log_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = f"git_tracker_{timestamp}.log"

        log_file_path = log_path / log_file

        # Create rotating file handler (10MB max, keep 5 backups)
        file_handler = logging.handlers.RotatingFileHandler(
            log_file_path,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding="utf-8"
        )
        file_handler.setLevel(logger.level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        logger.info(f"Log file: {log_file_path}")

    return logger


def get_logger(name: str = "git_commit_tracker") -> logging.Logger:
    """
    Get an existing logger or create a default one.

    Args:
        name: Logger name

    Returns:
        Logger instance
    """
    logger = logging.getLogger(name)

    # If logger has no handlers, set up a basic configuration
    if not logger.handlers:
        return setup_logger(name, console=True)

    return logger


class LogCapture:
    """
    Context manager for capturing log messages.

    Useful for testing and temporary log capture.
    """

    def __init__(self, logger: logging.Logger, level: int = logging.INFO):
        """
        Initialize the log capture.

        Args:
            logger: Logger to capture from
            level: Minimum log level to capture
        """
        self.logger = logger
        self.level = level
        self.records: List[logging.LogRecord] = []
        self.handler: Optional[logging.Handler] = None

    def __enter__(self):
        """Start capturing log messages."""
        self.handler = LogCaptureHandler(self.records)
        self.handler.setLevel(self.level)
        self.logger.addHandler(self.handler)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Stop capturing log messages."""
        if self.handler:
            self.logger.removeHandler(self.handler)
        return False

    def get_messages(self) -> List[str]:
        """Get captured log messages as strings."""
        return [record.getMessage() for record in self.records]

    def get_records(self) -> List[logging.LogRecord]:
        """Get captured log records."""
        return self.records

    def clear(self) -> None:
        """Clear captured records."""
        self.records.clear()


class LogCaptureHandler(logging.Handler):
    """Custom logging handler that captures records in memory."""

    def __init__(self, records: List[logging.LogRecord]):
        """
        Initialize the handler.

        Args:
            records: List to store captured records
        """
        super().__init__()
        self.records = records

    def emit(self, record: logging.LogRecord) -> None:
        """Store the log record."""
        self.records.append(record)


def get_log_files(log_dir: str = "./logs") -> List[Path]:
    """
    Get list of log files in the specified directory.

    Args:
        log_dir: Directory to search for log files

    Returns:
        List of log file paths
    """
    log_path = Path(log_dir)

    if not log_path.exists():
        return []

    return sorted(log_path.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)


def clear_old_logs(log_dir: str = "./logs", keep_count: int = 5) -> int:
    """
    Remove old log files, keeping only the most recent ones.

    Args:
        log_dir: Directory containing log files
        keep_count: Number of most recent log files to keep

    Returns:
        Number of log files removed
    """
    log_files = get_log_files(log_dir)

    if len(log_files) <= keep_count:
        return 0

    removed = 0
    for old_log in log_files[keep_count:]:
        try:
            old_log.unlink()
            removed += 1
        except Exception as e:
            logging.getLogger(__name__).warning(f"Failed to remove old log {old_log}: {e}")

    return removed
