# 工具包核心架构

目的：Toolkit 类、RegisteredTool、get_tool_schemas()、call_tool()、ToolGroup 激活、JSON 修复以及流式执行流水线。

本页介绍 AgentScope 中 `Toolkit` 类的架构，它是工具函数、MCP 客户端和智能体技能的中心注册表与执行引擎。Toolkit 负责工具注册、JSON schema 生成、统一流式执行、schema 引导的 JSON 参数修复，以及动态工具分组激活。

关于注册和执行具体工具的信息，请参阅 [4.2 工具注册与适配器]()。关于 MCP 客户端集成，请参阅 [4.4 MCP 集成]()。

---

## 概述

`Toolkit` 类 [src/agentscope/tool/_toolkit.py:66-86]() 是管理工具函数、MCP 客户端和智能体技能的核心模块。它提供以下方面的统一接口：

- **统一注册表**：管理 `ToolBase` 对象、`MCPClient` 实例和 `Skill` 对象，并将它们组织到分组中 [src/agentscope/tool/_toolkit.py:127-134]()。
- **JSON Schema 生成**：自动从文档字符串解析 schema，并合并动态的 Pydantic 模型扩展 [src/agentscope/tool/_types.py:56-153]()。
- **动态分组管理**：支持在运行时激活/停用工具分组，让智能体可以通过诸如 `ResetTools` 之类的元工具管理自身的工具上下文空间 [src/agentscope/tool/_toolkit.py:156-163]()。
- **统一执行流水线**：通过统一的异步/同步流水线执行工具，支持流式 `ToolChunk` 对象以及最终 `ToolResponse` 的组装 [src/agentscope/tool/_toolkit.py:1-695]()（另见 [src/agentscope/tool/_response.py:28-170]()）。
- **Schema 引导的 JSON 参数修复**：使用 `_json_loads_with_repair` 稳健地解析并修复格式错误或类型不匹配的工具参数 [src/agentscope/tool/_toolkit.py:26-26]()。

Sources: [src/agentscope/tool/_toolkit.py:66-163](), [src/agentscope/tool/_types.py:56-153]()

---

## 核心类结构

### Toolkit、ToolGroup 与 RegisteredTool

`Toolkit` 维护一个 `ToolGroup` 对象列表 [src/agentscope/tool/_toolkit.py:127-134]()。每个分组包含的工具会被包装为 `RegisteredTool` 数据类，以便进行 schema 管理和执行 [src/agentscope/tool/_types.py:25-42]()。

Title: "Toolkit Architecture Diagram"
```mermaid
classDiagram
    class Toolkit["Toolkit"] {
        +list[ToolGroup] tool_groups
        +RegisteredTool builtin_meta_tool
        +RegisteredTool builtin_skill_viewer
        +get_tool_schemas(groups)
        +call_tool(tool_call, state)
    }
    
    class ToolGroup["ToolGroup"] {
        +str name
        +str description
        +str instructions
        +list[ToolBase] tools
        +list[MCPClient] mcps
        +list[Skill] skills
    }
    
    class RegisteredTool["RegisteredTool"] {
        +ToolBase tool
        +Type[BaseModel] extended_model
        +str group
        +str original_name
        +get_tool_schema()
    }
    
    class ToolBase["ToolBase"] {
        <<interface>>
        +str name
        +str description
        +dict input_schema
        +check_permissions()
        +call()
    }

    Toolkit "1" *-- "many" ToolGroup : "manages"
    ToolGroup "1" *-- "many" ToolBase : "contains"
    RegisteredTool "1" *-- "1" ToolBase : "wraps"
```

**关键实体：**

| 实体 | 作用 | 参考 |
|-----------|------|---------|
| `Toolkit` | 工具发现与执行的中心编排器。 | [src/agentscope/tool/_toolkit.py:66-86]() |
| `ToolGroup` | 用于组织工具、技能和 MCP 客户端的逻辑容器。 | [src/agentscope/tool/_toolkit.py:38-38](), [src/agentscope/tool/_tool_group.py:10-17]() |
| `RegisteredTool` | 用于执行和 schema 扩展的元数据包装器。 | [src/agentscope/tool/_types.py:25-42]() |
| `ToolBase` | 所有工具实现的抽象基类。 | [src/agentscope/tool/_base.py:1-50]() |

Sources: [src/agentscope/tool/_toolkit.py:66-170](), [src/agentscope/tool/_types.py:25-42](), [src/agentscope/tool/_tool_group.py:10-40]()

---

## 工具注册与 Schema 生成

### JSON Schema 提取

`Toolkit` 依赖 `ToolBase.input_schema`，它由 `FunctionTool` 或 `MCPTool` 之类的适配器生成。对于标准 Python 函数，schema 由类型提示和文档字符串推导而来。

- **移除 Title**：`_remove_title_field` 函数递归地移除生成 schema 中的 `title` 字段，以减少 LLM 的 token 噪声 [src/agentscope/tool/_utils.py:123-156]()。

### 通过 RegisteredTool 扩展 Schema

`RegisteredTool.get_tool_schema()` 方法允许动态修改工具的接口 [src/agentscope/tool/_types.py:56-153]()：
- **合并**：将原始函数 schema 与 `extended_model`（Pydantic `BaseModel`）合并。
- **冲突解决**：校验扩展字段不会与已有的函数参数冲突 [src/agentscope/tool/_types.py:98-104]()。
- **$defs 支持**：合并来自 `$defs` 的嵌套模型定义，以支持复杂对象输入，在合并过程中保留结构，同时检查定义冲突 [src/agentscope/tool/_types.py:118-151]()。

