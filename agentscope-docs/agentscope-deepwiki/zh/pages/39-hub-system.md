# Hub 系统

AgentScope 2.0 中的 Hub 系统提供了一种标准化机制，用于浏览、搜索外部资源——具体来说是 **模型上下文协议（MCP）** 服务器和**技能（Skills）**——并将其安装到用户资源库，随后安装到智能体工作区。它将各种上游注册表（例如 GitHub 和 ClawHub）抽象为供智能体服务使用的统一接口。

来源：[src/agentscope/app/_router/_hub.py:2-10]()

## 核心架构

系统建立在定义如何查询注册表以及如何下载资源的抽象基类层级之上。

### Hub 基础接口
所有 Hub 都继承自 `HubBase`，其为 UI 渲染提供元数据。
*   **`HubBase`**：定义于 `src/agentscope/app/hub/_base.py`，包含 `hub_id`、`display_name`、`description` 和 `icon_url` [src/agentscope/app/hub/_base.py:16-56]()。
*   **`MCPHubBase`**：定义于 `src/agentscope/app/hub/_mcp/_base.py`，它扩展了 `HubBase`，提供列出 MCP 卡片（`list_mcps`）和检索特定卡片（`get_mcp`）的方法 [src/agentscope/app/hub/_mcp/_base.py:1-69]()。
*   **`SkillHubBase`**：定义于 `src/agentscope/app/hub/_skill/_base.py`，它扩展了 `HubBase`，提供列出技能卡片（`list_skills`）、获取卡片详情（`get_skill`）和下载技能归档（`download`）的方法 [src/agentscope/app/hub/_skill/_base.py:1-125]()。

来源：[src/agentscope/app/hub/_base.py:16-56]()，[src/agentscope/app/hub/_mcp/_base.py:1-69]()，[src/agentscope/app/hub/_skill/_base.py:1-125]()

### 资源流转图
该图展示了资源如何从远程注册表进入活动的 AgentScope 工作区，将自然语言空间与代码实体连接起来。

```mermaid
graph TD
    GH["GitHubMCPRegistry"] --> GH_Hub["GitHubMCPHub"]
    CH["ClawHubSkillRegistry"] --> CH_Hub["ClawSkillHub"]
    
    GH_Hub -->|"render_mcp()"| MCP_Rec["MCPRecord"]
    CH_Hub -->|"download()"| Skill_Rec["SkillRecord"]
    
    MCP_Rec -->|"add_mcp()"| WS["LocalWorkspaceManager"]
    Skill_Rec -->|"add_skill()"| WS
    
    WS --> Tools["ActivatedToolsAndMCPs"]
```
标题：从注册表到工作区的数据流
来源：[src/agentscope/app/hub/_mcp/_github_hub.py:101-108]()，[src/agentscope/app/hub/_skill/_claw_hub.py:75-84]()，[src/agentscope/app/_router/_hub.py:134-203]()

## Hub 实现

### GitHubMCPHub
`GitHubMCPHub`（`src/agentscope/app/hub/_mcp/_github_hub.py`）充当 GitHub 托管的 MCP 注册表（`api.mcp.github.com`）的客户端。它处理环境变量占位符和运行时提示的映射 [src/agentscope/app/hub/_mcp/_github_hub.py:101-121]()。
*   **运行时提示**：注册表使用 `runtime_hint` 字段。`GitHubMCPHub` 将这些字段映射为本地执行命令，例如 `npx`（带 `-y`）、`uvx`、`uv`（带 `tool run`）或 `docker`（带 `run -i --rm`）[src/agentscope/app/hub/_mcp/_github_hub.py:37-42]()。
*   **占位符替换**：注册表将密钥占位符写为 `{TOKEN}`。Hub 通过 `_substitute()` 将其重写为 `${TOKEN}`，以兼容服务层渲染器使用的 `string.Template` [src/agentscope/app/hub/_mcp/_github_hub.py:31-33]()，[src/agentscope/app/hub/_mcp/_github_hub.py:45-62]()。
*   **输入模式生成**：注册表变量定义（密钥、选项、默认值）通过 `_inputs_schema()` 转换为标准 JSON Schema，用于前端表单渲染 [src/agentscope/app/hub/_mcp/_github_hub.py:82-98]()。

来源：[src/agentscope/app/hub/_mcp/_github_hub.py:31-121]()

### ClawSkillHub
`ClawSkillHub`（`src/agentscope/app/hub/_skill/_claw_hub.py`）是 `clawhub.ai` 的客户端，通过轻量级异步客户端提供对大型智能体技能仓库的访问 [src/agentscope/app/hub/_skill/_claw_hub.py:75-97]()。
*   **分页**：支持用于浏览的基于游标的分页（`GET /api/v1/skills`），以及用于搜索查询的单页结果（`GET /api/v1/search`）[src/agentscope/app/hub/_skill/_claw_hub.py:14-17]()。
*   **归档下载**：使用 `httpx` 流式下载技能归档，默认块大小为 64 KiB（`DEFAULT_CHUNK_SIZE`）[src/agentscope/app/hub/_skill/_claw_hub.py:35-37]()，[src/agentscope/app/hub/_skill/_claw_hub.py:192-207]()。
*   **版本可读化**：通过 `_humanize_version` 自动将基于时间戳的版本（例如 `0.20260729.110214`）转换为可读的日期格式（`2026-07-29`）[src/agentscope/app/hub/_skill/_claw_hub.py:46-72]()。

