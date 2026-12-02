# 内置工具与技能

## 目的与范围

本页介绍 AgentScope 提供的内置工具、元工具、任务管理工具以及技能系统。内置工具是面向文件系统操作、shell 执行、用户交互和任务处理的原子函数，由 `BackendBase` 抽象 `[src/agentscope/tool/_builtin/_backend.py:138-147]()` 支撑，以支持本地执行、Docker 容器和 E2B 沙箱。技能系统使智能体能够从结构化文档和资源目录中动态发现并学习复杂流程，将原子工具能力与更高层次的执行策略衔接起来。

Sources: `[src/agentscope/tool/_toolkit.py:1-270]`, `[src/agentscope/tool/_builtin/_backend.py:138-147]()`

---

## 1. 内置文件系统与 Shell 工具

AgentScope 提供了一套稳健的内置工具，它们实现为 `ToolBase` 的子类，并通过 `Toolkit` 进行编排 `[src/agentscope/tool/_toolkit.py:66-86]()`。这些工具完全通过 `BackendBase` 抽象 `[src/agentscope/tool/_builtin/_backend.py:138-147]()` 与操作环境交互，从而确保本地执行（`LocalBackend`）、Docker（`DockerBackend`）和远程沙箱（`E2BBackend`）使用完全相同的代码路径 `[src/agentscope/tool/_builtin/_backend.py:22-32]()`。

| 工具类 | 用途 | 关键代码参考 |
| :--- | :--- | :--- |
| `Bash` | 执行 shell 命令 | `[src/agentscope/tool/_builtin/_bash.py:25-144]()` |
| `PowerShell` | 执行 PowerShell 命令 | `[src/agentscope/tool/__init__.py:12-12]()` |
| `Read` | 读取文件内容、图片和 PDF | `[src/agentscope/tool/_builtin/_read.py:82-172]()` |
| `Write` | 创建或覆盖文件 | `[src/agentscope/tool/_builtin/_write.py:26-101]()` |
| `Edit` | 定向字符串替换 | `[src/agentscope/tool/_builtin/_edit.py:25-122]()` |
| `Grep` | 搜索文件内容（`ripgrep`） | `[src/agentscope/tool/_builtin/_grep.py:39-179]()` |
| `Glob` | 通过模式匹配发现文件 | `[src/agentscope/tool/_builtin/_glob.py:45-124]()` |
| `AskUser` | 提示用户输入 / 澄清 | `[src/agentscope/tool/__init__.py:1-50]()` |

### 自然语言到代码实体的映射：工具架构

下图展示了自然语言表达的智能体意图如何映射到工具与后端执行子系统中的具体代码实体。

Title: "Tool Execution Architecture"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        AgentIntent["Agent Intent / Command"]
    end

    subgraph "CodeEntitySpace"
        ToolBaseClass["ToolBase"]
        BashTool["Bash"]
        ReadTool["Read"]
        WriteTool["Write"]
        EditTool["Edit"]
        GrepTool["Grep"]
        GlobTool["Glob"]
        BackendBaseClass["BackendBase"]
        LocalBackendClass["LocalBackend"]
    end

    AgentIntent --> ToolBaseClass
    ToolBaseClass --> BashTool
    ToolBaseClass --> ReadTool
    ToolBaseClass --> WriteTool
    ToolBaseClass --> EditTool
    ToolBaseClass --> GrepTool
    ToolBaseClass --> GlobTool
    
    BashTool --> BackendBaseClass
    ReadTool --> BackendBaseClass
    WriteTool --> BackendBaseClass
    EditTool --> BackendBaseClass
    GrepTool --> BackendBaseClass
    GlobTool --> BackendBaseClass
    
    BackendBaseClass --> LocalBackendClass
