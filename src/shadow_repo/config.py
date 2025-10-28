"""Configuration management for shadow repo."""

from pathlib import Path
from typing import Optional
from datetime import datetime

import yaml


class Config:
    """Manages .shadow.yaml configuration file."""

    CONFIG_FILENAME = ".shadow.yaml"

    def __init__(self, work_dir: Path | str):
        """Initialize config manager.

        Args:
            work_dir: Working directory path
        """
        self.work_dir = Path(work_dir).resolve()
        self.config_path = self.work_dir / self.CONFIG_FILENAME
        self.data: dict = {}
        if self.config_path.exists():
            self.load()

    def load(self) -> None:
        """Load configuration from file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path) as f:
            self.data = yaml.safe_load(f) or {}

    def save(self) -> None:
        """Save configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w") as f:
            yaml.dump(self.data, f, default_flow_style=False, sort_keys=False)

    def exists(self) -> bool:
        """Check if config file exists."""
        return self.config_path.exists()

    def get_shadow_remote(self) -> str:
        """Get shadow repo remote URL."""
        return self.data.get("shadow_repo", {}).get("remote", "")

    def set_shadow_remote(self, remote: str) -> None:
        """Set shadow repo remote URL."""
        if "shadow_repo" not in self.data:
            self.data["shadow_repo"] = {}
        self.data["shadow_repo"]["remote"] = remote

    def get_git_dir(self) -> Path:
        """Get shadow repo git directory."""
        git_dir = self.data.get("shadow_repo", {}).get("git_dir", ".git-shadow")
        git_dir_path = Path(git_dir)

        # If relative path, resolve relative to work_dir
        if not git_dir_path.is_absolute():
            git_dir_path = self.work_dir / git_dir_path

        return git_dir_path.resolve()

    def set_git_dir(self, git_dir: Path | str) -> None:
        """Set shadow repo git directory."""
        if "shadow_repo" not in self.data:
            self.data["shadow_repo"] = {}
        # Store relative path if it's under work_dir, otherwise absolute
        path = Path(git_dir)
        try:
            relative = path.relative_to(self.work_dir)
            self.data["shadow_repo"]["git_dir"] = str(relative)
        except ValueError:
            self.data["shadow_repo"]["git_dir"] = str(path.resolve())

    def get_tracked_patterns(self) -> list[str]:
        """Get list of tracked patterns."""
        return self.data.get("tracked_patterns", [])

    def add_pattern(self, pattern: str) -> None:
        """Add a tracked pattern."""
        if "tracked_patterns" not in self.data:
            self.data["tracked_patterns"] = []
        if pattern not in self.data["tracked_patterns"]:
            self.data["tracked_patterns"].append(pattern)

    def remove_pattern(self, pattern: str) -> None:
        """Remove a tracked pattern."""
        if "tracked_patterns" in self.data:
            self.data["tracked_patterns"] = [
                p for p in self.data["tracked_patterns"] if p != pattern
            ]

    def set_patterns(self, patterns: list[str]) -> None:
        """Set all tracked patterns."""
        self.data["tracked_patterns"] = patterns

    def update_gitignore_timestamp(self) -> None:
        """Update the timestamp of last .gitignore update."""
        if "shadow_repo" not in self.data:
            self.data["shadow_repo"] = {}
        self.data["shadow_repo"]["gitignore_updated"] = datetime.now().isoformat()

    def get_main_repo_path(self) -> Path:
        """Get main repo path (working directory .git)."""
        return self.work_dir / ".git"

    def is_initialized(self) -> bool:
        """Check if shadow repo is initialized."""
        return bool(self.get_shadow_remote()) and self.get_git_dir().exists()
