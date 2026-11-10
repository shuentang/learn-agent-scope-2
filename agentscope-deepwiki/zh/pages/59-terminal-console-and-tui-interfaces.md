# 终端控制台与 TUI 界面

本页介绍 AgentScope 2.0 中的终端界面选项：基于行的终端控制台（`launch_console()` 和 `ConsoleRenderer`），以及基于 Textual 的丰富交互式文本用户界面（TUI）包（`src/agentscope/tui`）[src/agentscope/console/__init__.py:1-20](), [src/agentscope/tui/__init__.py:1-20]()。本页详细介绍它们的架构、流式事件模型、人机协同（HITL）确认流程、键盘驱动表单以及配套的演示应用（`examples/console` 和 `examples/tui`）[src/agentscope/console/_console.py:99-169](), [examples/tui/README.md:1-28]()。

Sources: [src/agentscope/console/__init__.py:1-20](), [src/agentscope/console/_console.py:99-169](), [src/agentscope/tui/__init__.py:1-20](), [src/agentscope/tui/_launcher.py:44-154]()

---

## 终端控制台界面

终端控制台界面提供了一个轻量级、基于行的环境，用于直接从终端与智能体交互。它专为智能体的快速原型设计、调试和测试而设计，无需完整 Web 服务或自定义 UI 开发的开销。

### 概览

控制台系统围绕 `agentscope.console` 包中定义的两个主要类展开：
1.  **`ConsoleRenderer`**：位于 `src/agentscope/console/_renderer.py` 的被动渲染器，使用 `rich` 库将 `AgentEvent` 流转换为人类可读的终端输出 [src/agentscope/console/_renderer.py:1-100]()。
2.  **`launch_console()`**：定义在 `src/agentscope/console/_console.py` 中的交互式聊天循环，负责管理用户输入、工具调用确认和中断处理 [src/agentscope/console/_console.py:99-169]()。

Sources: [src/agentscope/console/_console.py:99-169](), [src/agentscope/console/_renderer.py:1-100]()

---

### ConsoleRenderer 实现

`ConsoleRenderer` 充当 `Agent.reply_stream()` 方法的消费者。它按顺序处理事件，并处理流式工具调用的缓冲，以确保输出保持整洁易读 [src/agentscope/console/_renderer.py:78-158]()。

#### 详细级别
渲染器支持三个详细级别（定义为 `Verbosity = Literal["quiet", "default", "debug"]`），用于控制显示信息的详细程度 [src/agentscope/console/_renderer.py:40-42]()：

| 级别 | 描述 |
| :--- | :--- |
| `quiet` | 仅显示最终流式回复文本和错误 [src/agentscope/console/_renderer.py:133-133]()。 |
| `default` | 此外还显示思考、工具调用/结果、提示块、token 用量和人机协同通知 [src/agentscope/console/_renderer.py:134-135]()。 |
| `debug` | 此外还显示生命周期事件以及默认不可见的其他事件 [src/agentscope/console/_renderer.py:136-137]()。 |

#### 关键渲染逻辑
*   **流式增量**：`TextBlockDeltaEvent` 和 `ThinkingBlockDeltaEvent` 在到达时立即打印，以提供实时反馈 [src/agentscope/console/_renderer.py:163-170]()。
*   **缓冲的工具调用**：为防止并行执行期间交错输出，工具调用参数和结果会被缓冲，并仅在收到各自的 `EndEvent` 时作为完整块打印 [src/agentscope/console/_renderer.py:93-97]()。
*   **截断**：工具结果可以截断为特定行数（通过 `max_tool_result_lines`），以防止过长日志弄乱终端 [src/agentscope/console/_console.py:108-144]()。

Sources: [src/agentscope/console/_renderer.py:1-200](), [src/agentscope/console/_console.py:108-144]()

---

### 交互式控制台循环（`launch_console`）

`launch_console()` 函数为单个智能体或满足 `PipelineProtocol` 的流水线实现完整的 REPL（读取-求值-打印循环）[src/agentscope/console/_console.py:105-169]()。

#### 数据流与代码实体映射

标题：控制台交互与事件循环架构
```mermaid
graph TD
    UserTerminalInput["UserTerminalInput"] -- "Input Text" --> InputThread["asyncio_to_thread_input"]
    InputThread -- "UserMsg" --> AgentReply["Agent.reply_stream"]
    
    subgraph "ConsoleExecutionLoop_agentscope.console._console"
        AgentReply -- "AgentEvent Stream" --> Renderer["ConsoleRenderer.render"]
        Renderer -- "Rich Text" --> StdoutTerminal["StdoutTerminal"]
    end

    subgraph "HumanInTheLoop_agentscope.console._console"
        AgentReply -- "RequireUserConfirmEvent" --> ConfirmPrompt["_confirm"]
        ConfirmPrompt -- "y/n/a choice" --> UserConfirmResult["UserConfirmResultEvent"]
        UserConfirmResult -- "Resumption" --> AgentReply
    end

    subgraph "InterruptionHandling"
        SIGINT["Ctrl+C SIGINT"] --> TaskCancel["task.cancel"]
        TaskCancel --> InterruptEvent["UserInterruptEvent"]
    end
```
Sources: [src/agentscope/console/_console.py:18-97](), [src/agentscope/console/_console.py:99-169]()