```
Sources: `[src/agentscope/tool/_builtin/_bash.py:25-144]()`, `[src/agentscope/tool/_builtin/_read.py:82-172]()`, `[src/agentscope/tool/_builtin/_backend.py:138-176]()`

### Shell 执行与安全（`Bash` 和 `PowerShell`）
`Bash` 工具以可配置的超时和工作目录（`cwd`）执行 shell 命令 `[src/agentscope/tool/_builtin/_bash.py:101-144]`, `[tests/builtin_bash_test.py:48-77]()`。它依赖 `BashCommandParser` `[src/agentscope/tool/_builtin/_bash_parser.py:7-7]()`，使用 `tree-sitter-bash` 对 shell 命令进行静态分析 `[src/agentscope/tool/_builtin/_bash_parser.py:18-19]()`。它会检测危险的节点类型，并将命令前缀与 `PermissionRule` 定义进行匹配 `[src/agentscope/tool/_builtin/_bash_parser.py:14-30]`，在遇到敏感模式时提出 `PermissionBehavior.ASK` 决策 `[src/agentscope/tool/_builtin/_bash.py:13-19]`, `[tests/builtin_bash_test.py:143-151]()`。`BashCommandParser` 的 `extract_command_prefixes` 方法 `[tests/permission_bash_parser_test.py:34-35]()` 对权限评估至关重要，它能在复合表达式（`&&`、`||`、`;`、`|`）中识别基础命令和参数 `[tests/permission_bash_parser_test.py:82-150]()`。

Sources: `[src/agentscope/tool/_builtin/_bash.py:25-144]()`, `[tests/builtin_bash_test.py:48-151]()`, `[src/agentscope/tool/_builtin/_backend.py:138-176]()`, `[src/agentscope/tool/_builtin/_bash_parser.py:7-30]()`, `[tests/permission_bash_parser_test.py:34-150]()`

### 文件访问、缓存与状态注入
诸如 `Read`、`Write` 和 `Edit` 之类的工具设置 `is_state_injected: bool = True` `[src/agentscope/tool/_builtin/_read.py:129-129]`, `[src/agentscope/tool/_builtin/_edit.py:85-85]`, `[src/agentscope/tool/_builtin/_write.py:63-63]`，从而获得对 `AgentState` 及其 `ToolContext` 的直接访问权 `[src/agentscope/state/_state.py:32-40]()`。

- **读取文件缓存**：`Read` 工具将文件内容缓存到 `ToolContext.read_file_cache` 中 `[src/agentscope/state/_state.py:39-40]()`，并由 `max_cache_files` 和 `max_cache_bytes` 控制 LRU 淘汰 `[src/agentscope/state/_state.py:35-38]()`。缓存有效性会根据文件修改时间（`mtime`）进行校验 `[src/agentscope/state/_state.py:56-83]()`。`Read` 工具还支持为文本文件指定行偏移量和行数限制 `[src/agentscope/tool/_builtin/_read.py:60-72]()`，以及为 PDF 文件指定页码范围 `[src/agentscope/tool/_builtin/_read.py:73-79]()`。如果模型支持该媒体类型，它可以将图片文件作为 `DataBlock` 对象返回 `[src/agentscope/tool/_builtin/_read.py:103-109]`, `[src/agentscope/tool/_builtin/_read.py:147-158]()`。
- **覆盖与编辑防护**：`Write` 和 `Edit` 工具强制要求，在修改之前必须先将已存在的文件读入缓存 `[src/agentscope/tool/_builtin/_edit.py:34-36]`, `[src/agentscope/tool/_builtin/_write.py:37-37]()`。`Edit` 工具执行精确的字符串替换，并可选启用 `replace_all` `[src/agentscope/tool/_builtin/_edit.py:69-77]()`。`Write` 和 `Edit` 都包含对“危险文件”和“危险目录”的检查 `[src/agentscope/tool/_builtin/_write.py:66-68]`, `[src/agentscope/tool/_builtin/_edit.py:89-91]()`，这些情况需要用户显式确认 `[src/agentscope/tool/_builtin/_write.py:133-140]`, `[src/agentscope/tool/_builtin/_edit.py:155-162]()`。
- **Glob 与 Grep**：`Glob` 通过 `head_limit` 和 `offset` 支持分页 `[src/agentscope/tool/_builtin/_glob.py:63-91]`, `[tests/builtin_glob_test.py:158-190]()`，而 `Grep` 则跨后端通过 `exec_shell` 调用 `ripgrep`，支持正则表达式、上下文行（`-A`、`-B`、`-C`）以及输出模式 `[src/agentscope/tool/_builtin/_grep.py:39-179]()`。`Grep` 还能正确处理以短横线开头的路径，避免将其误判为 `ripgrep` 选项 `[tests/builtin_grep_test.py:99-157]()`。

Sources: `[src/agentscope/tool/_toolkit.py:66-86]()`, `[src/agentscope/tool/_builtin/_backend.py:138-176]()`, `[src/agentscope/tool/_builtin/_read.py:82-172]()`, `[src/agentscope/tool/_builtin/_write.py:26-101]()`, `[src/agentscope/tool/_builtin/_edit.py:25-122]()`, `[src/agentscope/tool/_builtin/_grep.py:39-179]()`, `[src/agentscope/tool/_builtin/_glob.py:45-124]()`, `[tests/builtin_glob_test.py:158-190]()`, `[tests/builtin_grep_test.py:99-157]()`

---

## 2. 元工具（`ResetTools` 与 `SkillViewer`）

元工具允许智能体无需退出 ReAct 循环即可动态管理自身的执行环境、已装备的工具和技能。

- **`ResetTools`**：允许智能体自行管理已装备的工具分组 `[src/agentscope/tool/_builtin/_meta.py:21-23]()`。它会根据可用的工具分组动态构建输入 schema `[src/agentscope/tool/_builtin/_meta.py:60-77]()`，并在执行时更新 `AgentState.tool_context.activated_groups` `[src/agentscope/tool/_builtin/_meta.py:142-143]()`。
- **`SkillViewer`**：由 `Toolkit` 注册的元工具 `[src/agentscope/tool/_toolkit.py:165-169]()`，用于获取并渲染特定技能的完整指令和资源路径 `[src/agentscope/tool/_builtin/_skill.py:12-12]()`。

Sources: `[src/agentscope/tool/_toolkit.py:165-169]()`, `[src/agentscope/tool/_builtin/_skill.py:12-12]()`

---

## 3. 任务管理与调度工具

AgentScope 提供任务和调度管理工具，用于处理智能体团队和多轮工作流中的异步操作与后台执行。

- **任务工具（`TaskCreate`、`TaskList`、`TaskUpdate`、`TaskGet`）**：提供用于创建、查询和更新异步后台任务以及卸载工作负载的编程接口 `[src/agentscope/tool/__init__.py:27-32]()`。`TaskUpdate` `[src/agentscope/tool/_task/_update_task.py:54-133]()` 会强制实施状态转换（`pending` $\to$ `in_progress` $\to$ `completed` 或 `deleted`）以及针对 `AgentState.tasks_context` 的任务依赖映射 `[src/agentscope/tool/_task/_update_task.py:135-171]()`。
- **调度工具**：允许智能体建立和管理基于定时或 cron 的智能体触发器，其底层由服务层的调度基础设施支撑。

Sources: `[src/agentscope/tool/__init__.py:27-32]()`, `[src/agentscope/tool/_task/_update_task.py:54-171]()`

---

## 4. 智能体技能系统

技能系统在原子工具执行与更高层次的工作流之间架起桥梁。`Skill` 封装了元数据（`name`、`description`）和 markdown 指令，通常从包含 `SKILL.md` 文件的目录中加载 `[src/agentscope/tool/_toolkit.py:24-24]`, `[tests/toolkit_skill_test.py:48-58]()`。

### 自然语言到代码实体的映射：技能子系统

下图将自然语言能力映射到技能子系统中的具体代码实体和文件系统产物。

Title: "Skill Subsystem Code Mapping"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        AgentCapability["Agent Capability"]
    end

    subgraph "CodeEntitySpace"
        SkillDataclass["Skill"]
        LocalSkillLoader["LocalSkillLoader"]
        ToolkitClass["Toolkit"]
        SkillViewerTool["SkillViewer"]
    end

    subgraph "FilesystemSpace"
        SkillDirectory["Skill Directory"]
        SKILLmdFile["SKILL.md File"]
    end

    AgentCapability --> SkillDataclass
    SkillDataclass --> LocalSkillLoader
    LocalSkillLoader -->|"scans"| SkillDirectory
    SkillDirectory -->|"contains"| SKILLmdFile
    ToolkitClass -->|"uses"| LocalSkillLoader
    ToolkitClass -->|"registers"| SkillViewerTool
    SkillViewerTool -->|"reads"| SkillDataclass
```
Sources: `[src/agentscope/tool/_toolkit.py:88-170]`, `[src/agentscope/tool/_toolkit.py:165-170]`, `[src/agentscope/skill/_local_loader.py:1-20]()`

