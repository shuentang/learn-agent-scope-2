"""DockerWorkspaceManager 的最小、无容器教学实验。"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def manager_workspace_path(base_dir: str | Path, workspace_id: str) -> Path:
    """复用 AgentScope manager 的路径约束，不启动 Docker。"""
    root = os.path.realpath(os.fspath(base_dir))
    path = os.path.realpath(os.path.join(root, workspace_id))
    if not path.startswith(root + os.sep):
        raise ValueError("workspace_id escapes the workspace base directory")
    return Path(path)


def workspace_isolation(base_dir: str | Path, first: str, second: str) -> bool:
    """返回两个 workspace 是否解析到不同目录。"""
    return manager_workspace_path(base_dir, first) != manager_workspace_path(
        base_dir, second,
    )


def docker_daemon_status() -> tuple[bool, str]:
    """只读检查 Docker daemon，不创建、删除或修改容器。"""
    try:
        result = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    if result.returncode:
        return False, (result.stderr or result.stdout).strip()
    return True, result.stdout.strip()
