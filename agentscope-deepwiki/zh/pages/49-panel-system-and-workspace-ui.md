# 面板系统与工作区 UI

AgentScope 2.0 的面板系统提供了模块化、可停靠的布局，用于监控和管理智能体及其工作区的内部状态 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:1-189]()。它通过可视化任务进度、生效中的权限，以及技能、MCP 服务器和知识库等可用资源，弥合了自主推理循环与人工监督之间的鸿沟 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:1-163]()。

Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:1-189](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:1-163]()

## PanelDock 布局系统

`PanelDock` 是一个布局引擎，负责将各种信息面板排列为可水平调整大小的列网格（`ResizablePanelGroup`），每列最多包含两个可垂直调整大小的行 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:126-189]()。它使用受控的布局状态（`PanelKey[][]`）来管理可见性与位置，自身不承载内部业务逻辑 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:43-63]()。

### 数据流与架构

该系统遵循纯展示模式：停靠容器本身与领域数据无关。`PanelDescriptor` 接口定义了外层框架（标题栏、标题、图标、操作）以及预先绑定的内容节点 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:23-41]()。

| 实体 | 作用 |
| :--- | :--- |
| `PanelKey` | 可停靠类型的枚举：`'plan'`、`'mcp'`、`'skill'`、`'permission'`、`'knowledge'`、`'team'` [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:16-16]() |
| `PanelDescriptor` | 面板的元数据与内容，包括自定义标题栏操作 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:23-41]() |
| `PanelDock` | 顶层布局组件，将二维的键数组映射为可调整大小的列与行 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189]() |
| `Panel` | 提供边框、标题栏和关闭按钮的可视包装层 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:99-123]() |

Title: "PanelDock 布局结构"
```mermaid
graph TD
    subgraph "OwnerContainer"
        layout_state["layout: PanelKey[][]"]
        panels_map["panels: Record<PanelKey, PanelDescriptor>"]
    end

    OwnerContainer --> PanelDock["PanelDock"]
    
    subgraph "PanelDockComponent"
        ResizablePanelGroup_H["ResizablePanelGroup"]
        ResizablePanelGroup_H --> Col_1["ResizablePanelColumn"]
        
        subgraph "Col_1"
            ResizablePanelGroup_V["ResizablePanelGroupVertical"]
            ResizablePanelGroup_V --> Row_1["PanelChrome"]
            ResizablePanelGroup_V --> Row_2["PanelChrome"]
        end
    end

    Row_1 --> Content_Component["TaskPanel_SkillPanel_McpPanel_PermissionPanel"]
```
Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:1-189]()

## 工作区管理面板

### TaskPanel（智能体进度）
`TaskPanel` 可视化智能体状态中的任务上下文，渲染任务及其当前状态（`completed`、`in_progress` 或 `pending`）和依赖关系映射 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:11-35]()。
- **省略折叠**：超出阈值的已完成任务会通过 `filterTasksWithEllipsis` 折叠在可展开的省略标记之后 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:46-70]()。
- **进度徽标**：在标题栏徽标中显示完成情况统计 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:107-115]()。

Sources: [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:1-163]()

### 技能与 MCP 面板
这些面板管理当前工作区内智能体可用的工具包。

- **SkillPanel**：列出已装备的技能（`Skill[]`），通过 `useSkills` 将本地工作区技能与用户的全局库关联，以显示图标、描述和作者 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:23-47]()。它提供文件夹上传能力与库安装对话框 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:167-176]()。
- **McpPanel**：管理模型上下文协议（MCP）服务器（`MCPClientStatus[]`）[examples/web_ui/frontend/src/components/panel/McpPanel.tsx:37-55]()。它为已连接的服务器提供健康状态指示、工具数量和可折叠的工具详情列表，并为不健康的服务器提供错误告警横幅 [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:113-176]()。

Sources: [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:1-192](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:1-286]()

## 知识库与文档摄入流水线

知识库面板管理工作区的 RAG 配置与文档索引，并借助 `useKnowledgeDocuments` 跟踪摄入状态 [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:16-54]()。

- **文档摄入**：`KnowledgeDocumentsPanel` 处理多阶段处理状态（`queued`、`uploading`、`pending`、`parsing`、`chunking`、`indexing`、`ready`、`error`），并根据文件大小和处理阶段动态计算进度 [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:36-150]()。
- **轮询与同步**：文档列表通过 `knowledgeBaseApi.listAllDocuments` 定期同步与刷新 [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:38-38]()。

Title: "自然语言空间到代码实体空间：资源集成"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserAction["UserUploadsDocumentOrSkill"]
    end

    subgraph "CodeEntitySpace"
        SkillApi["skillApi.remove() / skillApi.list()"]
        KnowledgeApi["knowledgeBaseApi.listAllDocuments()"]
        UseSkillsHook["useSkills.ts"]
        UseDocsHook["useKnowledgeDocuments.ts"]
    end

    UserAction --> SkillApi
    UserAction --> KnowledgeApi
    SkillApi --> UseSkillsHook
    KnowledgeApi --> UseDocsHook
```
Sources: [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:1-54](), [examples/web_ui/frontend/src/hooks/useSkills.ts:1-45](), [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:1-525]()

## 通道管理与资源安装对话框

UI 通过专用对话框和 Hub 浏览界面来辅助资源发现与安装。

### 资源发现与对话框
- **技能库集成**：`useSkills` 钩子为已安装的技能库提供数据层，支持删除与重新获取逻辑 [examples/web_ui/frontend/src/hooks/useSkills.ts:13-45]()。
- **MCP 管理**：MCP 服务器通过配置输入或库选择的方式，使用 `McpPanel` 与相关模态对话框添加 [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:13-14]()。

| 功能 | 实现 |
| :--- | :--- |
| **搜索过滤** | 对名称和描述字段进行本地字符串匹配 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:81-84]() |
| **删除确认** | `DeleteDialog` 触发 `onRemove` 回调，将资源从工作区中清除 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:178-189]() |
| **可折叠工具视图** | 使用 `Collapsible` 组件渲染工具签名，而不挤占面板空间 [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:131-144]() |

Title: "前端组件到后端实体映射"
```mermaid
graph LR
    subgraph "FrontendUI"
        SkillPanel_tsx["SkillPanel.tsx"]
        McpPanel_tsx["McpPanel.tsx"]
        DocPanel_tsx["KnowledgeDocumentsPanel.tsx"]
    end

    subgraph "APIHooks"
        useSkills_ts["useSkills.ts"]
        useDocs_ts["useKnowledgeDocuments.ts"]
    end

    subgraph "CodeEntitySpace"
        SkillView["SkillView"]
        MCPClientStatus["MCPClientStatus"]
        DocView["KnowledgeDocumentView"]
    end

    SkillPanel_tsx --> useSkills_ts
    useSkills_ts --> SkillView
    
    McpPanel_tsx --> McpPanelProps["McpPanelProps"]
    McpPanelProps --> MCPClientStatus

    DocPanel_tsx --> useDocs_ts
    useDocs_ts --> DocView
```
Sources: [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:1-192](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:1-286](), [examples/web_ui/frontend/src/hooks/useSkills.ts:1-45](), [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:1-54]()

---