### 技能定义（`SKILL.md`）
技能使用 Markdown 文件编写，并通过 YAML frontmatter 进行元数据配置：

```markdown
---
name: data_cleaner
description: Cleans CSV files using pandas scripts in this directory.
---
# Data Cleaner Instructions
1. Use `Read` to check the CSV header.
2. Run `python clean.py` located in this skill directory.
```

`LocalSkillLoader` 解析 YAML frontmatter 以提取元数据，同时保留 markdown 正文，供 `SkillViewer` 检索 `[src/agentscope/skill/_local_loader.py:1-20]`, `[tests/skill_loader_test.py:24-36]()`。它能安全地处理 UTF-8 BOM 编码，以避免在 Windows 平台上出现 frontmatter 解析错误 `[tests/skill_loader_test.py:92-130]()`。

Sources: `[src/agentscope/skill/_local_loader.py:1-20]()`, `[tests/skill_loader_test.py:24-130]()`

### 技能发现与执行流程

`Toolkit` 聚合已加载的技能，并使用 `get_skill_instructions()` 将摘要注入智能体的系统提示词 `[src/agentscope/tool/_toolkit.py:51-63]`, `[src/agentscope/tool/_toolkit.py:236-258]()`。

Title: "Skill Discovery and Execution Sequence"
```mermaid
sequenceDiagram
    participant Agent as "AgentLLM"
    participant TK as "Toolkit"
    participant SV as "SkillViewer"
    participant SK as "SkillObject"

    Note over Agent, SK: "1. Discovery Phase"
    TK->>Agent: "SystemPrompt: Available Skills List"
    
    Note over Agent, SK: "2. Retrieval Phase"
    Agent->>TK: "call_tool('SkillViewer', skill='data_cleaner')"
    TK->>SV: "call(skill='data_cleaner', _agent_state=state)"
    SV->>SK: "Fetch markdown instructions"
    SK-->>Agent: "Full Instructions & Resource Paths"
    
    Note over Agent, SK: "3. Execution Phase"
    Agent->>Agent: "Execute workflow via Bash/Read/Write tools"
```
Sources: `[src/agentscope/tool/_toolkit.py:51-63]`, `[src/agentscope/tool/_toolkit.py:165-170]`, `[src/agentscope/tool/_builtin/_skill.py:12-12]()`

### 技能加载与管理
- **初始化**：`Toolkit` 接受 `skills_or_loaders`，它可以是路径字符串（由 `LocalSkillLoader` 自动包装）、`Skill` 实例或自定义加载器 `[src/agentscope/tool/_toolkit.py:90-97]()`。
- **过滤**：技能会依据 `activated_groups` 进行过滤，确保只有与已激活工具分组关联的技能才会暴露给智能体 `[src/agentscope/tool/_toolkit.py:246-251]`, `[src/agentscope/tool/_tool_group.py:29-29]()`。
- **提示词渲染**：Jinja2 模板（`skill_instruction_template`）将可用技能格式化到系统提示词中，指示模型通过 `SkillViewer` 查看详细流程，而不是将技能视为可直接执行的工具 `[src/agentscope/tool/_toolkit.py:51-63]()`。

Sources: `[src/agentscope/tool/_toolkit.py:51-170]`, `[src/agentscope/tool/_toolkit.py:236-258]`, `[src/agentscope/skill/_local_loader.py:1-20]()`

---
