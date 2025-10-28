"""Gitignore file management."""

from pathlib import Path
from typing import Optional


class GitignoreManager:
    """Manages .gitignore files."""

    def __init__(self, repo_path: Path | str, git_dir: Path | str):
        """Initialize gitignore manager.

        Args:
            repo_path: Working directory path
            git_dir: Git directory path
        """
        self.repo_path = Path(repo_path).resolve()
        self.git_dir = Path(git_dir).resolve()

        # Main repo .gitignore
        self.main_gitignore = self.repo_path / ".gitignore"
        # Shadow repo info/exclude for gitignore
        self.shadow_exclude = self.git_dir / "info" / "exclude"

    def _read_file(self, file_path: Path) -> list[str]:
        """Read lines from file.

        Args:
            file_path: File path

        Returns:
            List of lines
        """
        if not file_path.exists():
            return []

        with open(file_path) as f:
            return [line.rstrip("\n") for line in f.readlines()]

    def _write_file(self, file_path: Path, lines: list[str]) -> None:
        """Write lines to file.

        Args:
            file_path: File path
            lines: Lines to write
        """
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "w") as f:
            for line in lines:
                f.write(line + "\n")

    def get_patterns(self, gitignore_file: Path) -> list[str]:
        """Get non-comment lines from gitignore file.

        Args:
            gitignore_file: Path to gitignore file

        Returns:
            List of patterns
        """
        lines = self._read_file(gitignore_file)
        return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]

    def add_patterns(
        self,
        gitignore_file: Path,
        patterns: list[str],
        section_header: str = "# Shadow repo tracked files",
    ) -> None:
        """Add patterns to gitignore file.

        Args:
            gitignore_file: Path to gitignore file
            patterns: Patterns to add
            section_header: Optional section header comment
        """
        if not patterns:
            return

        lines = self._read_file(gitignore_file)

        # Check if section already exists
        section_start = None
        for i, line in enumerate(lines):
            if line.strip() == section_header:
                section_start = i
                break

        if section_start is not None:
            # Find end of section (next comment or end of file)
            section_end = section_start + 1
            while section_end < len(lines) and lines[section_end].strip() and not lines[section_end].strip().startswith("#"):
                section_end += 1

            # Get existing patterns in this section
            existing_patterns = [
                lines[i].strip()
                for i in range(section_start + 1, section_end)
                if lines[i].strip() and not lines[i].strip().startswith("#")
            ]

            # Merge with new patterns, avoiding duplicates
            all_patterns = list(dict.fromkeys(existing_patterns + patterns))

            # Replace section
            lines = lines[:section_start] + [section_header] + all_patterns + lines[section_end:]
        else:
            # Add new section
            if lines and lines[-1].strip():
                lines.append("")  # Add blank line before section
            lines.append(section_header)
            lines.extend(patterns)

        # Remove duplicate blank lines at end
        while lines and not lines[-1].strip():
            lines.pop()

        self._write_file(gitignore_file, lines)

    def remove_patterns(
        self,
        gitignore_file: Path,
        patterns: list[str],
        section_header: str = "# Shadow repo tracked files",
    ) -> None:
        """Remove patterns from gitignore file.

        Args:
            gitignore_file: Path to gitignore file
            patterns: Patterns to remove
            section_header: Section header to look for
        """
        lines = self._read_file(gitignore_file)

        # Find and remove section
        section_start = None
        for i, line in enumerate(lines):
            if line.strip() == section_header:
                section_start = i
                break

        if section_start is not None:
            # Find end of section
            section_end = section_start + 1
            while section_end < len(lines) and lines[section_end].strip() and not lines[section_end].strip().startswith("#"):
                section_end += 1

            # Remove the entire section
            lines = lines[:section_start] + lines[section_end:]

        # Clean up trailing blank lines
        while lines and not lines[-1].strip():
            lines.pop()

        self._write_file(gitignore_file, lines)

    def update_main_gitignore(self, shadow_patterns: list[str]) -> None:
        """Update main repo .gitignore with shadow patterns.

        Args:
            shadow_patterns: Patterns to ignore in main repo
        """
        if not shadow_patterns:
            return
        self.add_patterns(self.main_gitignore, shadow_patterns)

    def update_shadow_exclude(self, main_patterns: list[str]) -> None:
        """Update shadow repo info/exclude with main repo patterns.

        Args:
            main_patterns: Patterns to ignore in shadow repo
        """
        if not main_patterns:
            return
        self.add_patterns(self.shadow_exclude, main_patterns, section_header="# Main repo tracked files")

    def get_main_patterns(self) -> list[str]:
        """Get patterns from main .gitignore.

        Returns:
            List of patterns
        """
        return self.get_patterns(self.main_gitignore)

    def get_shadow_patterns(self) -> list[str]:
        """Get patterns from shadow info/exclude.

        Returns:
            List of patterns
        """
        return self.get_patterns(self.shadow_exclude)
