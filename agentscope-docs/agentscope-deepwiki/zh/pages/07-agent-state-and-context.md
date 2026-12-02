# 智能体状态与上下文

本页面详细介绍 AgentScope 如何管理智能体记忆、工具执行状态、任务跟踪以及上下文窗口优化。内容涵盖 `AgentState` 数据容器、`ToolContext`（包括已激活的工具组和 LRU 文件缓存）、`Task` 模型，以及自动化的上下文压缩工作流。

来源：`[src/agentscope/state/_state.py:1-203]`、`[src/agentscope/state/_task.py:1-39]`、`[src/agentscope/agent/_config.py:1-165]`

---

## 智能体状态架构

智能体的状态封装在 `AgentState` 类中（`[src/agentscope/state/_state.py:2-203]`），它是智能体在整个会话生命周期中持久信息的主要数据容器。

### AgentState 模型
`AgentState` 跟踪对话历史、任务进度、权限以及文件/工具上下文。当 `Agent` 初始化时，它会采用已有的状态或实例化一个新状态。每个状态对象都绑定到一个会话标识符。

| 属性 | 类型 | 描述 |
|-----------|------|-------------|
| `context` | `list[Msg]` | 包含所有消息块的顺序对话历史。 |
| `summary` | `str \| list` | 先前上下文的压缩摘要，会被前置到 LLM 提示词中。 |
| `tasks_context` | `TaskContext` | 跟踪目标与执行状态的 `Task` 对象集合（`[src/agentscope/state/_state.py:175-180]`）。 |
| `tool_context` | `ToolContext` | 工具的执行状态，包括活动组和文件缓存（`[src/agentscope/state/_state.py:32-44]`）。 |
| `permission_context` | `PermissionContext` | 权限引擎用于评估工具访问权限的状态（`[src/agentscope/state/_state.py:20-21]`）。 |
| `reply_context` | `ReplyContext` | 跟踪当前活动回复的状态（ID、迭代次数、结构化模式）（`[src/agentscope/state/_state.py:182-196]`）。 |

**图：状态与上下文代码实体映射**

```mermaid
classDiagram
    class Agent {
        +str name
        +AgentState state
        +Toolkit toolkit
        +reply_stream(inputs)
    }
    class AgentState {
        +list~Msg~ context
        +ReplyContext reply_context
        +ToolContext tool_context
        +TaskContext tasks_context
        +str session_id
        +str summary
    }
    class ReplyContext {
        +str reply_id
        +int cur_iter
        +Type~BaseModel~ structured_schema
        +dict structured_output
    }
    class ToolContext {
        +int max_cache_files
        +float max_cache_bytes
        +list~ReadCacheEntry~ read_file_cache
        +list~str~ activated_groups
        +get_cache(file_path, mtime)
        +cache_file(file_path, lines, mtime)
        +clean_file_cache(reserved_file_paths)
    }
    class TaskContext {
        +list~Task~ tasks
    }
    class Task {
        +str id
        +str subject
        +str state
        +list~str~ blocked_by
    }
    class ReadCacheEntry {
        +list~str~ lines
        +float updated_at
        +float bytes
        +str file_path
    }
    Agent --> AgentState : "holds"
    AgentState *-- ReplyContext : "contains"
    AgentState *-- ToolContext : "contains"
    AgentState *-- TaskContext : "contains"
    TaskContext *-- Task : "manages"
    ToolContext *-- ReadCacheEntry : "caches"
```

来源：`[src/agentscope/state/_state.py:23-203]`、`[src/agentscope/agent/_agent.py:117-194]`

---

## ToolContext 与 LRU 文件缓存

`ToolContext` 模型（`[src/agentscope/state/_state.py:32-44]`）维护与工具相关的运行时状态：

