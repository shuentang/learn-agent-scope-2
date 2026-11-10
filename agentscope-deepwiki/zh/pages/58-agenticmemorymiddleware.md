# AgenticMemoryMiddleware

`AgenticMemoryMiddleware` 提供了一种基于 Markdown 文件的长期记忆系统，持久记录直接存储在智能体的工作区内。与基于向量数据库的记忆中间件不同，该架构依赖智能体本身通过文件系统工具（`Read`、`Write`）执行读写操作，从而确保完全透明、可供人工编辑，并且无需外部向量嵌入依赖即可运行 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:4-15]()。

---

## 1. 概览与数据流

该中间件在智能体工作区内维护一个专用目录存储。它将高层索引文件 `MEMORY.md` 注入系统提示词，使智能体能够动态检查、查询和更新长期事实 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:4-7]()。

### 核心组件
*   **`MEMORY.md`**：索引文件，包含指向各个主题文件的 Markdown 链接和摘要，通过 `on_system_prompt` 注入系统提示词 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-47]()。
*   **主题文件**：包含持久记录（例如用户画像、项目上下文）的 Markdown 文件，其前缀是由 `_MemoryFileHeader` 解析的 YAML frontmatter [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-43]()。
*   **智能体驱动的管理**：智能体使用标准文件系统工具管理自己的记忆库 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-57]()。

### 图：智能体记忆数据流（从自然语言到代码实体）
```mermaid
sequenceDiagram
    participant AgentNode as "Agent (agentscope.agent.Agent)"
    participant MiddlewareNode as "AgenticMemoryMiddleware (src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py)"
    participant ToolkitNode as "Toolkit (agentscope.tool.Toolkit)"
    participant WorkspaceNode as "WorkspaceBase (agentscope.workspace.WorkspaceBase)"

    Note over AgentNode, WorkspaceNode: "Initialization & Prompt Injection Phase"
    AgentNode->>MiddlewareNode: "on_system_prompt(ctx)"
    MiddlewareNode->>WorkspaceNode: "read_file('Memory/MEMORY.md')"
    WorkspaceNode-->>MiddlewareNode: "Markdown Index Content"
    MiddlewareNode-->>AgentNode: "Append SystemMsg Index"

    Note over AgentNode, WorkspaceNode: "Agent-Driven Read/Write Execution"
    AgentNode->>ToolkitNode: "call_tool('Write', filename='Memory/user.md')"
    ToolkitNode->>WorkspaceNode: "backend.write_file()"
    AgentNode->>ToolkitNode: "call_tool('Write', filename='Memory/MEMORY.md')"
    ToolkitNode->>WorkspaceNode: "backend.write_file()"
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:4-15](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-57]()

---

## 2. 记忆类型与 Schema

长期记忆条目被划分为离散的功能类型，以指导智能体进行组织 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:59-148]()。

| 记忆类型 | 描述 | 保存时机 |
| :--- | :--- | :--- |
| `user` | 用户角色、目标、职责和知识水平 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:65-85]()。 | 当发现用户偏好或专业能力时 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:78-80]()。 |
| `feedback` | 关于方法的指导——应避免什么、应重复什么 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:98-120]()。 | 当用户纠正你的方法，或确认某种非显而易见的做法有效时 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:106-112]()。 |
| `project` | 关于正在进行的工作、任务、缺陷或计划的上下文 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:140-148]()。 | 当了解到谁在做什么、为什么做或截止时间时 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:145-148]()。 |

Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:59-148]()

### 主题文件 Frontmatter Schema
主题文件遵循由 `_MemoryFileHeader` 管理的结构化 YAML frontmatter 格式 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-43]()：

```markdown
---
name: <Short Title>
description: <One-line summary for retrieval evaluation>
type: <user | feedback | project | reference>
---

<Memory body content>
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-43](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:59-64]()

---

## 3. 实现细节

`AgenticMemoryMiddleware` 继承自 `MiddlewareBase`，并挂接到智能体生命周期方法（`on_system_prompt` 和 `on_reasoning`）[src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-42]()。

### 图：代码实体架构（从自然语言到代码实体）
```mermaid
classDiagram
    class AgenticMemoryMiddleware {
        +str memory_dir
        +on_system_prompt(ctx)
        +on_reasoning(ctx)
        -_get_memory_index()
    }
    class MiddlewareBase {
        <<abstract>>
        +on_system_prompt()
        +on_reply()
        +on_reasoning()
    }
    class AgentNode["Agent"] {
        +AgentState state
        +Toolkit toolkit
        +list middlewares
    }
    class _MemoryFileHeader {
        +str filename
        +str path
        +str description
        +str type
    }
    class WorkspaceBase {
        +write_file()
        +read_file()
    }
    AgenticMemoryMiddleware --|> MiddlewareBase : "inherits"
    AgentNode "1" *-- "n" AgenticMemoryMiddleware : "executes"
    AgenticMemoryMiddleware ..> _MemoryFileHeader : "parses"
    AgenticMemoryMiddleware ..> WorkspaceBase : "uses for FS access"
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-42](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-41]()

### 核心函数
1.  **系统提示词注入**：通过 `WorkspaceBase` 读取 `MEMORY.md`，并将其追加到系统指令中 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-47]()。`DEFAULT_MEMORY_INSTRUCTIONS` 常量提供初始提示词模板，其中包含有关记忆类型及其使用方式的详细信息 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-148]()。
2.  **相关性选择**：在 `on_reasoning` 期间，中间件可以评估活跃主题的头部，并将相关片段作为 `HintBlock` 消息注入智能体上下文。此过程涉及对 LLM 的结构化输出调用，以根据当前对话选择相关的记忆文件 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:20-20]()。`_MemorySelection` Pydantic 模型定义了此选择所期望的结构化输出 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:200-203]()。
3.  **工作区持久化**：所有记忆文件都存储在智能体 `WorkspaceBase` 实例内的专用 `memory_dir` 下，确保跨会话的持久性。该目录通常默认命名为 `Memory` [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-48]()。`WorkspaceBase` 抽象负责底层文件系统操作，无论它是 `LocalWorkspace`、`DockerWorkspace`、`E2BWorkspace`、`OpenSandboxWorkspace`、`K8sWorkspace` 还是 `DaytonaWorkspace` [src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py:123-124](), [src/agentscope/workspace/_k8s/_k8s_workspace.py:142-143](), [src/agentscope/workspace/_daytona/_daytona_workspace.py:146-147]()。

Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-57](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:200-203](), [src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py:123-124](), [src/agentscope/workspace/_k8s/_k8s_workspace.py:142-143](), [src/agentscope/workspace/_daytona/_daytona_workspace.py:146-147]()

---

## 4. 示例用法

要使用 `AgenticMemoryMiddleware`，请为智能体配置标准文件工具（`Read` 和 `Write`）以及该中间件实例 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-57]()。

```python
from agentscope.middleware import AgenticMemoryMiddleware
from agentscope.agent import Agent
from agentscope.tool import Toolkit

# Initialize memory middleware
memory_mw = AgenticMemoryMiddleware()

# Bind middleware and tools to the agent
agent = Agent(
    name="memory_assistant",
    model=model,
    toolkit=Toolkit(tools=["Read", "Write"]),
    middlewares=[memory_mw]
)
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-57]()

---