#### 工具调用确认流程
当智能体尝试执行需要权限的工具时（触发 `RequireUserConfirmEvent`），控制台会通过 `_confirm()` 进入确认子循环 [src/agentscope/console/_console.py:74-102]()：
1.  **y（是）**：允许该特定工具调用一次 [src/agentscope/console/_console.py:83-98]()。
2.  **n（否）**：拒绝该工具调用 [src/agentscope/console/_console.py:83-98]()。
3.  **a（始终）**：接受该工具调用，并自动将 `suggested_rules` 注册到智能体的 `PermissionEngine` 中 [src/agentscope/console/_console.py:78-98]()。

#### 中断处理
控制台使用 `loop.add_signal_handler` 挂接 `signal.SIGINT`（Ctrl+C）[src/agentscope/console/_console.py:51-54]()。在回复期间触发时：
*   当前 `reply_stream` 任务通过 `task.cancel()` 取消 [src/agentscope/console/_console.py:50-53]()。
*   只要 `react_config.interruption_raise_cancelled_error` 为 false，智能体就会处理取消 [src/agentscope/console/_console.py:25-28]()。
*   如果在确认提示期间被中断，则会生成 `UserInterruptEvent` 以中止挂起的回复 [src/agentscope/console/_console.py:163-175]()。

Sources: [src/agentscope/console/_console.py:18-102](), [src/agentscope/console/_console.py:105-175](), [tests/console_test.py:40-88]()

---

## 基于 Textual 的 TUI 包（`src/agentscope/tui`）

AgentScope 在 `textual` 库之上提供了一个高级的全屏文本用户界面 [src/agentscope/tui/__init__.py:1-20]()。它支持实时 Markdown 渲染、可折叠的思考部分、交互式工具调用确认，以及用于外部执行（`AskUser`）的键盘优先表单引擎 [examples/tui/README.md:1-28]()。

### 架构与模块布局

TUI 包（`src/agentscope/tui`）被分解为多个模块化内部文件：
*   **`__init__.py`**：公开公共控件（`ChatUI`、`MessagesUI`）和启动器（`launch_tui`、`launch_realtime_ui`），并在缺少 `textual` 时抛出带有明确提示的 ImportError [src/agentscope/tui/__init__.py:1-20]()。
*   **`_launcher.py`**：实现独立应用（`_AgentScopeTUI`、`_RealtimeTUI`）以及 `launch_tui()` 等启动器，管理串行化的回复流式传输和事件消费者 [src/agentscope/tui/_launcher.py:44-189]()。
*   **`_chat.py`**：定义可组合的聊天组件，包括 `ChatUI`、`ComposerUI` 和 `HitlUI`（用于待处理工具交互的模态控件）[src/agentscope/tui/_chat.py:1-190]()。
*   **`_messages.py`**：提供只读历史容器 `MessagesUI` 以及块控件，这些控件能高效消费增量更新，而不会重新排序或重建未更改的块 [src/agentscope/tui/_messages.py:1-100]()。
*   **`_ask_user.py`**：实现 `AskUserUI`，这是一个键盘驱动的表单控件，用于渲染 `AskUser` 工具调用，支持单选、多选和 `Other` 文本输入 [src/agentscope/tui/_ask_user.py:45-132]()。

Sources: [src/agentscope/tui/__init__.py:1-20](), [src/agentscope/tui/_launcher.py:44-189](), [src/agentscope/tui/_chat.py:1-190](), [src/agentscope/tui/_ask_user.py:45-132]()

---

### 数据流与 TUI 执行模型

标题：TUI 事件处理与组件架构
```mermaid
graph TD
    UserTUIKeypress["UserTUIKeypress"] -- "ChatUI.Submitted" --> Launcher["launch_tui / _AgentScopeTUI"]
    Launcher -- "Agent.reply_stream" --> AgentEventStream["AgentEventStream"]
    
    subgraph "TUIEventProcessing_agentscope.tui._messages"
        AgentEventStream -- "Append Event" --> TargetMsg["Msg.append_event"]
        TargetMsg -- "update_message" --> MessagesUI["MessagesUI"]
        MessagesUI -- "Targeted Diff" --> BlockUIs["TextBlockUI / ThinkingUI / ToolGroupUI"]
    end

    subgraph "HumanInTheLoop_AskUser_agentscope.tui"
        AgentEventStream -- "RequireUserConfirmEvent" --> HitlUI["HitlUI"]
        HitlUI -- "UserConfirmResultEvent" --> Launcher
        AgentEventStream -- "AskUser tool call" --> AskUserUI["AskUserUI"]
        AskUserUI -- "ExternalExecutionResultEvent" --> Launcher
        Launcher -- "Resume reply_stream" --> AgentReply["Agent.reply_stream"]
    end

    subgraph "RealtimeTUI_agentscope.tui._launcher"
        RealtimeAgent["RealtimeAgent"] -- "Audio Stream" --> RealtimeTUI["_RealtimeTUI"]
        RealtimeTUI -- "Transcripts" --> MessagesUI
        Transport["TransportBase"] -- "Audio Input" --> RealtimeTUI
    end
```
Sources: [src/agentscope/tui/_launcher.py:44-189](), [tests/tui_test.py:74-90](), [examples/tui/README.md:1-161](), [src/agentscope/tui/_messages.py:1-100](), [src/agentscope/tui/_ask_user.py:45-132]()

