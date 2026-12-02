# 智能体与凭据管理 UI

本页介绍 AgentScope 2.0 Web UI 中负责管理智能体、会话和凭据的界面组件与逻辑。该子系统基于 schema 驱动的架构：由 FastAPI 后端上的 Pydantic 模型生成的 JSON Schema 主导前端表单生成、字段校验与动态模型配置。

---

## Schema 驱动架构与 Schema 获取

管理 UI 通过从后端动态获取 JSON Schema 来避免硬编码表单字段 [src/agentscope/app/_router/_agent.py:91-136]()，凭据 API 端点同理 [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:45-55]()。

- **`useAgentSchema`**：一个 React 钩子，通过 `GET /agent/schema/v2` 获取完整的 `AgentData` JSON Schema [src/agentscope/app/_router/_agent.py:91-136]()。
- **`_flatten_json_schema`**：一个在路由定义中调用的后端工具函数，它会内联 `$ref` 定义，使前端能够直接渲染所有属性，而无需解析嵌套引用 [src/agentscope/app/_router/_agent.py:126-136]()。

Sources: `src/agentscope/app/_router/_agent.py:91-136]`, `examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:45-55]()`

---

## 智能体管理 UI

智能体的创建与更新由 `AgentDialog` [examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:33-134]() 和 `EditAgentDialog` [examples/web_ui/frontend/src/components/dialog/EditAgentDialog.tsx:34-153]() 管理，二者作为 `AgentFormFields` 的包装层。

### 智能体配置数据流

```mermaid
sequenceDiagram
    participant "UI [AgentDialog]" as UI
    participant "Hook [useAgentSchema]" as Hook
    participant "API [/agent/schema/v2]" as API
    participant "Form [AgentFormFields]" as Form

    UI->>Hook: "useAgentSchema()"
    Hook->>API: "GET /agent/schema/v2"
    API-->>Hook: "AgentSchemaV2Response"
    Hook-->>UI: "schema"
    UI->>Form: "Render with schema + values"
    Note over Form: "User edits identity and chat_config"
    Form-->>UI: "onChange(section, key, value)"
    UI->>Agents: "create() / update()"
```
Sources: `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:33-134]`, `src/agentscope/app/_router/_agent.py:91-136]()`

### AgentDialog 与 EditAgentDialog
- **`AgentDialog`**：协调智能体的初始创建。它监听 `open` 状态，使用 `defaultAgentFormValues(schema)` 初始化表单值 [examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:42-50]()，并通过钩子提交载荷。
- **`EditAgentDialog`**：处理对现有智能体实例（`AgentView`）的部分更新。它将 schema 默认值与智能体当前的配置和身份属性合并 [examples/web_ui/frontend/src/components/dialog/EditAgentDialog.tsx:42-65]()。

Sources: `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:33-134]`, `examples/web_ui/frontend/src/components/dialog/EditAgentDialog.tsx:34-153]()`

---

## 凭据管理 UI

凭据对话框让用户通过管理钩子安全地存储和配置 API 密钥及提供方专属参数 [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:24-35]()。

### CreateCredentialDialog 与 EditCredentialDialog
- **`CreateCredentialDialog`**：从 API 端点获取所有可用的凭据 schema [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:45-55]()。用户通过 `Select` 选择提供方类型，并在 `SchemaForm` 中渲染匹配的字段 [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:97-130]()。
- **`EditCredentialDialog`**：为现有凭据预填值，同时显式忽略 `writeOnly` schema 属性（例如 `api_key`），以防止密钥泄漏到纯文本表单状态中或渲染出被覆盖的空值 [examples/web_ui/frontend/src/components/dialog/EditCredentialDialog.tsx:46-58]()。

Sources: `examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:34-152]`, `examples/web_ui/frontend/src/components/dialog/EditCredentialDialog.tsx:26-118]()`

---

## 表单引擎与专用输入控件

### SchemaForm 与 ModelParametersPopover
`SchemaForm` 将 JSON Schema 类型映射为原子 UI 控件（`Switch`、`Select`、数字/文本 `Input`）[examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:107-222]()。

