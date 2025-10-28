"""Git operations wrapper."""

import subprocess
from pathlib import Path
from typing import Optional
import os


class GitOps:
    """Wrapper for git operations."""

    def __init__(self, repo_path: Path | str, git_dir: Optional[Path | str] = None):
        """Initialize git operations.

        Args:
            repo_path: Working directory path
            git_dir: Git directory (if different from .git)
        """
        self.repo_path = Path(repo_path).resolve()
        self.git_dir = Path(git_dir).resolve() if git_dir else self.repo_path / ".git"

    def _run_git(
        self,
        *args: str,
        check: bool = True,
        capture_output: bool = False,
    ) -> str:
        """Run git command.

        Args:
            *args: Git command arguments
            check: Raise exception if command fails
            capture_output: Capture stdout

        Returns:
            Command output if capture_output is True
        """
        env = os.environ.copy()
        env["GIT_DIR"] = str(self.git_dir)
        env["GIT_WORK_TREE"] = str(self.repo_path)

        cmd = ["git"] + list(args)

        try:
            result = subprocess.run(
                cmd,
                cwd=self.repo_path,
                env=env,
                capture_output=capture_output,
                text=True,
                check=check,
            )
            return result.stdout.strip() if capture_output else ""
        except subprocess.CalledProcessError as e:
            if check:
                raise RuntimeError(
                    f"Git command failed: {' '.join(cmd)}\n"
                    f"Error: {e.stderr}"
                ) from e
            return e.stdout.strip() if capture_output else ""

    def clone(self, remote_url: str) -> None:
        """Clone repository.

        Args:
            remote_url: Remote repository URL
        """
        # Remove .git suffix if present
        git_dir_parent = self.git_dir.parent
        git_dir_name = self.git_dir.name

        # Clone into a temporary directory first
        temp_dir = git_dir_parent / f"{git_dir_name}.tmp"
        try:
            subprocess.run(
                ["git", "clone", remote_url, str(temp_dir)],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True,
            )

            # Move .git directory from temp location
            if temp_dir.exists():
                # Extract just the .git directory
                temp_git = temp_dir / ".git"
                if temp_git.exists():
                    if self.git_dir.exists():
                        import shutil

                        shutil.rmtree(self.git_dir)
                    temp_git.rename(self.git_dir)
                # Clean up temp directory
                import shutil

                if temp_dir.exists():
                    shutil.rmtree(temp_dir)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to clone repository: {e.stderr}") from e

    def is_initialized(self) -> bool:
        """Check if git repository is initialized."""
        return self.git_dir.exists()

    def get_remote_url(self, remote: str = "origin") -> str:
        """Get remote URL.

        Args:
            remote: Remote name

        Returns:
            Remote URL
        """
        return self._run_git("config", "--get", f"remote.{remote}.url", capture_output=True)

    def add(self, *paths: str) -> None:
        """Stage files for commit.

        Args:
            *paths: File paths to stage
        """
        self._run_git("add", *paths)

    def commit(self, message: str, allow_empty: bool = False) -> str:
        """Create commit.

        Args:
            message: Commit message
            allow_empty: Allow empty commits

        Returns:
            Commit hash
        """
        args = ["commit", "-m", message]
        if allow_empty:
            args.append("--allow-empty")
        self._run_git(*args)
        return self._run_git("rev-parse", "HEAD", capture_output=True)

    def push(self, remote: str = "origin", branch: str = "main") -> None:
        """Push to remote.

        Args:
            remote: Remote name
            branch: Branch name
        """
        self._run_git("push", remote, branch)

    def pull(self, remote: str = "origin", branch: str = "main") -> None:
        """Pull from remote.

        Args:
            remote: Remote name
            branch: Branch name
        """
        self._run_git("pull", remote, branch)

    def get_status(self) -> str:
        """Get git status.

        Returns:
            Status output
        """
        return self._run_git("status", "--porcelain", capture_output=True)

    def get_log(self, max_count: int = 10) -> str:
        """Get git log.

        Args:
            max_count: Maximum number of commits to show

        Returns:
            Log output
        """
        return self._run_git(
            "log",
            "--oneline",
            f"-{max_count}",
            capture_output=True,
        )

    def get_current_branch(self) -> str:
        """Get current branch name.

        Returns:
            Branch name
        """
        return self._run_git("rev-parse", "--abbrev-ref", "HEAD", capture_output=True)

    def checkout_branch(self, branch: str) -> None:
        """Checkout branch.

        Args:
            branch: Branch name
        """
        self._run_git("checkout", branch)

    def create_branch(self, branch: str, start_point: Optional[str] = None) -> None:
        """Create new branch.

        Args:
            branch: Branch name
            start_point: Starting point for branch
        """
        if start_point:
            self._run_git("checkout", "-b", branch, start_point)
        else:
            self._run_git("checkout", "-b", branch)

    def list_files(self, relative_to_work_tree: bool = True) -> list[str]:
        """List tracked files.

        Args:
            relative_to_work_tree: Return paths relative to work tree

        Returns:
            List of file paths
        """
        output = self._run_git("ls-files", capture_output=True)
        return output.split("\n") if output else []

    def file_exists_in_git(self, file_path: str) -> bool:
        """Check if file is tracked by git.

        Args:
            file_path: File path

        Returns:
            True if file is tracked
        """
        files = self.list_files()
        return file_path in files

    def get_ignored_patterns(self) -> list[str]:
        """Get gitignore patterns.

        Returns:
            List of patterns
        """
        gitignore_path = self.repo_path / ".gitignore"
        if not gitignore_path.exists():
            return []

        patterns = []
        with open(gitignore_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    patterns.append(line)
        return patterns
