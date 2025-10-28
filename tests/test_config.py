"""Tests for config module."""

import tempfile
from pathlib import Path

import pytest

from shadow_repo.config import Config


@pytest.fixture
def temp_dir():
    """Create temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


def test_config_creation(temp_dir: Path) -> None:
    """Test config creation."""
    config = Config(temp_dir)
    assert config.work_dir == temp_dir
    assert not config.exists()


def test_config_set_shadow_remote(temp_dir: Path) -> None:
    """Test setting shadow remote."""
    config = Config(temp_dir)
    config.set_shadow_remote("https://github.com/user/shadow-repo.git")
    assert config.get_shadow_remote() == "https://github.com/user/shadow-repo.git"


def test_config_patterns(temp_dir: Path) -> None:
    """Test pattern management."""
    config = Config(temp_dir)

    config.add_pattern("*.config.yaml")
    config.add_pattern("docs/")

    patterns = config.get_tracked_patterns()
    assert "*.config.yaml" in patterns
    assert "docs/" in patterns


def test_config_save_and_load(temp_dir: Path) -> None:
    """Test saving and loading config."""
    config = Config(temp_dir)
    config.set_shadow_remote("https://github.com/user/shadow.git")
    config.add_pattern("*.secret")
    config.save()

    # Load in new instance
    config2 = Config(temp_dir)
    assert config2.get_shadow_remote() == "https://github.com/user/shadow.git"
    assert "*.secret" in config2.get_tracked_patterns()


def test_config_git_dir(temp_dir: Path) -> None:
    """Test git directory configuration."""
    config = Config(temp_dir)
    git_dir = temp_dir / ".git-shadow"
    config.set_git_dir(git_dir)

    assert config.get_git_dir() == git_dir

    # Test relative path
    config.save()
    config2 = Config(temp_dir)
    assert config2.get_git_dir() == git_dir


def test_config_remove_pattern(temp_dir: Path) -> None:
    """Test pattern removal."""
    config = Config(temp_dir)
    config.add_pattern("file1.py")
    config.add_pattern("file2.py")

    config.remove_pattern("file1.py")
    patterns = config.get_tracked_patterns()

    assert "file1.py" not in patterns
    assert "file2.py" in patterns


def test_config_main_repo_path(temp_dir: Path) -> None:
    """Test main repo path."""
    config = Config(temp_dir)
    assert config.get_main_repo_path() == temp_dir / ".git"