- **`resolveType`**：工具函数，检查 schema 属性与 `anyOf` 变体，以确定实际生效的标量类型和枚举选项 [examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:68-81]()。
- **`extractDefaults`**：直接从模型卡片 schema 中解析默认参数值 [examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:84-92]()。
- **`ModelParametersPopover`**：为 LLM、TTS 和嵌入模型的参数调优渲染详细的弹出面板 [examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:1-223]()。

### 专用选择器
- **`LlmSelect`**：按提供方类型和凭据 ID 对可用语言模型分组，支持清除选择并提示快速创建凭据 [examples/web_ui/frontend/src/components/select/LlmSelect.tsx:42-182]()。
- **`EmbeddingSelect`**：为 RAG 知识库渲染嵌入模型选项，并发出包含提供方元数据和模型卡片的 `SelectedEmbedding` 对象 [examples/web_ui/frontend/src/components/select/EmbeddingSelect.tsx:21-67]()。
- **`RealtimeModelSelect`**：为实时语音模型提供下拉选择，并带配置与参数默认值 [examples/web_ui/frontend/src/components/select/RealtimeModelSelect.tsx:29-58]()。

Sources: `examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:40-223]`, `examples/web_ui/frontend/src/components/select/LlmSelect.tsx:42-183]`, `examples/web_ui/frontend/src/components/select/EmbeddingSelect.tsx:21-146]`, `examples/web_ui/frontend/src/components/select/RealtimeModelSelect.tsx:29-135]()`

---

## UI 到代码实体的映射

以下图表将 Web UI 组件映射到其底层的 React 模块、钩子、API schema 和工具函数，从而在自然语言空间与代码实体空间之间建立桥梁。

**UI 组件到前端实体映射**
```mermaid
graph TD
    UIAG["AgentDialog.tsx"] --> AF["AgentFormFields.tsx"]
    AF --> SF["SchemaForm.tsx"]
    UIED["EditAgentDialog.tsx"] --> AF
    UICC["CreateCredentialDialog.tsx"] --> SF
    UIEC["EditCredentialDialog.tsx"] --> SF
    UILS["LlmSelect.tsx"] --> CL["credentialLabel()"]
    UIES["EmbeddingSelect.tsx"] --> CL
    UIPP["ModelParametersPopover.tsx"] --> TC["ChatModelConfig"]
```
Sources: `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:1-134]`, `examples/web_ui/frontend/src/components/select/LlmSelect.tsx:1-183]`, `examples/web_ui/frontend/src/utils/common.ts:4-6]()`

**后端 Schema 到前端表单映射**
```mermaid
graph TD
    PYSchema["AgentData(BaseModel)"] --> GenSchema["_agent.py get_agent_schema_v2"]
    GenSchema --> Flatten["_flatten_json_schema"]
    Flatten --> APIWire["GET /agent/schema/v2"]
    APIWire --> Hook["useAgentSchema.ts"]
    Hook --> ReactUI["AgentDialog / AgentFormFields"]
```
Sources: `src/agentscope/app/_router/_agent.py:91-136]`, `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:25-50]()`

### 会话重命名与通用工具
- **`RenameSessionDialog`**：提供聚焦的模态对话框，用于更新会话显示名称，支持内联校验与键盘事件处理（`Enter` 键确认）[examples/web_ui/frontend/src/components/dialog/RenameSessionDialog.tsx:24-82]()。
- **`credentialLabel`**：工具函数，返回面向用户的凭据名称，或在缺失时回退到截断的 8 字符 ID 前缀 [examples/web_ui/frontend/src/utils/common.ts:4-6]()。
- **`get_model`**：后端工厂辅助函数，根据存储的 `ChatModelConfig` 和经由 `ResourceAccessService` 解析的凭据构造 `ChatModelBase` 实例 [src/agentscope/app/_service/_model.py:11-89]()。

Sources: `examples/web_ui/frontend/src/components/dialog/RenameSessionDialog.tsx:24-82]`, `examples/web_ui/frontend/src/utils/common.ts:4-6]`, `src/agentscope/app/_service/_model.py:11-89]()`

---
