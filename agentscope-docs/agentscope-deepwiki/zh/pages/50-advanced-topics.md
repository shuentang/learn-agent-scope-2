# 高级主题

本页是面向高级用户的 AgentScope 2.0 高级功能与扩展机制的高层父级指南。主题涵盖多模态内容处理、人机协同（HITL）工作流、框架扩展点、CI/CD 流水线、长期记忆集成，以及终端/TUI 界面。

详细技术参考请参阅以下子页面：
- [多模态内容处理](#9.1) — 多模态 DataBlock（图像/音频/视频）、URLSource 与 Base64Source 的对比、媒体检索、流式 WAV 头部、提供商格式化、promote_tool_result_images。
- [人机协同（HITL）与外部执行](#9.2) — REQUIRE_USER_CONFIRM 事件、RequireExternalExecutionEvent、结果事件、CustomEvent、HintBlockEvent、中断/恢复模式，以及 ConfirmCard 流程。
- [扩展 AgentScope](#9.3) — 创建自定义工具、中间件、模型提供商、工作区后端、存储后端、Hub 提供商、通道；惰性导入与命名规则。
- [CI/CD 与开发工作流](#9.4) — GitHub Actions 工作流、pre-commit 钩子、约定式提交、issue/PR 模板、issue 分类脚本，以及 scripts/model_examples 提供商测试运行器。
- [长期记忆](#9.5) — 三种长期记忆中间件后端概览：Mem0、ReMe 和 AgenticMemory。链接到子页面。
- [终端控制台与 TUI 界面](#9.6) — launch_console()/ConsoleRenderer 与基于 Textual 的 TUI 包，以及 examples/tui 和 examples/console 演示。

---

## 9.1 多模态内容处理

AgentScope 通过嵌入在 `Msg` 中的统一内容块模型，全面支持多模态内容（图像、音频和视频）。框架自动管理内部表示（`DataBlock`）与各提供商特定 API 期望之间的格式转换。

### 内容块架构

消息使用专用块来容纳多样的内容类型，并借助 `URLSource` 和 `Base64Source` 处理媒体资源。

| 块类型 | 用途 | 源类型 | 提供商支持 |
|------------|---------|--------------|------------------|
| `TextBlock` | 纯文本内容 | 不适用 | 通用 |
| `DataBlock` | 媒体（图像、音频、视频） | `URLSource`、`Base64Source` | OpenAI、DashScope、Gemini、Anthropic |
| `ToolCallBlock`| 工具调用记录 | 不适用 | 所有提供商 |
| `ToolResultBlock`| 工具执行输出 | 不适用 | 所有提供商 |
| `ThinkingBlock` | 推理轨迹 | 不适用 | DeepSeek、DashScope、Gemini、Anthropic |

图：多模态消息处理流程
```mermaid
graph TB
    subgraph "MessageContentBlocks"
        Msg["Msg"]
        TextBlock["TextBlock"]
        DataBlock["DataBlock"]
        ToolCallBlock["ToolCallBlock"]
        ToolResultBlock["ToolResultBlock"]
        ThinkingBlock["ThinkingBlock"]
    end
    
    subgraph "SourceRepresentations"
        URLSource["URLSource"]
        Base64Source["Base64Source"]
    end
    
    subgraph "ProviderSpecificLogic"
        DashScope["DashScopeChatModel"]
        OpenAI["OpenAIChatModel"]
        Gemini["GeminiChatModel"]
        Anthropic["AnthropicChatModel"]
    end
    
    Msg --> TextBlock
    Msg --> DataBlock
    Msg --> ToolCallBlock
    Msg --> ToolResultBlock
    Msg --> ThinkingBlock
    
    DataBlock --> URLSource
    DataBlock --> Base64Source
    
    DashScope -.-> DashScopeChatModel
    OpenAI -.-> OpenAIChatModel
    Gemini -.-> GeminiChatModel
    Anthropic -.-> AnthropicChatModel
```
Sources: [src/agentscope/message/__init__.py](), [src/agentscope/message/_message.py:75-90](), [src/agentscope/tool/_response.py:96-104]()

详情请参阅[多模态内容处理](#9.1)。

---

## 9.2 人机协同（HITL）与外部执行

AgentScope 通过结构化事件类型和权限引擎，支持中断智能体的推理-行动循环，以便进行人工干预和外部授权。

### 中断与确认流程

当工具调用或操作需要确认时，`PermissionEngine` 会评估策略并返回 `ASK` 决策，发出一个 `RequireUserConfirmEvent`。结果通过 `UserConfirmResultEvent` 或 `ExternalExecutionResultEvent` 传回。

图：人机协同执行流程
```mermaid
sequenceDiagram
    participant A as "Agent"
    participant PE as "PermissionEngine"
    participant E as "AgentEvent"
    participant UI as "ConfirmCard"

    A->>PE: "check_permissions(tool_input, context)"
    PE-->>A: "PermissionDecision(behavior=PermissionBehavior.ASK)"
    A->>E: "emit(RequireUserConfirmEvent)"
    E->>UI: "Render ConfirmCard"
    UI->>E: "emit(UserConfirmResultEvent)"
    E-->>A: "Resume reasoning-acting loop"
```
Sources: [src/agentscope/agent/_agent.py:55-58](), [src/agentscope/permission/_permission.py:101-102]()

详情请参阅[人机协同（HITL）与外部执行](#9.2)。

---

## 9.3 扩展 AgentScope

AgentScope 以模块化可扩展性为设计目标。自定义组件通过标准化的基类无缝集成，同时遵循严格的惰性加载规则。

### 扩展点概览

*   **自定义工具**：实现 `ToolBase`，或通过 `FunctionTool` 包装函数。
*   **自定义中间件**：继承 `MiddlewareBase`，挂接到执行点（`on_model_call`、`on_reply`、`on_acting`）。
*   **自定义模型**：实现 `CredentialBase`、`ChatModelBase` 和 `FormatterBase`。
*   **自定义工作区**：继承 `WorkspaceBase` 以实现沙箱化执行。
*   **存储、Hub 与通道**：扩展 `StorageBase`、`MCPHubBase`、`SkillHubBase` 或 `ChannelBase`。

### 惰性导入原则
任何未在核心 `pyproject.toml` 依赖中声明的依赖，**必须**在使用处惰性导入，以保持核心包轻量。这是 AgentScope 代码审查指南中的 [MUST] 要求 [src/.gemini/styleguide.md:10-11]()。

Sources: [pyproject.toml:21-50](), [src/agentscope/tool/_base.py:30](), [src/agentscope/tool/_adapters.py:36](), [src/agentscope/middleware/_base.py:30](), [src/agentscope/workspace/_base.py:30](), [src/.gemini/styleguide.md:10-11]()

详情请参阅[扩展 AgentScope](#9.3)。

---

## 9.4 CI/CD 与开发工作流

AgentScope 依靠 GitHub Actions、pre-commit 钩子和约定式提交（Conventional Commits），在跨多操作系统的测试矩阵中保持高代码质量。

### 开发标准
*   **Python 版本**：要求 Python 3.11+ [README.md:102]()。
*   **提交校验**：PR 标题和提交必须遵循 Conventional Commits 格式（`type(scope): description`），并由自动化工作流验证 [src/.gemini/styleguide.md:93-97]()。
*   **Pre-commit 钩子**：强制执行 lint、格式化和类型检查 [src/.gemini/styleguide.md:83-87]()。

Sources: [pyproject.toml:20](), [README.md:102](), [src/.gemini/styleguide.md:83-87](), [src/.gemini/styleguide.md:93-97]()

详情请参阅[CI/CD 与开发工作流](#9.4)。

---

## 9.5 长期记忆

AgentScope 通过集成到智能体执行生命周期中的可插拔中间件后端，支持跨会话的记忆保留。这些中间件通过 `src/agentscope/middleware/__init__.py` [src/agentscope/middleware/__init__.py:7-11]() 和 `src/agentscope/middleware/_longterm_memory/__init__.py` [src/agentscope/middleware/_longterm_memory/__init__.py:4-6]() 暴露。

### 9.5.1 Mem0 中间件
`Mem0Middleware` 与 Mem0 向量后端集成，用于语义记忆检索和存储，依赖 `mem0ai>=2.0.0` [pyproject.toml:150]()。它支持自定义构建路径、搜索/添加记忆工具、提示词以及回退逻辑。

### 9.5.2 ReMeMiddleware
`ReMeMiddleware` 提供基于文件的本地记忆，通过 `on_reply` 钩子捕获对话历史并注入提示，利用定义在 `src/agentscope/middleware/_longterm_memory/_reme/__init__.py` [src/agentscope/middleware/_longterm_memory/_reme/__init__.py:1-16]() 中的嵌入式应用包。它依赖 `reme-ai>=0.4.0.6` [pyproject.toml:152]()。

### 9.5.3 AgenticMemoryMiddleware
`AgenticMemoryMiddleware` 实现由智能体驱动的 Markdown 文件记忆，通过工具和工作区持久化（`MEMORY.md`）直接管理，支持主题 frontmatter 以及智能体驱动的读写操作。

图：长期记忆架构与代码实体
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        Mem0Concept["Mem0 Vector Memory"]
        ReMeConcept["ReMe File-Based Memory"]
        AgenticConcept["Agentic Markdown Memory"]
    end

    subgraph "CodeEntitySpace"
        MiddlewareBaseClass["MiddlewareBase"]
        Mem0CodeClass["Mem0Middleware"]
        ReMeCodeClass["ReMeMiddleware"]
        AgenticCodeClass["AgenticMemoryMiddleware"]
        MemoryPackage["src/agentscope/middleware/_longterm_memory/"]
    end

    Mem0Concept --> Mem0CodeClass
    ReMeConcept --> ReMeCodeClass
    AgenticConcept --> AgenticCodeClass

    Mem0CodeClass --> MiddlewareBaseClass
    ReMeCodeClass --> MiddlewareBaseClass
    AgenticCodeClass --> MiddlewareBaseClass

    Mem0CodeClass -.-> MemoryPackage
    ReMeCodeClass -.-> MemoryPackage
    AgenticCodeClass -.-> MemoryPackage
```
Sources: [src/agentscope/middleware/__init__.py:7-11](), [src/agentscope/middleware/_base.py:30](), [src/agentscope/middleware/_longterm_memory/__init__.py:4-6](), [src/agentscope/middleware/_longterm_memory/_reme/__init__.py:1-16](), [pyproject.toml:150](), [pyproject.toml:152]()

详情请参阅[长期记忆](#9.5)。

---

## 9.6 终端控制台与 TUI 界面

为了在不启动完整 Web UI 的情况下进行交互式本地开发和调试，AgentScope 提供了控制台工具和基于 Textual 的 TUI 包。

### 界面特性
*   **`launch_console()` 与 `ConsoleRenderer`**：在标准终端中驱动流式渲染、工具确认提示和详细程度设置 [src/agentscope/console/_renderer.py:78-120]()。
*   **信号中断**：优雅处理 `Ctrl+C`（`SIGINT`），发出用户中断事件。
*   **Textual TUI 包**：TUI 功能依赖 `textual>=8.2,<9` [pyproject.toml:118-119]()，并在 `examples/tui/` 和 `examples/console/` 中演示。

图：终端与控制台代码实体架构
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        ConsoleConcept["Interactive Terminal Console"]
        TUIConcept["Textual-based TUI Application"]
    end

    subgraph "CodeEntitySpace"
        ConsoleRendererClass["ConsoleRenderer"]
        LaunchConsoleFunc["launch_console()"]
        ConsoleModule["src/agentscope/console/"]
    end

    ConsoleConcept --> LaunchConsoleFunc
    ConsoleConcept --> ConsoleRendererClass
    LaunchConsoleFunc --> ConsoleModule
    ConsoleRendererClass --> ConsoleModule
    TUIConcept -.-> ConsoleModule
```
Sources: [src/agentscope/console/_renderer.py:78-120](), [pyproject.toml:118-119]()

详情请参阅[终端控制台与 TUI 界面](#9.6)。

---
