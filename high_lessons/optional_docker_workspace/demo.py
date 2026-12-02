from __future__ import annotations

import argparse
import tempfile

from lesson import docker_daemon_status, manager_workspace_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="只读检查 Docker daemon")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        print("workspace-a:", manager_workspace_path(temp, "user-a/session-1"))
        print("workspace-b:", manager_workspace_path(temp, "user-b/session-1"))
    if args.live:
        ok, detail = docker_daemon_status()
        print("docker:", "PASS" if ok else "BLOCKED", detail)


if __name__ == "__main__":
    main()
