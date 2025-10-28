"""Tests for gitignore module."""

import tempfile
from pathlib import Path

import pytest

from shadow_repo.gitignore import GitignoreManager


@pytest.fixture
def temp_dir():
    """Create temporary directory with git structure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        work_dir = Path(tmpdir)
        git_dir = work_dir / ".git-shadow"
        git_dir.mkdir()
        (git_dir / "info").mkdir()
        yield work_dir, git_dir


def test_read_file(temp_dir):
    """Test reading file."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    # Create a test file
    test_file = work_dir / "test.txt"
    test_file.write_text("line1\nline2\nline3\n")

    lines = manager._read_file(test_file)
    assert lines == ["line1", "line2", "line3"]


def test_write_file(temp_dir):
    """Test writing file."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    test_file = work_dir / "test.txt"
    manager._write_file(test_file, ["line1", "line2"])

    content = test_file.read_text()
    assert content == "line1\nline2\n"


def test_get_patterns(temp_dir):
    """Test getting patterns from gitignore."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    # Create gitignore
    gitignore = work_dir / ".gitignore"
    gitignore.write_text("*.py\n# comment\n.env\n")

    patterns = manager.get_patterns(gitignore)
    assert "*.py" in patterns
    assert ".env" in patterns
    # Comments should be excluded
    assert "# comment" not in patterns


def test_add_patterns(temp_dir):
    """Test adding patterns to gitignore."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    gitignore = work_dir / ".gitignore"
    manager.add_patterns(gitignore, ["*.secret", ".env*"])

    content = gitignore.read_text()
    assert "*.secret" in content
    assert ".env*" in content
    assert "# Shadow repo tracked files" in content


def test_add_patterns_multiple_times(temp_dir):
    """Test adding patterns multiple times."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    gitignore = work_dir / ".gitignore"

    manager.add_patterns(gitignore, ["*.secret"])
    manager.add_patterns(gitignore, ["*.env"])

    content = gitignore.read_text()
    assert "*.secret" in content
    assert "*.env" in content
    # Should only have one header
    assert content.count("# Shadow repo tracked files") == 1


def test_remove_patterns(temp_dir):
    """Test removing patterns from gitignore."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    gitignore = work_dir / ".gitignore"
    manager.add_patterns(gitignore, ["*.secret", ".env*"])
    manager.remove_patterns(gitignore, ["*.secret", ".env*"])

    content = gitignore.read_text()
    # Should not contain section
    assert "# Shadow repo tracked files" not in content or content.strip() == ""


def test_update_main_gitignore(temp_dir):
    """Test updating main gitignore."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    manager.update_main_gitignore(["*.shadow", "shadow_files/"])

    gitignore = work_dir / ".gitignore"
    assert gitignore.exists()
    content = gitignore.read_text()
    assert "*.shadow" in content


def test_update_shadow_exclude(temp_dir):
    """Test updating shadow exclude."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    manager.update_shadow_exclude(["*.py", "main/"])

    exclude = git_dir / "info" / "exclude"
    assert exclude.exists()
    content = exclude.read_text()
    assert "*.py" in content
    assert "# Main repo tracked files" in content


def test_get_main_patterns(temp_dir):
    """Test getting main patterns."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    manager.update_main_gitignore(["*.shadow", ".shadow/"])

    patterns = manager.get_main_patterns()
    assert "*.shadow" in patterns
    assert ".shadow/" in patterns


def test_get_shadow_patterns(temp_dir):
    """Test getting shadow patterns."""
    work_dir, git_dir = temp_dir
    manager = GitignoreManager(work_dir, git_dir)

    manager.update_shadow_exclude(["*.py", "src/"])

    patterns = manager.get_shadow_patterns()
    assert "*.py" in patterns
    assert "src/" in patterns
