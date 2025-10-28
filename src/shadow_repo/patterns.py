"""File pattern matching and classification."""

from pathlib import Path
from typing import Optional

import pathspec


class PatternMatcher:
    """Matches files against gitignore-style patterns."""

    def __init__(self, patterns: Optional[list[str]] = None):
        """Initialize pattern matcher.

        Args:
            patterns: List of gitignore-style patterns
        """
        self.patterns = patterns or []
        self.spec = pathspec.PathSpec.from_lines("gitwildmatch", self.patterns)

    def add_pattern(self, pattern: str) -> None:
        """Add a pattern.

        Args:
            pattern: Gitignore-style pattern
        """
        if pattern not in self.patterns:
            self.patterns.append(pattern)
            self.spec = pathspec.PathSpec.from_lines("gitwildmatch", self.patterns)

    def matches(self, file_path: str) -> bool:
        """Check if file matches any pattern.

        Args:
            file_path: File path (relative to work directory)

        Returns:
            True if file matches any pattern
        """
        return self.spec.match_file(file_path)

    def match_files(self, files: list[str]) -> list[str]:
        """Filter files that match patterns.

        Args:
            files: List of file paths

        Returns:
            Matching file paths
        """
        return [f for f in files if self.matches(f)]

    def get_patterns(self) -> list[str]:
        """Get current patterns.

        Returns:
            List of patterns
        """
        return self.patterns.copy()


class FileClassifier:
    """Classifies files as main-repo or shadow-repo tracked."""

    def __init__(
        self,
        work_dir: Path | str,
        shadow_patterns: Optional[list[str]] = None,
    ):
        """Initialize file classifier.

        Args:
            work_dir: Working directory path
            shadow_patterns: Patterns for shadow-repo tracked files
        """
        self.work_dir = Path(work_dir).resolve()
        self.shadow_matcher = PatternMatcher(shadow_patterns or [])

    def is_shadow_tracked(self, file_path: str | Path) -> bool:
        """Check if file is shadow-repo tracked.

        Args:
            file_path: File path (absolute or relative to work_dir)

        Returns:
            True if file matches shadow patterns
        """
        if isinstance(file_path, Path):
            # Convert to relative path if absolute
            if file_path.is_absolute():
                try:
                    file_path = file_path.relative_to(self.work_dir)
                except ValueError:
                    return False
            file_path = str(file_path)

        return self.shadow_matcher.matches(file_path)

    def classify_files(self, files: list[str]) -> dict[str, list[str]]:
        """Classify files into main and shadow tracked.

        Args:
            files: List of file paths (relative to work_dir)

        Returns:
            Dictionary with 'shadow' and 'main' keys containing file lists
        """
        shadow_files = []
        main_files = []

        for file_path in files:
            if self.is_shadow_tracked(file_path):
                shadow_files.append(file_path)
            else:
                main_files.append(file_path)

        return {
            "shadow": shadow_files,
            "main": main_files,
        }

    def add_pattern(self, pattern: str) -> None:
        """Add a shadow pattern.

        Args:
            pattern: Gitignore-style pattern
        """
        self.shadow_matcher.add_pattern(pattern)

    def get_patterns(self) -> list[str]:
        """Get shadow patterns.

        Returns:
            List of patterns
        """
        return self.shadow_matcher.get_patterns()

    def find_files(self, directory: Optional[Path | str] = None) -> list[str]:
        """Find all files in directory.

        Args:
            directory: Directory to search (defaults to work_dir)

        Returns:
            List of file paths relative to work_dir
        """
        search_dir = Path(directory) if directory else self.work_dir
        if not search_dir.is_absolute():
            search_dir = self.work_dir / search_dir
        search_dir = search_dir.resolve()

        files = []
        skip_dirs = {".git", ".git-shadow", ".pytest_cache", "__pycache__", ".venv"}

        for item in search_dir.rglob("*"):
            # Skip git directories and special directories
            if any(part in skip_dirs for part in item.parts):
                continue

            if item.is_file():
                try:
                    relative = item.relative_to(self.work_dir)
                    files.append(str(relative))
                except ValueError:
                    continue

        return sorted(files)
