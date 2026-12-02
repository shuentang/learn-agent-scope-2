# WorkspaceBase 与 LocalWorkspace

工作区为智能体提供沙箱化执行环境，管理工具、技能等资源，以及用于已卸载上下文和工具结果的持久化存储 [src/agentscope/workspace/_base.py:5-10]()。`WorkspaceBase` 抽象基类定义了统一的生命周期与发现接口 [src/agentscope/workspace/_base.py:14-26]()，而 `LocalWorkspace` 在主机本地文件系统上实现该契约 [src/agentscope/workspace/_local_workspace.py:65-74]()。

来源：[src/agentscope/workspace/_base.py:5-26]()，[src/agentscope/workspace/_local_workspace.py:65-74]()

## WorkspaceBase 接口

`WorkspaceBase` 是抽象基类，定义了所有工作区后端的契约，包括本地环境和沙箱化环境 [src/agentscope/workspace/_base.py:14-26]()。它管理诸如 `workspace_id` 和 `is_alive` 生命周期标志之类的属性。

### 生命周期管理
工作区遵循严格的生命周期，以确保资源（例如 MCP 连接或容器化环境）被正确供应和释放。

| 方法 | 说明 |
| :--- | :--- |
| `initialize()` | 供应资源、恢复 MCP 声明并播种初始技能 [src/agentscope/workspace/_base.py:177-190]()。 |
| `close()` | 释放所有资源和活动连接 [src/agentscope/workspace/_sandboxed_base.py:159-164]()。 |
| `reset()` | 清除每个会话的状态，并将工作区恢复到空状态。 |
| `__aenter__` / `__aexit__` | 提供异步上下文管理器支持，自动调用 `initialize` 和 `close`。 |

### 发现与卸载
`Agent` 类和应用层通过若干关键的发现与持久化方法使用工作区：
*   **发现**：`list_tools()`、`list_mcps()` 和 `list_skills()` 允许智能体检查其在沙箱内的能力 [src/agentscope/workspace/_base.py:22-28]()。
*   **持久化**：`offload_context()` 和 `offload_tool_result()` 将大型或多模态数据从主对话历史移出，存放到工作区存储中 [src/agentscope/workspace/_base.py:9-10]()。

来源：[src/agentscope/workspace/_base.py:5-28]()，[src/agentscope/workspace/_sandboxed_base.py:159-164]()

## LocalWorkspace 实现与文件系统布局

`LocalWorkspace` 使用本地文件系统实现工作区接口，将文件组织到结构化目录布局中，并为 MCP 客户端和技能管理持久状态 [src/agentscope/workspace/_local_workspace.py:65-74]()。

### 文件系统布局
初始化时，`LocalWorkspace` 在其 `workdir` 内创建并管理以下目录结构 [src/agentscope/workspace/_local_workspace.py:67-74]()：

```text
{workdir}/
├── .mcp          # JSON array of persisted MCPClient configurations
├── data/         # Offloaded multimodal files (images, audio, etc.)
├── skills/       # .seed template, plus one partition per agent
│   ├── .seed     # Template directory for equipping new partitions
│   └── {agent}/  # Partitioned skill storage per agent
└── sessions/     # Per-session context.jsonl and tool-result files
```

### 工具列表
`LocalWorkspace.list_tools()` 提供核心文件系统和 shell 工具。它根据操作系统动态选择 shell：Windows（`nt`）使用 `PowerShell`，POSIX 系统使用 `Bash` [src/agentscope/workspace/_local_workspace.py:150-153]()。标准工具集包括 `Edit`、`Glob`、`Grep`、`Read` 和 `Write`，它们全部绑定到 `LocalBackend` [src/agentscope/workspace/_local_workspace.py:155-162]()。

### 工作区实体映射

下图将自然语言空间（例如技能 Markdown frontmatter 和提示文本）连接到代码实体空间和文件系统空间。

**工作区实体映射**
```mermaid
graph TD
    subgraph NaturalLanguageSpace
        NL1["SKILL.md (YAML Frontmatter)"]
        NL2["System Prompt Instructions"]
    end

    subgraph CodeEntitySpace
        CE1["LocalWorkspace"]
        CE2["MCPClient"]
        CE3["Skill"]
        CE4["offload_context()"]
        CE5["LocalBackend"]
    end

    subgraph FilesystemSpace
        FS1["/data/"]
        FS2["/sessions/{id}/context.jsonl"]
        FS3["/skills/{partition}/"]
        FS4[".mcp"]
    end

    NL1 -->|"Parsed by"| CE3
    CE3 -->|"Stored in"| FS3
    CE1 -->|"manages"| CE2
    CE1 -->|"manages"| CE3
    CE1 -->|"uses"| CE5
    CE2 -->|"persisted in"| FS4
    CE4 -->|"writes JSONL"| FS2
    CE4 -->|"extracts Base64 to"| FS1
    NL2 -->|"injected by"| CE1
```

