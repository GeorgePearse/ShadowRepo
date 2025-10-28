"""Shadow Repo - Sync files between a working directory and two separate git repositories."""

__version__ = "0.1.0"
__author__ = "George Pearse"

from shadow_repo.config import Config
from shadow_repo.git_ops import GitOps
from shadow_repo.sync import SyncManager

__all__ = ["Config", "GitOps", "SyncManager", "__version__"]
