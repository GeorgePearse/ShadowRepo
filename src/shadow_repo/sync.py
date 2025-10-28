"""Sync management between main and shadow repos."""

from pathlib import Path
from typing import Optional

from shadow_repo.config import Config
from shadow_repo.git_ops import GitOps
from shadow_repo.patterns import FileClassifier
from shadow_repo.gitignore import GitignoreManager


class SyncManager:
    """Manages synchronization between main and shadow repos."""

    def __init__(self, work_dir: Path | str):
        """Initialize sync manager.

        Args:
            work_dir: Working directory path
        """
        self.work_dir = Path(work_dir).resolve()
        self.config = Config(self.work_dir)
        self.main_git = GitOps(self.work_dir)
        self.shadow_git = GitOps(self.work_dir, self.config.get_git_dir())
        self.classifier = FileClassifier(
            self.work_dir, self.config.get_tracked_patterns()
        )
        self.gitignore_manager = GitignoreManager(
            self.work_dir, self.config.get_git_dir()
        )

    def initialize(self, shadow_remote: str) -> None:
        """Initialize shadow repo.

        Args:
            shadow_remote: Shadow repo remote URL
        """
        if self.config.exists() and self.shadow_git.is_initialized():
            raise RuntimeError("Shadow repo already initialized")

        # Clone shadow repo
        self.shadow_git.clone(shadow_remote)

        # Initialize config
        self.config.set_shadow_remote(shadow_remote)
        self.config.save()

    def add_pattern(self, pattern: str) -> None:
        """Add shadow-tracked pattern.

        Args:
            pattern: Gitignore-style pattern
        """
        self.config.add_pattern(pattern)
        self.classifier.add_pattern(pattern)
        self.config.save()
        self._update_gitignore()

    def status(self) -> dict:
        """Get sync status.

        Returns:
            Dictionary with status information
        """
        if not self.config.exists():
            return {"initialized": False, "error": "Shadow repo not initialized"}

        try:
            main_status = self.main_git.get_status()
            shadow_status = self.shadow_git.get_status()

            return {
                "initialized": True,
                "main_repo": {"status": main_status or "clean"},
                "shadow_repo": {"status": shadow_status or "clean"},
                "patterns": self.config.get_tracked_patterns(),
            }
        except Exception as e:
            return {"initialized": True, "error": str(e)}

    def _update_gitignore(self) -> None:
        """Update .gitignore files for both repos."""
        shadow_patterns = self.config.get_tracked_patterns()

        # Update main repo .gitignore with shadow patterns
        if shadow_patterns:
            self.gitignore_manager.update_main_gitignore(shadow_patterns)

        # Get all files in main repo and filter for shadow exclude
        main_files = self.main_git.list_files()
        main_patterns = [f for f in main_files if not self.classifier.is_shadow_tracked(f)]

        if main_patterns:
            self.gitignore_manager.update_shadow_exclude(main_patterns)

    def sync(self, pull_main: bool = True, pull_shadow: bool = True) -> dict:
        """Sync both repos with remotes.

        Args:
            pull_main: Pull from main repo
            pull_shadow: Pull from shadow repo

        Returns:
            Dictionary with sync results
        """
        if not self.config.exists():
            raise RuntimeError("Shadow repo not initialized")

        results = {}

        try:
            if pull_main:
                self.main_git.pull()
                results["main"] = "pulled"
        except Exception as e:
            results["main"] = f"error: {e}"

        try:
            if pull_shadow:
                # Switch to main branch for shadow repo
                current_branch = self.shadow_git.get_current_branch()
                target_branch = "main"
                if current_branch != target_branch:
                    try:
                        self.shadow_git.checkout_branch(target_branch)
                    except Exception:
                        # Branch might not exist, create it from origin
                        self.shadow_git.create_branch(target_branch, f"origin/{target_branch}")

                self.shadow_git.pull()
                results["shadow"] = "pulled"
        except Exception as e:
            results["shadow"] = f"error: {e}"

        self._update_gitignore()
        return results

    def commit_shadow(self, message: str, files: Optional[list[str]] = None) -> str:
        """Commit changes to shadow repo.

        Args:
            message: Commit message
            files: Specific files to commit (None = all shadow files)

        Returns:
            Commit hash
        """
        if not self.config.exists():
            raise RuntimeError("Shadow repo not initialized")

        if files is None:
            # Stage all shadow-tracked files
            status = self.shadow_git.get_status()
            if not status:
                return "no changes"

            for line in status.split("\n"):
                if line.strip():
                    file_path = line[3:].strip()
                    if self.classifier.is_shadow_tracked(file_path):
                        self.shadow_git.add(file_path)
        else:
            # Stage specified files
            for file_path in files:
                self.shadow_git.add(file_path)

        return self.shadow_git.commit(message)

    def commit_main(self, message: str, files: Optional[list[str]] = None) -> str:
        """Commit changes to main repo.

        Args:
            message: Commit message
            files: Specific files to commit (None = all main repo files)

        Returns:
            Commit hash
        """
        status = self.main_git.get_status()
        if not status:
            return "no changes"

        if files is None:
            # Stage all main-repo files
            for line in status.split("\n"):
                if line.strip():
                    file_path = line[3:].strip()
                    if not self.classifier.is_shadow_tracked(file_path):
                        self.main_git.add(file_path)
        else:
            # Stage specified files
            for file_path in files:
                self.main_git.add(file_path)

        return self.main_git.commit(message)

    def push_all(self) -> dict:
        """Push both repos to remotes.

        Returns:
            Dictionary with push results
        """
        results = {}

        try:
            self.main_git.push()
            results["main"] = "pushed"
        except Exception as e:
            results["main"] = f"error: {e}"

        try:
            self.shadow_git.push()
            results["shadow"] = "pushed"
        except Exception as e:
            results["shadow"] = f"error: {e}"

        return results

    def get_info(self, file_path: str) -> dict:
        """Get information about which repo tracks a file.

        Args:
            file_path: File path

        Returns:
            Dictionary with file info
        """
        is_shadow = self.classifier.is_shadow_tracked(file_path)
        return {
            "file": file_path,
            "repo": "shadow" if is_shadow else "main",
            "patterns": self.config.get_tracked_patterns(),
        }

    def log(self, repo: str = "main", max_count: int = 10) -> str:
        """Get git log.

        Args:
            repo: Repository name ("main" or "shadow")
            max_count: Number of commits to show

        Returns:
            Log output
        """
        git_ops = self.shadow_git if repo == "shadow" else self.main_git
        return git_ops.get_log(max_count)
