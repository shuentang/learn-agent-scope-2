"""高级第 0 课：AgentScope 服务层装配与请求边界。"""
from pathlib import Path
from typing import Any

from agentscope.app import create_app
from agentscope.app.workspace_manager import LocalWorkspaceManager


def build_app(
    storage: Any,
    message_bus: Any,
    workspace_dir: str | Path,
) -> Any:
    """装配不含知识库、worker、聊天调用的最小 AgentScope App。"""
    return create_app(
        storage=storage,
        message_bus=message_bus,
        workspace_manager=LocalWorkspaceManager(str(workspace_dir)),
        enable_index_worker=False,
        enable_channel_worker=False,
        enable_scheduler=False,
        title="Lesson 00 Service Boundaries",
    )


def inspect_app(app: Any) -> dict[str, object]:
    """返回 Router 路径与工厂在启动前写入的共享依赖名称。"""
    paths: list[str] = []
    for route in app.routes:
        if hasattr(route, "path"):
            paths.append(route.path)
        elif hasattr(route, "original_router"):
            paths.extend(
                child.path
                for child in route.original_router.routes
                if hasattr(child, "path")
            )
    paths.sort()
    state_names = (
        "storage",
        "message_bus",
        "workspace_manager",
        "knowledge_base_manager",
    )
    return {
        "route_count": len(paths),
        "routes": paths,
        "state": {
            name: getattr(app.state, name, None).__class__.__name__
            if getattr(app.state, name, None) is not None
            else None
            for name in state_names
        },
    }