来源：[src/agentscope/app/hub/_skill/_claw_hub.py:14-97]()

## 服务层与 API

Hub 系统通过 `src/agentscope/app/_router/_hub.py` 中的 `hub_router` 暴露，为 Web UI 提供浏览和安装资源的端点 [src/agentscope/app/_router/_hub.py:34-34]()。

### MCP 卡片渲染与安装
当用户安装 MCP 卡片时，`render_mcp` 工具（`src/agentscope/app/_service/_mcp_render.py`）会将 `MCPCard` 模板和用户提供的值转换为可连接的 `MCPClient` [src/agentscope/app/_service/_mcp_render.py:103-127]()。
*   **`render_mcp(card, values, name)`**：执行 JSON Schema 验证、填充占位符，并处理可选环境变量 [src/agentscope/app/_service/_mcp_render.py:103-127]()。
*   **占位符逻辑**：使用 `string.Template.safe_substitute`。如果用户 `values` 中缺少已声明的占位符，则会抛出 `MCPRenderError` [src/agentscope/app/_service/_mcp_render.py:12-18]()，[src/agentscope/app/_service/_mcp_render.py:153-158]()。
*   **可选环境变量省略**：如果可选环境变量占位符未填写，则该特定键会从 `env` 字典中省略，而不是导致安装失败 [src/agentscope/app/_service/_mcp_render.py:32-55]()。

来源：[src/agentscope/app/_service/_mcp_render.py:12-168]()

### API 端点
*   **`GET /hub/mcp` / `GET /hub/skill`**：列出系统中注册的可用 Hub 提供方 [src/agentscope/app/_router/_hub.py:92-97]()，[src/agentscope/app/_router/_hub.py:211-216]()。
*   **`GET /hub/mcp/{hub_id}/cards`**：在特定 Hub 内浏览 MCP 资源，支持可选搜索查询 `q` 和分页 `cursor` [src/agentscope/app/_router/_hub.py:100-112]()。
*   **`POST /hub/mcp/{hub_id}/cards/{card_id}/install`**：将 MCP 资源作为 `MCPRecord` 持久化到用户资源库中 [src/agentscope/app/_router/_hub.py:134-203]()。
*   **`POST /hub/skill/{hub_id}/cards/{card_id}/install`**：下载技能并将其作为 `SkillRecord` 持久化到用户资源库中 [src/agentscope/app/_router/_hub.py:252-303]()。

来源：[src/agentscope/app/_router/_hub.py:92-303]()

## 资源安装流程

安装流程将用户级 Web UI 交互连接到后端存储和工作区执行实体。

```mermaid
sequenceDiagram
    participant UI as "InstallMCPDialog"
    participant Hub as "hub_router"
    participant Render as "render_mcp"
    participant Storage as "RedisStorage"
    participant WS as "LocalWorkspaceManager"

    UI->>Hub: "install_mcp(hub_id, card_id, body)"
    Hub->>Render: "render_mcp(card, values)"
    Render-->>Hub: "MCPClient"
    Hub->>Storage: "upsert_mcp(user_id, record)"
    Storage-->>UI: "201 Created"
    
    Note over UI,WS: "Session Activation"
    UI->>WS: "add_mcp(mcp_client)"
    WS->>WS: "Spawn gateway / transport"
```
标题：安装时序
来源：[examples/web_ui/frontend/src/components/dialog/InstallMCPDialog.tsx:61-94]()，[src/agentscope/app/_service/_mcp_render.py:103-127]()，[src/agentscope/app/_router/_hub.py:134-203]()

## 实现细节

### ClawHub 卡片映射
`ClawSkillHub` 执行大量映射，以将上游数据规范化为 `SkillCard` 对象：
*   **作者/图标**：从 `owner` 或 `native.owner` 字段中提取 [tests/hub_claw_test.py:79-98]()。
*   **ID**：卡片 ID 以所有者为范围（例如 `runware/music`），以防止冲突 [tests/hub_claw_test.py:112-147]()。

来源：[tests/hub_claw_test.py:79-147]()

### 前端组件
*   **`InstallMCPDialog`**：从 `SchemaForm` 收集答案。编辑时，它仅向服务器发送已填写的字段，以避免用空白覆盖现有密钥 [examples/web_ui/frontend/src/components/dialog/InstallMCPDialog.tsx:44-94]()。
*   **`hub_router` 工具**：内部 `_pick_hub` 函数确保请求的 Hub ID 在尝试操作前存在，否则抛出 `404 NOT FOUND` [src/agentscope/app/_router/_hub.py:39-62]()。

来源：[examples/web_ui/frontend/src/components/dialog/InstallMCPDialog.tsx:44-94]()，[src/agentscope/app/_router/_hub.py:39-62]()

### 数据持久化
已安装的资源会流入由 `StorageBase` 实现管理的用户级资源库。
*   **`MCPRecord`**：存储渲染后的 `MCPClient` 配置以及源标识符，以跟踪来源和版本 [src/agentscope/app/storage/_model.py:176-189]()。
*   **`SkillRecord`**：存储技能名称、描述以及用户存储区域中已下载归档的本地路径 [src/agentscope/app/storage/_model.py:206-218]()。

来源：[src/agentscope/app/storage/_model.py:176-218]()

---
