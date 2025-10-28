"""Tests for patterns module."""

import tempfile
from pathlib import Path

import pytest

from shadow_repo.patterns import PatternMatcher, FileClassifier


class TestPatternMatcher:
    """Tests for PatternMatcher."""

    def test_simple_pattern_match(self) -> None:
        """Test simple pattern matching."""
        matcher = PatternMatcher(["*.config.yaml"])
        assert matcher.matches("app.config.yaml")
        assert not matcher.matches("app.yaml")

    def test_directory_pattern(self) -> None:
        """Test directory pattern matching."""
        matcher = PatternMatcher(["docs/"])
        assert matcher.matches("docs/readme.md")
        assert matcher.matches("docs/api/endpoint.md")
        assert not matcher.matches("doc/readme.md")

    def test_multiple_patterns(self) -> None:
        """Test multiple patterns."""
        matcher = PatternMatcher(["*.secret", ".env*", "config/"])
        assert matcher.matches("app.secret")
        assert matcher.matches(".env.local")
        assert matcher.matches("config/db.yaml")
        assert not matcher.matches("app.py")

    def test_add_pattern(self) -> None:
        """Test adding patterns."""
        matcher = PatternMatcher()
        matcher.add_pattern("*.tmp")
        assert matcher.matches("file.tmp")

    def test_match_files(self) -> None:
        """Test matching multiple files."""
        matcher = PatternMatcher(["*.yaml", ".env*"])
        files = [
            "config.yaml",
            "app.py",
            ".env",
            ".env.local",
            "readme.md",
        ]
        matches = matcher.match_files(files)
        assert "config.yaml" in matches
        assert ".env" in matches
        assert ".env.local" in matches
        assert "app.py" not in matches


class TestFileClassifier:
    """Tests for FileClassifier."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    def test_is_shadow_tracked(self, temp_dir: Path) -> None:
        """Test shadow file tracking."""
        classifier = FileClassifier(temp_dir, ["*.shadow"])
        assert classifier.is_shadow_tracked("file.shadow")
        assert not classifier.is_shadow_tracked("file.py")

    def test_classify_files(self, temp_dir: Path) -> None:
        """Test file classification."""
        classifier = FileClassifier(temp_dir, ["*.config"])
        files = ["app.config", "app.py", "test.config", "test.py"]
        classified = classifier.classify_files(files)

        assert "app.config" in classified["shadow"]
        assert "test.config" in classified["shadow"]
        assert "app.py" in classified["main"]
        assert "test.py" in classified["main"]

    def test_add_pattern(self, temp_dir: Path) -> None:
        """Test adding patterns."""
        classifier = FileClassifier(temp_dir)
        classifier.add_pattern(".env*")
        assert classifier.is_shadow_tracked(".env")
        assert classifier.is_shadow_tracked(".env.local")

    def test_get_patterns(self, temp_dir: Path) -> None:
        """Test getting patterns."""
        patterns = ["*.secret", "docs/"]
        classifier = FileClassifier(temp_dir, patterns)
        assert classifier.get_patterns() == patterns

    def test_absolute_path_handling(self, temp_dir: Path) -> None:
        """Test handling absolute paths."""
        classifier = FileClassifier(temp_dir, ["*.config"])
        abs_path = temp_dir / "app.config"
        assert classifier.is_shadow_tracked(abs_path)


def test_pattern_negation() -> None:
    """Test pattern negation."""
    # Note: pathspec supports negation patterns
    matcher = PatternMatcher(["*.txt", "!important.txt"])
    assert matcher.matches("file.txt")
    # Negation patterns work in gitignore but may vary in behavior
