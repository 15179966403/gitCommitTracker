"""
ProjectScanner - Scan directories to discover Git repositories.

This module provides functionality to scan directories and identify
Git repositories for analysis.
"""

import logging
from pathlib import Path
from typing import List, Set, Optional

from git_commit_tracker.models import InvalidRepositoryError, PathValidationError


logger = logging.getLogger(__name__)


class ProjectScanner:
    """
    Scanner for discovering Git repositories in directories.

    This class provides methods to:
    - Scan a directory recursively for Git repositories
    - Validate individual paths as Git repositories
    - Maintain a collection of project paths
    - Check for duplicate paths

    Attributes:
        project_paths: Set of validated Git repository paths
    """

    def __init__(self):
        """Initialize the ProjectScanner with an empty path collection."""
        self.project_paths: Set[str] = set()

    def validate_git_repository(self, path: str) -> bool:
        """
        Validate that a path contains a Git repository.

        Args:
            path: Path to validate

        Returns:
            True if the path is a valid Git repository

        Raises:
            PathValidationError: If the path is invalid
        """
        path_obj = Path(path).resolve()

        # Check if path exists
        if not path_obj.exists():
            raise PathValidationError(
                path,
                reason="Path does not exist"
            )

        # Check if it's a directory
        if not path_obj.is_dir():
            raise PathValidationError(
                path,
                reason="Path is not a directory"
            )

        # Check for .git directory or file (for worktrees)
        git_indicator = path_obj / ".git"
        if not git_indicator.exists():
            raise PathValidationError(
                path,
                reason="No .git directory found (not a Git repository)"
            )

        return True

    def scan_directory(self, path: str, max_depth: int = 5) -> List[str]:
        """
        Scan a directory recursively to find Git repositories.

        Args:
            path: Root directory to scan
            max_depth: Maximum recursion depth (default: 5)

        Returns:
            List of paths to Git repositories found

        Raises:
            PathValidationError: If the root path is invalid
        """
        root_path = Path(path).resolve()

        # Validate root path exists
        if not root_path.exists():
            raise PathValidationError(
                path,
                reason="Root path does not exist"
            )

        if not root_path.is_dir():
            raise PathValidationError(
                path,
                reason="Root path is not a directory"
            )

        found_repos = []
        scanned_count = 0

        # Scan recursively
        def scan_recursive(current_path: Path, current_depth: int) -> None:
            nonlocal scanned_count

            if current_depth > max_depth:
                return

            try:
                for item in current_path.iterdir():
                    scanned_count += 1

                    # Skip hidden directories (except .git)
                    if item.name.startswith(".") and item.name != ".git":
                        continue

                    # Skip common non-project directories
                    if item.name in {
                        "node_modules", "venv", "env", ".venv",
                        "site-packages", "dist", "build", "__pycache__"
                    }:
                        continue

                    if item.is_dir():
                        # Check if this is a Git repository
                        git_dir = item / ".git"
                        if git_dir.exists():
                            try:
                                self.validate_git_repository(str(item))
                                found_repos.append(str(item))
                                logger.debug(f"Found Git repository: {item}")
                            except PathValidationError as e:
                                logger.debug(f"Skipping invalid repo {item}: {e}")
                        else:
                            # Recurse into subdirectory
                            scan_recursive(item, current_depth + 1)

            except PermissionError:
                logger.warning(f"Permission denied accessing: {current_path}")
            except Exception as e:
                logger.warning(f"Error scanning {current_path}: {e}")

        scan_recursive(root_path, 0)
        logger.info(f"Scanned {scanned_count} directories, found {len(found_repos)} Git repositories")

        return found_repos

    def add_project_path(self, path: str) -> bool:
        """
        Add a Git repository path to the collection.

        Args:
            path: Path to add

        Returns:
            True if the path was added successfully

        Raises:
            PathValidationError: If the path is invalid
        """
        # Validate the path
        self.validate_git_repository(path)

        # Resolve to absolute path
        resolved_path = str(Path(path).resolve())

        # Check for duplicates
        if resolved_path in self.project_paths:
            logger.warning(f"Path already exists in project list: {path}")
            return False

        self.project_paths.add(resolved_path)
        logger.info(f"Added project path: {resolved_path}")
        return True

    def remove_project_path(self, path: str) -> bool:
        """
        Remove a path from the project collection.

        Args:
            path: Path to remove (can be relative or absolute)

        Returns:
            True if the path was found and removed
        """
        resolved_path = str(Path(path).resolve())

        if resolved_path in self.project_paths:
            self.project_paths.remove(resolved_path)
            logger.info(f"Removed project path: {resolved_path}")
            return True

        logger.warning(f"Path not found in project list: {path}")
        return False

    def get_project_paths(self) -> List[str]:
        """
        Get the list of all project paths.

        Returns:
            List of project paths (sorted)
        """
        return sorted(self.project_paths)

    def clear_project_paths(self) -> None:
        """Clear all project paths from the collection."""
        count = len(self.project_paths)
        self.project_paths.clear()
        logger.info(f"Cleared {count} project paths")

    def find_git_repositories(self, root_paths: List[str]) -> List[str]:
        """
        Find all Git repositories under the given root paths.

        Args:
            root_paths: List of root directories to scan

        Returns:
            List of all Git repository paths found
        """
        all_repos: Set[str] = set()

        for root in root_paths:
            try:
                repos = self.scan_directory(root)
                all_repos.update(repos)
            except PathValidationError as e:
                logger.error(f"Error scanning {root}: {e}")
                continue

        logger.info(f"Found {len(all_repos)} total Git repositories")
        return sorted(all_repos)

    def has_path(self, path: str) -> bool:
        """
        Check if a path is already in the project collection.

        Args:
            path: Path to check

        Returns:
            True if the path is in the collection
        """
        resolved_path = str(Path(path).resolve())
        return resolved_path in self.project_paths

    def get_project_count(self) -> int:
        """
        Get the number of projects in the collection.

        Returns:
            Number of project paths
        """
        return len(self.project_paths)

    def is_duplicate(self, path: str, existing_paths: Optional[List[str]] = None) -> bool:
        """
        Check if a path is a duplicate of an existing path.

        Args:
            path: Path to check
            existing_paths: Optional list of existing paths (defaults to current collection)

        Returns:
            True if the path is a duplicate
        """
        resolved = str(Path(path).resolve())
        paths_to_check = existing_paths if existing_paths is not None else self.get_project_paths()

        # Check for exact matches
        for existing in paths_to_check:
            existing_resolved = str(Path(existing).resolve())
            if resolved == existing_resolved:
                return True

        return False
