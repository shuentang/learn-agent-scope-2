# 聊天组件与工具渲染器

本页介绍 AgentScope 2.0 Web UI 中负责渲染智能体消息、输入编排流程、会话视口和工具执行详情的前端组件。该系统使用一套专用的渲染流水线，将结构化的 `Msg` 对象和 `AgentEvent` 流转换为可交互的 UI 元素。

Sources: [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:17-23](), [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:23-33]()

---

## 聊天视口、聊天内容与文本输入

主聊天界面围绕核心的布局与输入组件构建：`ChatViewport`、`ChatContent`、消息滚动器以及 `TextInput`。

### ChatViewport
`ChatViewport` 是单个会话的主要容器，承载模型选择器、权限模式选择器、消息流、工作区抽屉以及团队侧边栏 [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:160-176]()。它通过 `PanelDock` 管理面板停靠 [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:29]()，并将布局配置持久化到 `localStorage` [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:92-93]()。

Sources: [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:1-176]()

### 聊天内容与消息滚动器
`ChatContent` 负责编排消息列表、输入区域（`TextInput`）、差异查看器和加载指示器 [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:63-116]()。它使用滚动机制管理平滑的自动滚动，同时通过延迟阈值（`SPINNER_DELAY_MS`）避免快速加载过程中出现视觉闪烁 [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:36-159]()。`message-scroller` 组件负责处理溢出与自动滚动行为 [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:189-189]()。

Sources: [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:1-189]()

### TextInput 组件
`TextInput` 提供动态的 textarea 输入框，支持自动增长的高度界限、文件附件处理，以及根据阶段在发送和停止操作之间切换的控制按钮 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:138-184]()。它通过 `allowedInputTypes` 和 `fileProcessor` 回调支持文件附件 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:73-79]()。该组件还通过 `voiceState` 和 `onVoiceToggle` 属性集成实时语音功能 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:89-94]()。

Sources: [examples/web_ui/frontend/src/components/chat/TextInput.tsx:1-186]()

**聊天布局数据流**
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        SESS["SessionRecordAndMessages"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        VP["ChatViewport.tsx"]
        CC["ChatContent.tsx"]
        MS["message-scroller"]
        TI["TextInput.tsx"]
    end

    SESS --> VP
    VP --> CC
    CC --> MS
    CC --> TI
```
Sources: [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:160-176](), [examples/web_ui/frontend/src/components/chat/TextInput.tsx:138-154]()

---

## 消息气泡与工具调用分组

`ASMessageBubble` 组件将 `Msg` 对象转换为一系列可视块，包括 Markdown 文本、思考块、多模态数据和工具交互。

### 工具调用分组
为保持整洁的用户体验，消息预处理依赖 `groupToolCalls`，它将连续的 `tool_call` 块折叠进单个 `tool_call_group` 容器 [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-80]()。

- **配对逻辑**：由于结果可能乱序或并发到达（`[call_A, call_B, result_A, result_B]`），`groupToolCalls` 在第一遍遍历中按 `id` 匹配调用与结果 [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:81-99]()。
- **孤立结果**：缺少匹配调用的结果（例如来自被中断的会话）会以独立的合成分组呈现，以防数据丢失 [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:121-140]()。

Sources: [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-143]()

**消息内容到气泡的映射**
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        NL_TEXT["TextBlock"]
        NL_THINK["ThinkingBlock"]
        NL_DATA["DataBlock"]
        NL_TOOL["ToolCallBlockAndToolResultBlock"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        MB["ASMessageBubble.tsx"]
        GTC["groupToolCalls"]
        RTC["renderToolCall"]
        AIC["AudioInlineControl"]
    end

    MB --> GTC
    GTC --> NL_TEXT
    GTC --> NL_THINK
    GTC --> NL_DATA
    GTC --> NL_TOOL

    NL_TOOL --> RTC
    NL_DATA --> AIC
```
Sources: [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-220]()

---

## 人机协同卡片

当工具执行需要用户批准（`PermissionDecision` 为 `ASK`）时，界面会渲染专用的确认组件。

### ConfirmCard
`ConfirmCard` 呈现待处理的工具调用，包括参数预览和交互控件 [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:17-23]()。
- **键盘导航**：支持方向键（`ArrowUp`、`ArrowDown`）和 `Enter` 来选择并确认操作 [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:49-69]()。
- **规则建议**：如果存在 `suggested_rules`，用户可以在批准调用的同时持久化一条会话级规则 [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:25-28]()。

Sources: [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:17-74]()

### SubagentHitlCard
`SubagentHitlCard` 将团队成员（工作成员）会话发起的待处理 HITL 确认直接显示在领导者的视图中 [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:8-22]()。它将一个或多个 `ConfirmCard` 实例嵌套在一个标明发起请求的工作成员智能体的标题之下 [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:39-55]()。

Sources: [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:8-55]()

---

## 工具渲染器与共享工具

工具渲染器通过统一的渲染结构（`_shared.tsx` 中的 `ToolCallRow`）为不同工具类型实现专用布局 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:67-111]()。

### 内置渲染器

| 渲染器 | 工具名称 | 具体行为 | 源码引用 |
| :--- | :--- | :--- | :--- |
| `BashRenderer` | `bash` | 以等宽字体渲染 shell 命令，并附带 JSON 格式的输入/输出预览。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-24]() |
| `ReadRenderer` | `read` | 通过构建上下文 diff，从文件内容合成统一 diff，以确保行号栏保持一致。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-50]() |
| `WriteRenderer`| `write` | 使用 `DiffStats` 显示 `+N -M` 差异统计，并使用 `getResultDiff` 显示文件预览。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:157-178]() |
| `EditRenderer` | `edit` | 通过 `unidiff` 或后端元数据差异计算新旧字符串之间的行变更。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:157-178]() |
| `DefaultRenderer`| *任意* | 面向 MCP 和自定义工具的兜底渲染器，显示原始输入和输出文本。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-125]() |

Sources: [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:67-109]()

**工具渲染器分发流程**
```mermaid
graph LR
    subgraph NaturalLanguageSpace["Natural Language Space"]
        TC["ToolCallBlock"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        RTC["renderToolCall"]
        SR["SpecificRenderer"]
        DR["DefaultRenderer"]
        TR["ToolCallRow"]
    end

    TC --> RTC
    RTC -- "If tool has specific renderer" --> SR
    RTC -- "Otherwise" --> DR
    SR --> TR
    DR --> TR
```
Sources: [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:27-29](), [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:67-109]()

### 共享组件与工具
- **`ToolStateIcon`**：渲染一个图标，表示工具调用的状态（`success`、`error`、`interrupted`、`denied` 或 `running`）[examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:11-24]()。
- **`getResultText`**：将 `ToolResultBlock` 的输出展平为纯文本 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:30-37]()。
- **`toolLabelClass` / `toolArgClass`**：用于统一工具标签与主要参数样式的 CSS 类 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:46-55]()。
- **`parseInput` / `tryGetFilePath` / `tryGetFileName`**：用于解析工具调用输入 JSON，并从部分 JSON 流中安全提取文件路径或文件名的工具函数 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:118-152]()。
- **`countDiffStats` / `getResultDiff`**：用于统一 diff 文本中统计插入和删除数量，以及从工具结果元数据中提取 diff 的函数 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:157-177]()。

Sources: [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-184]()

---
