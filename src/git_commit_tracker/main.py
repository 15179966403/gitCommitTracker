"""
Main entry point for Git Commit Tracker application.

This module provides the main function to launch the GUI application.
"""

import logging
import sys

from git_commit_tracker.gui import MainWindow
from git_commit_tracker.utils import setup_logger


def main():
    """Main entry point for the application."""
    # Setup logging
    setup_logger(
        name="git_commit_tracker",
        level="INFO",
        log_dir="./logs",
        console=True
    )

    logger = logging.getLogger("git_commit_tracker")

    try:
        # Create and run GUI
        app = MainWindow()
        app.run()
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