#### 关键 TUI 组件与交互

*   **`ChatUI`**：`src/agentscope/tui/_chat.py` 中的主复合控件，结合用于显示历史的 `MessagesUI` 和用于用户输入的 `ComposerUI` [src/agentscope/tui/_chat.py:1-190]()。它会发出 `Submitted`、`Confirmed`、`ExternalExecutionSubmitted` 和 `InterruptRequested` 事件 [examples/tui/README.md:95-112]()。
*   **`MessagesUI`**：在 `src/agentscope/tui/_messages.py` 中负责渲染 `Msg` 对象列表。它通过比较消息 ID 和块 ID 来高效更新单个消息及其内容块，避免完全重新渲染 [src/agentscope/tui/_messages.py:1-100](), [tests/tui_test.py:111-144]()。
    *   **`TextBlockUI`**：渲染 `TextBlock` 内容，支持流式增量更新而无需重建控件 [src/agentscope/tui/_messages.py:107-140]()。
    *   **`ThinkingUI`**：在可折叠控件中显示 `ThinkingBlock` 内容，并显示已用时间 [src/agentscope/tui/_messages.py:145-183]()。
    *   **`ToolGroupUI`**：管理消息内 `ToolCallBlock` 和 `ToolResultBlock` 的显示，即使结果乱序到达也能确保正确排序 [src/agentscope/tui/_messages.py:68-69](), [tests/tui_test.py:177-201]()。
*   **`_AgentScopeTUI`**：`launch_tui()` 在 `src/agentscope/tui/_launcher.py` 中使用的应用类。它串行化对 `Agent.reply_stream()` 的调用，以防止对智能体上下文的并发修改 [src/agentscope/tui/_launcher.py:155-176]()。它还负责将 `AgentEvent` 流折叠为用于显示的 `Msg` 对象 [src/agentscope/tui/_launcher.py:93-135]()。
*   **`_RealtimeTUI`**：用于 `RealtimeAgent` 交互的专用启动器，处理连续音频流并显示转录文本 [src/agentscope/tui/_launcher.py:345-355]()。
*   **人机协同（HITL）**：当收到 `RequireUserConfirmEvent` 时，`HitlUI` 会替换输入组件，允许用户通过键盘导航批准或拒绝工具调用 [examples/tui/README.md:20-21]()。
*   **`AskUser` 工具**：`src/agentscope/tui/_ask_user.py` 中的 `AskUserUI` 控件为 `AskUser` 工具调用提供键盘驱动的表单，支持单选、多选和自由文本输入，并返回符合 Schema 的结构化元数据 [src/agentscope/tui/_ask_user.py:45-132](), [examples/tui/README.md:24-26]()。

Sources: [src/agentscope/tui/_launcher.py:44-189](), [src/agentscope/tui/_chat.py:1-190](), [src/agentscope/tui/_messages.py:1-100](), [src/agentscope/tui/_ask_user.py:45-132](), [tests/tui_test.py:111-144](), [tests/tui_test.py:177-201](), [examples/tui/README.md:1-161]()

---

## 演示应用（`examples/console` 和 `examples/tui`）

### 控制台演示（`examples/console`）
控制台演示展示了带工具使用和工作区集成的交互式智能体执行。它使用 `launch_console()` 启动一个 REPL [src/agentscope/console/_console.py:105-169]()。

运行控制台演示：
```bash
export DASHSCOPE_API_KEY=sk-...
python examples/console/main.py
```

Sources: [src/agentscope/console/_console.py:105-169]()

### TUI 演示（`examples/tui`）
TUI 演示（`examples/tui/main.py`）实例化一个智能体，配备 `LocalWorkspace`、`AskUser` 工具、技能和模型流式输出，然后启动 Textual 界面 [examples/tui/README.md:1-161](), [examples/tui/main.py:20-56]()。

TUI 演示中的控制方式：
*   `Enter`：发送当前消息（`Shift+Enter` 插入换行）[examples/tui/README.md:18]()
*   `Ctrl+C`：中断当前正在运行的回复 [examples/tui/README.md:19]()
*   `↑`/`↓` 和 `Enter`：在 HITL 提示或 `AskUser` 表单中导航并确认操作 [examples/tui/README.md:20-24]()
*   `/exit`：退出 TUI 会话 [examples/tui/README.md:27]()

Sources: [examples/tui/README.md:1-161](), [examples/tui/main.py:1-56]()

---
