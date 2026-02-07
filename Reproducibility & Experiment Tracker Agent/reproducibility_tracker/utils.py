import platform
import hashlib
import os
import sys
import subprocess
from datetime import datetime
from typing import Dict, Optional, Tuple

try:
    import git
except ImportError:
    git = None

try:
    import psutil
except ImportError:
    psutil = None

from .schemas import SystemInfo, GitInfo, DependencyInfo

def get_system_info() -> SystemInfo:
    """Captures basic system information."""
    mem_total = None
    if psutil:
        mem_total = round(psutil.virtual_memory().total / (1024**3), 2)
    
    return SystemInfo(
        python_version=sys.version.split()[0],
        os_info=platform.platform(),
        cpu_info=platform.processor(),
        memory_total_gb=mem_total,
        timestamp=datetime.utcnow()
    )

def get_git_info(path: str = ".") -> Optional[GitInfo]:
    """Captures git status of the current working directory."""
    if not git:
        return None
    
    try:
        repo = git.Repo(path, search_parent_directories=True)
        return GitInfo(
            branch=repo.active_branch.name if not repo.head.is_detached else "HEAD",
            commit_hash=repo.head.object.hexsha,
            is_dirty=repo.is_dirty(),
            remote_url=repo.remotes.origin.url if repo.remotes else None
        )
    except (git.InvalidGitRepositoryError, Exception):
        return None

def get_file_hash(filepath: str, chunk_size: int = 8192) -> Tuple[str, int]:
    """Computes SHA256 hash and size of a file."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")
    
    hasher = hashlib.sha256()
    size = 0
    with open(filepath, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
            size += len(chunk)
            
    return hasher.hexdigest(), size

def get_installed_packages() -> DependencyInfo:
    """Captures installed packages using pip freeze format."""
    packages = {}
    try:
        # Use subprocess to call pip freeze for reliability across envs
        result = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True)
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if "==" in line:
                    name, version = line.split("==", 1)
                    packages[name] = version
                elif " @ " in line: # generic handle for local/git packages
                    parts = line.split(" @ ")
                    packages[parts[0]] = parts[1]
    except Exception:
        pass
        
    return DependencyInfo(packages=packages)
