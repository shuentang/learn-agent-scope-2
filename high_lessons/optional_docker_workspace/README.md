# Docker Workspace / WorkspaceManager

本课验证 `DockerWorkspaceManager` 的两个关键边界：workspace id 不能逃逸
`basedir`，不同 workspace 使用不同目录。课程测试不创建容器；`--live` 只检查
Docker daemon 是否可用，真实容器创建仍需单独验收。

源码依据：`agentscope/app/workspace_manager/_docker_workspace_manager.py` 的
`DockerWorkspaceManager._workdir_for` 和 `agentscope/workspace/_docker/_docker_workspace.py`
的 `DockerWorkspace.initialize` / teardown 生命周期。

运行：

```powershell
agentscope\.venv\Scripts\python.exe -m unittest discover -s high_lessons\optional_docker_workspace -p test_lesson.py -q
agentscope\.venv\Scripts\python.exe high_lessons\optional_docker_workspace\demo.py
agentscope\.venv\Scripts\python.exe high_lessons\optional_docker_workspace\demo.py --live
```

`--live` 失败时记录为 `BLOCKED`，不能将路径隔离测试当作 Docker 容器验收。