Sources: [src/agentscope/tool/_types.py:56-153](), [src/agentscope/tool/_toolkit.py:171-182]()

---

## 工具执行流水线与参数修复

### JSON 参数修复（`_json_loads_with_repair`）

当 LLM 生成流式或不完整的工具参数（例如在 `ToolCallBlock` 中）时，载荷可能不完整或存在类型不匹配。`_json_loads_with_repair` 函数会稳健地处理这种情况 [src/agentscope/_utils/_common.py:1-50]()：
- **标准解析**：尝试直接进行 JSON 解码，并带有回退修复策略。
- **修复工具**：借助 schema 引导，尽力修正类型和语法。
- **错误处理**：如果无法恢复，则抛出带有详细错误信息的解析异常，以引导智能体进行自我纠正。

### 统一的异步/同步流式执行

`Toolkit.call_tool` 方法为执行任意工具提供统一入口，它会校验可用性，并通过 `ToolChunk` 和 `ToolResponse` 处理流 [src/agentscope/tool/_response.py:28-170]()。

Title: "Unified Tool Execution Data Flow"
```mermaid
flowchart TB
    subgraph "NaturalLanguageSpace"
        Input["ToolCallBlock<br/>(UserPrompt / LLMGeneration)"]
    end

    subgraph "ToolkitOrchestration"
        Parse["_json_loads_with_repair<br/>(src/agentscope/_utils/_common.py)"]
        Lookup["Toolkit.check_tool_available<br/>(src/agentscope/tool/_toolkit.py)"]
    end

    subgraph "CodeEntitySpace"
        Perm["ToolBase.check_permissions<br/>(src/agentscope/tool/_base.py)"]
        Exec["ExecuteToolEntity<br/>(Sync/Async Call & Generators)"]
        Wrap["ToolResponse & ToolChunk<br/>(src/agentscope/tool/_response.py)"]
    end

    Input --> Parse
    Parse --> Lookup
    Lookup -->|"Found & Active"| Perm
    Perm -->|"Decision: ALLOW"| Exec
    Exec --> Wrap
```

**执行步骤：**
1. **可用性检查**：通过内部检查确认工具存在，且其所在分组当前已在 `AgentState.tool_context.activated_groups` 中激活 [src/agentscope/tool/_toolkit.py:66-182]()。
2. **参数修复**：针对工具的输入 schema，使用 `_json_loads_with_repair()` 解析并修复工具参数 [src/agentscope/tool/_toolkit.py:26-26]()。
3. **权限评估**：在执行前调用 `check_permissions` [src/agentscope/tool/_base.py:1-50]()。
4. **流式传输**：结果以 `ToolChunk` 对象的形式产出，并聚合为 `ToolResponse` [src/agentscope/tool/_response.py:28-170]()。

Sources: [src/agentscope/tool/_toolkit.py:66-182](), [src/agentscope/tool/_response.py:28-170]()

---

## 工具分组激活与技能

AgentScope 支持动态工具管理，智能体可以启用或禁用工具集合，以管理上下文窗口的效率。

### ToolGroup 激活逻辑
- **“basic”分组**：始终处于激活状态，默认包含在 schema 生成中 [src/agentscope/tool/_toolkit.py:127-134]()。
- **激活状态**：在工具调用和 schema 查询期间，会与 `AgentState.tool_context.activated_groups` 进行核对 [src/agentscope/tool/_toolkit.py:171-182]()。
- **元工具（`ResetTools`）**：一个内置元工具 [src/agentscope/tool/_toolkit.py:156-163]()，允许智能体修改自身的 `activated_groups` 列表。

### 技能集成
技能被视为一种专门化资源。虽然技能不能像工具那样被直接调用，但 `SkillViewer` 工具 [src/agentscope/tool/_toolkit.py:165-169]() 允许智能体读取完整的技能指令。

`Toolkit` 通过 `SkillLoaderBase` 的实现来管理技能，例如 `LocalSkillLoader` [src/agentscope/tool/_toolkit.py:24-24]()，后者会扫描目录以查找技能定义文件 [src/agentscope/tool/_toolkit.py:82-86]()。`Toolkit` 使用内置模板生成组合后的技能指令提示词 [src/agentscope/tool/_toolkit.py:51-63]()。

Title: "Skill and Group Mapping"
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        UserReq["User Request"]
        SysPrompt["System Prompt Instructions"]
    end

    subgraph "ToolkitOrchestration"
        ToolkitInstance["Toolkit<br/>(src/agentscope/tool/_toolkit.py)"]
        TGInstance["ToolGroup<br/>(src/agentscope/tool/_tool_group.py)"]
    end

    subgraph "CodeEntitySpace"
        RTInstance["RegisteredTool<br/>(src/agentscope/tool/_types.py)"]
        TBInstance["ToolBase Implementation<br/>(e.g., Bash, Read)"]
        SKInstance["Skill<br/>(src/agentscope/skill/__init__.py)"]
        LSLInstance["LocalSkillLoader<br/>(src/agentscope/skill/_local_loader.py)"]
        RT_Meta["ResetTools<br/>(src/agentscope/tool/_builtin/_meta.py)"]
    end

    UserReq --> ToolkitInstance
    ToolkitInstance --> TGInstance
    TGInstance --> RTInstance
    RTInstance --> TBInstance
    TGInstance --> LSLInstance
    LSLInstance --> SKInstance
    ToolkitInstance --> RT_Meta
    SysPrompt -.->|Contains| ToolkitInstance
```

Sources: [src/agentscope/tool/_toolkit.py:51-169](), [src/agentscope/tool/_toolkit.py:257-308](), [src/agentscope/tool/_tool_group.py:10-108]()

---