1.  **已激活组（`activated_groups`）**：跟踪当前为智能体启用了哪些工具组（`[src/agentscope/state/_state.py:42-44]`）。
2.  **读取文件缓存（`read_file_cache`）**：为文件读取工具（`Read`、`Write`、`Edit`）设计的缓存，用于避免冗余的文件系统操作和 token 开销（`[src/agentscope/state/_state.py:39-40]`）。
3.  **LRU 淘汰**：当突破 `max_cache_files`（默认 `100`）或 `max_cache_bytes`（默认 `25000` KB）阈值时，实施最近最少使用（LRU）淘汰（`[src/agentscope/state/_state.py:35-38]`、`[src/agentscope/state/_state.py:132-144]`）。
4.  **缓存验证**：`get_cache` 方法通过 `aiofiles.os.path.getmtime` 验证文件修改时间戳（`mtime`），以确保条目与底层文件系统保持一致（`[src/agentscope/state/_state.py:46-88]`）。

来源：`[src/agentscope/state/_state.py:23-174]`、`[tests/builtin_file_cache_test.py:1-197]`

---

## Task 模型

任务模型跟踪分配给智能体或由智能体创建的工作项。通过 `TaskContext`（`[src/agentscope/state/_state.py:175-180]`）和 `Task` 定义（`[src/agentscope/state/_task.py:10-39]`）进行管理，任务跟踪 `subject`、`description`、`state`（`pending`、`in_progress`、`completed`）、负责人和依赖关系（`blocks`、`blocked_by`）等元数据（`[src/agentscope/state/_task.py:25-38]`）。

工具在执行期间直接与 `AgentState.tasks_context` 交互。

来源：`[src/agentscope/state/_state.py:175-180]`、`[src/agentscope/state/_task.py:1-39]`

---

## 上下文压缩工作流

当对话增长到超出 LLM 的上下文窗口时，AgentScope 会基于 `ContextConfig` 中设置的阈值触发自动化压缩工作流。

### 配置参数
*   `trigger_ratio`：触发压缩的 token 比例（默认 `0.8`）。
*   `reserve_ratio`：要保留且不压缩的近期 token 比例（默认 `0.1`）。
*   `context_buffer_ratio`：位于 `trigger_ratio` 之前的缓冲区（默认 `0.2`），在此区域会通知智能体压缩即将到来，若启用了 `CompressContext` 工具，智能体便可自行压缩。
*   `compression_prompt`：用于引导压缩模型生成摘要的提示词。
*   `summary_template`：向智能体呈现压缩摘要的字符串模板。
*   `summary_schema`：结构化 Pydantic 模式（`SummarySchema`），强制生成的摘要涵盖 `task_overview`、`current_state`、`important_discoveries`、`next_steps` 和 `context_to_preserve`。
*   `compression_fallback_to_truncation`：若为 `True`（默认值），则在摘要生成失败时回退为截断最旧的上下文。

**图：上下文压缩数据流**

```mermaid
sequenceDiagram
    participant AG as "Agent._prepare_model_input"
    participant CC as "ContextConfig"
    participant MD as "ChatModelBase"
    participant ST as "AgentState"

    AG->>MD: "count_tokens(system_prompt + context)"
    MD-->>AG: "total_tokens"
    
    alt total_tokens > trigger_ratio * max_tokens
        AG->>AG: "_split_context_for_compression()"
        Note right of AG: "Splits history into ToCompress and ToReserve"
        
        AG->>MD: "_call_api_with_structured_output(SummarySchema)"
        MD-->>AG: "StructuredResponse (SummarySchema)"
        
        AG->>ST: "Update state.summary via summary_template"
        AG->>ST: "Prune old messages, keep ToReserve"
    end
    
    AG->>MD: "Call model with summary + reserved context"
```

来源：`[src/agentscope/agent/_config.py:1-165]`、`[src/agentscope/agent/_agent.py:1-1500]`

---

## 工具结果截断与卸载

大型工具输出可能淹没上下文窗口。AgentScope 通过大小限制和卸载器来解决此问题：
*   `ContextConfig.tool_result_limit`（默认 `50000` token）限制单个工具结果的大小。
*   溢出的结果会被拦截，推送到卸载器（例如由工作区支持的存储），并在消息上下文中替换为指针标记。

来源：`[src/agentscope/agent/_config.py:1-165]`、`[src/agentscope/agent/_agent.py:1280-1320]`

---
