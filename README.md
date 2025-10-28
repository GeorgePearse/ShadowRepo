# Shadow Repo

Sync files between a working directory and two separate git repositories.

## Overview

Shadow Repo allows you to maintain a single working directory that syncs with two completely separate git repositories. Different files in the working directory can be tracked by different repos, enabling a flexible workflow where:

- Files tracked by the main repo are ignored in the shadow repo
- Files tracked by the shadow repo are ignored in the main repo
- Each repo has its own git history and remote
- You can edit files in place and sync them seamlessly

## Use Cases

- **Configuration Management**: Keep environment-specific configs in a separate repo
- **Documentation**: Maintain internal docs separately from the codebase
- **Secrets Management**: Track .env files and credentials separately
- **Shared Infrastructure**: Sync terraform/docker files with a separate infra repo
- **Monorepo Overlays**: Layer repo-specific files on top of a shared codebase

## Installation

```bash
uv sync
uv run shadow --help
```

## Quick Start

### Initialize Shadow Repository

```bash
# Set up the shadow repo to sync with a remote
shadow init https://github.com/user/shadow-repo.git
```

### Define Shadow-Tracked Patterns

```bash
# Mark files/patterns to be tracked by shadow repo
shadow add "*.config.yaml"
shadow add ".env*"
shadow add "docs/internal/"
```

### Sync Both Repositories

```bash
# Pull from both main and shadow remotes
shadow sync
```

### Commit and Push

```bash
# Commit to specific repo
shadow commit "Update configs" --repo shadow

# Push both repos to remotes
shadow push
```

## Commands

### `shadow init <remote-url>`
Initialize shadow repository with a remote URL.

```bash
shadow init git@github.com:user/shadow-repo.git
```

### `shadow add <pattern>`
Add a gitignore-style pattern for shadow-tracked files.

```bash
shadow add "*.secret"
shadow add "docs/"
shadow add ".env*"
```

### `shadow status`
Show the status of both repositories and tracked patterns.

### `shadow sync`
Pull from both main and shadow remotes.

```bash
shadow sync
```

### `shadow commit <message>`
Commit changes to one or both repositories.

```bash
# Commit to main repo
shadow commit "Add feature" --repo main

# Commit to shadow repo
shadow commit "Update config" --repo shadow

# Commit to both
shadow commit "Sync update" --repo both
```

### `shadow push`
Push changes to both remote repositories.

```bash
shadow push
```

### `shadow info <file>`
Show which repo tracks a specific file.

```bash
shadow info "config.yaml"
```

### `shadow log`
Show git log for either repository.

```bash
shadow log --repo shadow -n 20
```

## How It Works

### Configuration

Shadow Repo stores configuration in `.shadow.yaml`:

```yaml
shadow_repo:
  remote: git@github.com:user/shadow-repo.git
  git_dir: .git-shadow
  gitignore_updated: 2025-10-28T10:30:00

tracked_patterns:
  - "*.config.yaml"
  - ".env*"
  - "docs/internal/"
```

### Git Directories

- **Main repo**: `.git/` (standard git directory)
- **Shadow repo**: `.git-shadow/` (separate git repository)

### Automatic .gitignore Management

Shadow Repo automatically maintains gitignore patterns:

- **Main repo `.gitignore`**: Lists shadow-tracked patterns (prevents accidental commits)
- **Shadow repo `info/exclude`**: Lists main-repo patterns (prevents accidental commits)

This ensures files are never accidentally tracked by both repositories.

### Pattern Matching

Shadow Repo uses gitignore-style patterns with `pathspec`:

```yaml
tracked_patterns:
  - "*.secret"        # All .secret files
  - ".env*"           # .env, .env.local, .env.production
  - "config/private/" # Private config directory
  - "docs/**/*.md"    # All markdown files in docs
```

## Architecture

### Core Modules

- **`config.py`**: Manages `.shadow.yaml` configuration
- **`git_ops.py`**: Wrapper around git operations using subprocess
- **`patterns.py`**: File pattern matching and classification
- **`gitignore.py`**: Automatic .gitignore management
- **`sync.py`**: Orchestrates sync operations between repos
- **`cli.py`**: Click-based command-line interface

### Design Decisions

1. **Separate .git directories**: Maintains complete git history separation
2. **Hard copy approach**: Files are real files, not symlinks (better tool compatibility)
3. **Automatic .gitignore**: Prevents accidental commits to wrong repo
4. **Pattern-based classification**: Flexible and supports all gitignore patterns

## Testing

Run the test suite:

```bash
uv run pytest tests/ -v
```

All 28 tests pass, covering:
- Configuration management
- Pattern matching and file classification
- Gitignore management
- Git operations wrapper

## Limitations and Considerations

1. **Two separate histories**: Each repo has its own git history
2. **Manual merge resolution**: If both repos modify the same logical feature, you need to manage that
3. **Shallow integration**: The main and shadow repos are separate; they don't deeply interoperate
4. **Branch management**: Shadow Repo assumes both repos use `main` as the default branch

## Development

### Add New Feature

1. Create feature branch
2. Write tests in `tests/`
3. Implement in `src/shadow_repo/`
4. Run tests: `uv run pytest tests/`
5. Commit: `git add . && git commit -m "..."`

### Type Checking

```bash
uv run mypy src/
```

### Code Formatting

```bash
uv run black src/ tests/
uv run ruff check src/ tests/ --fix
```

## Future Enhancements

- [ ] Conflict detection when both repos modify same file
- [ ] Automated test running on push
- [ ] Integration with git hooks
- [ ] Support for multiple shadow repos
- [ ] Git workflow automation
- [ ] Performance optimization for large repos

## License

MIT