来源：[src/agentscope/workspace/_local_workspace.py:65-162]()，[src/agentscope/workspace/_base.py:50-60]()

## 技能索引与管理

`LocalWorkspace` 使用由 `_SkillsFile` 建模的 `.skills` 索引文件跟踪已安装技能的状态 [src/agentscope/workspace/_local_workspace.py:38-45]()。它记录每个技能 `SKILL.md` 内容的 SHA-256 哈希 [src/agentscope/workspace/_local_workspace.py:29-36]() 以及目录的修改时间（`mtime`）[src/agentscope/workspace/_local_workspace.py:40-42]()，以支持初始化期间的快速变更检测。技能按智能体分区存储在 `skills/` 下，以防止智能体之间的编辑干扰 [src/agentscope/workspace/_base.py:50-55]()。

`_sanitize_dir_name` 函数 [src/agentscope/workspace/_local_workspace.py:47-62]() 确保来自 `SKILL.md` frontmatter 的技能名称被转换为安全的目录名，允许 ASCII 字母、数字、CJK 统一表意文字、连字符和下划线，并将其他字符替换为 `_`。这避免了文件系统路径中无效字符带来的问题 [src/agentscope/workspace/_local_workspace.py:47-62]()。

来源：[src/agentscope/workspace/_local_workspace.py:29-62]()，[src/agentscope/workspace/_base.py:50-55]()

## 系统提示指令与初始化

工作区通过 `self.instructions` 将指令注入智能体的系统提示，该属性格式化配置的 `workdir` 和后端类型 [src/agentscope/workspace/_local_workspace.py:121-125]()。这些指令为智能体提供有关文件系统使用、项目组织和工具调用的指南。默认指令由 `DEFAULT_WORKSPACE_INSTRUCTIONS` 定义 [src/agentscope/workspace/_local_workspace.py:15]()。

### 自然语言到代码实体的桥梁：指令与初始化

第二个架构桥梁展示了自然语言系统指令如何映射到跨代码实体的内部初始化流程。

**指令与初始化流程**
```mermaid
graph TD
    subgraph NaturalLanguageSpace
        NL_INST["DEFAULT_WORKSPACE_INSTRUCTIONS"]
        NL_PROMPT["Agent System Prompt"]
    end

    subgraph CodeEntitySpace
        CE_WS["WorkspaceBase"]
        CE_LW["LocalWorkspace"]
        CE_INIT["initialize()"]
        CE_MCP["_restore_mcp_specs()"]
    end

    subgraph FilesystemSpace
        FS_DIR["workdir root"]
        FS_MCP[".mcp file"]
    end

    NL_INST -->|"Formats workdir/backend"| CE_LW
    CE_LW -->|"Injected as"| NL_PROMPT
    CE_LW -->|"Extends"| CE_WS
    CE_LW -->|"Calls"| CE_INIT
    CE_INIT -->|"Creates"| FS_DIR
    CE_INIT -->|"Invokes"| CE_MCP
    CE_MCP -->|"Reads"| FS_MCP
```

**LocalWorkspace 初始化时序**
```mermaid
sequenceDiagram
    participant A as "Agent"
    participant LW as "LocalWorkspace"
    participant FS as "Filesystem"

    A->>LW: "initialize()"
    LW->>FS: "os.makedirs(workdir)"
    LW->>LW: "_restore_mcp_specs() from .mcp"
    LW->>LW: "_migrate_skill_layout()"
    LW->>LW: "_load_skills_file() for seed"
    LW->>LW: "Validate and hash skill_paths"
    LW->>LW: "Update .skills index"
    LW-->>A: "Ready"
```

来源：[src/agentscope/workspace/_local_workspace.py:15-15]()，[src/agentscope/workspace/_local_workspace.py:121-125]()，[src/agentscope/workspace/_local_workspace.py:164-190]()，[src/agentscope/workspace/_base.py:14-26]()

## 上下文卸载

`WorkspaceBase` 和 `LocalWorkspace` 处理消息历史的持久化，卸载大型对象和多模态负载 [src/agentscope/workspace/_base.py:5-10]()。

### 卸载流程
1.  **会话分区**：数据存储在 `sessions/{session_id}/` 下 [tests/workspace_local_test.py:198-201]()。
2.  **多模态提取**：如果消息包含带有 `Base64Source` 的 `DataBlock`，工作区会使用哈希生成唯一文件名，将二进制数据保存到 `data/` 目录，并将源转换为指向该文件的 `URLSource`。
3.  **JSONL 持久化**：修改后的消息追加到会话目录内的 `context.jsonl`。

来源：[src/agentscope/workspace/_base.py:5-10]()，[tests/workspace_local_test.py:198-201]()

---
