# 资源访问策略

本节旨在记录 AgentScope 2.0 中的**资源访问策略（Resource Access Policy）**系统，该系统提供了一种结构化机制，用于在多租户环境中实现跨所有者资源共享。虽然底层存储层（例如 `RedisStorage` [src/agentscope/app/storage/_redis_storage.py:53-55]() 或 `AsyncSQLAlchemyStorage` [src/agentscope/app/storage/_sql/_storage.py:90-91]()）默认严格按所有者隔离，但访问策略层允许应用为特定资源（如凭据、智能体和知识库）向外部用户（查看者）授予 `READ` 或 `EDIT` 权限。

来源：[src/agentscope/app/storage/_redis_storage.py:53-55]()，[src/agentscope/app/storage/_sql/_storage.py:90-91]()

---

## 核心抽象

系统建立在一组原语之上，这些原语在 `ResourceAccessPolicyBase` 及相关类中将身份管理与资源存储解耦 [src/agentscope/app/access/_policy.py:11-163]()。

### 资源原语
- **`ResourceKind`**：枚举，定义可共享实体的类型：`CREDENTIAL`、`AGENT` 和 `KNOWLEDGE_BASE` [src/agentscope/app/access/_policy.py:11-30]()。
- **`ResourcePermission`**：定义访问级别。`READ` 允许查看和运行时使用，而 `EDIT` 授予变更权（相当于共同所有权）[src/agentscope/app/access/_policy.py:32-50]()。
- **`ResourceRef`**：轻量级模型，使用 `(owner_id, resource_id)` 元组指向特定资源，并携带特定权限级别 [src/agentscope/app/access/_policy.py:51-77]()。

### 策略基类
`ResourceAccessPolicyBase` 是一个抽象类，应用必须实现它以定义共享逻辑。它本身不存储共享记录，而是充当服务层查询的判定源（oracle）[src/agentscope/app/access/_policy.py:79-88]()。

| 方法 | 描述 |
| :--- | :--- |
| `list_accessible` | 返回给定查看者和资源类型的 `ResourceRef` 对象列表 [src/agentscope/app/access/_policy.py:91-112]()。 |
| `can_edit` | 检查查看者是否具有变更权。默认实现检查查看者是否为所有者，或者是否拥有带 `EDIT` 权限的 `ResourceRef` [src/agentscope/app/access/_policy.py:114-150]()。 |

来源：[src/agentscope/app/access/_policy.py:11-150]()

---

## 系统集成与数据流

`ResourceAccessService` 充当**访问策略**与**存储层**（`StorageBase` [src/agentscope/app/storage/_base.py:29-30]()，由 `RedisStorage` [src/agentscope/app/storage/_redis_storage.py:53-55]() 和 `AsyncSQLAlchemyStorage` [src/agentscope/app/storage/_sql/_storage.py:90-91]() 实现）之间的编排器。它提供视图（views），这些视图是存储记录的查看者相对投影，并包含一个 `editable` 标志 [src/agentscope/app/_service/_access.py:32-44]()。

### 自然语言到代码实体的解析流程

标题：“自然语言到代码实体的解析流程”

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserRequest["\"Can I see Alice's Agent?\""]
    end

    subgraph "CodeEntitySpace"
        Router["agent_router"]
        RAS["ResourceAccessService"]
        Policy["ResourceAccessPolicyBase"]
        Storage["StorageBase"]
        
        Router -- "\"list_resource(viewer_id, kind)\"" --> RAS
        RAS -- "\"list_accessible(viewer_id, kind)\"" --> Policy
        RAS -- "\"get_agent(owner_id, agent_id)\"" --> Storage
        RAS -- "\"Returns AgentView with .editable\"" --> Router
    end

    UserRequest -.-> Router
```
来源：[src/agentscope/app/_service/_access.py:193-210]()，[tests/storage_redis_test.py:140-148]()

### 数据脱敏与安全
`ResourceAccessService` 的一项关键安全功能是凭据处理。当凭据以 `READ` 访问权限共享时：
1.  **API 视图**：`CredentialView` 会遮蔽敏感的 `data` 字段，仅保留 `type` 和 `name` 等元数据，以防止泄露到前端 [src/agentscope/app/_service/_access.py:47-61]()。
2.  **运行时解析**：`resolve_credential` 返回完整记录，但它旨在供构造模型时内部使用，而不是通过 REST 端点暴露 [src/agentscope/app/_service/_access.py:325-340]()。

来源：[src/agentscope/app/_service/_access.py:47-61]()，[src/agentscope/app/_service/_access.py:325-340]()

### 资源解析与共享逻辑流程

标题：“资源解析与共享逻辑流程”

```mermaid
flowchart TD
    subgraph "NaturalLanguageSpace"
        Prompt["\"Share my credential with team\""]
    end

    subgraph "CodeEntitySpace"
        Start["ResourceAccessService.list_resource"]
        GetOwn["StorageBase.list_own"]
        GetShared["ResourceAccessPolicyBase.list_accessible"]
        
        Start --> GetOwn
        Start --> GetShared
        
        GetOwn --> BuildViews1["Build Views editable=True"]
        GetShared --> ResolveRefs["Fetch Records from Storage"]
        
        ResolveRefs --> FilterTeam["Filter out AgentRecord.source == 'team'"]
        FilterTeam --> BuildViews2["Build Views editable=ref.permission == EDIT"]
        
        BuildViews1 --> Merge["Merge and Deduplicate"]
        BuildViews2 --> Merge
        Merge --> End["Return list[View]"]
    end

    Prompt -.-> Start
```
来源：[src/agentscope/app/_service/_access.py:211-255]()，[tests/storage_sql_test.py:214-220]()

---

## 默认行为与安全性

AgentScope 2.0 默认采用 **Deny-All（全部拒绝）** 姿态，以确保向后兼容性和安全性。

- **`DenyAllResourceAccessPolicy`**：策略的默认实现。对于所有 `list_accessible` 调用，它返回空列表 [src/agentscope/app/access/_policy.py:153-163]()，这也可在单元测试中验证 [tests/storage_redis_test.py:140-148]()。如果未提供其他策略，`create_app` 中默认使用此策略。
- **团队智能体隔离**：作为团队一部分创建的智能体（其中 `source == "team"`）在 `list_resource` 中会被明确排除在共享结果之外。这确保内部工作者智能体不会泄露到用户的主要智能体列表中 [src/agentscope/app/_service/_access.py:236-240]()。
- **知识库扁平化**：`KnowledgeBaseView` 使用名为 `_lift_data_payload` 的模型验证器，将 `KnowledgeBaseRecord` 中嵌套的 `data` 载荷扁平化为面向 API 使用者的顶层传输格式 [src/agentscope/app/_service/_access.py:155-182]()。这确保 `name`、`description` 和 `embedding_model_config` 可在 JSON 响应根级别访问 [src/agentscope/app/_service/_access.py:81-153]()。

来源：[src/agentscope/app/access/_policy.py:153-163]()，[src/agentscope/app/_service/_access.py:155-182]()，[src/agentscope/app/_service/_access.py:236-240]()，[tests/storage_redis_test.py:140-148]()

---

## 多租户共享集成

资源访问策略在实现多租户共享方面发挥着关键作用，特别是对于 `AgentInvite` 等团队工具。

### `AgentInvite` 与资源访问
`AgentInvite` 允许领导者智能体将预先存在的、用户拥有的智能体借用至其团队中 [src/agentscope/app/_tool/_agent_invite.py:2-16]()。此过程依赖 `ResourceAccessService` 来确定当前用户可以邀请哪些智能体。

1.  **可邀请池**：当 `AgentInvite` 工具附加到领导者的工具包时（通过 `get_toolkit` [src/agentscope/app/_service/_toolkit.py:58-134]()），会调用 `ResourceAccessService.list_resource` 构建可邀请智能体的快照 [src/agentscope/app/_service/_toolkit.py:250-254]()。
2.  **策略执行**：`list_resource` 查询已配置的 `ResourceAccessPolicyBase`（例如测试中的 `_SharedAgentPolicy` [tests/service_team_tools_test.py:114-136]()），以识别当前用户可以访问和邀请的智能体。
3.  **智能体记录保留**：与使用 `AgentCreate` 创建的智能体（会随团队一起删除）不同，被邀请智能体的底层 `AgentRecord` 在团队解散后会保留，仅清理借用的会话 [src/agentscope/app/_tool/_agent_invite.py:12-16]()，[src/agentscope/app/storage/_model/_team.py:45-54]()。这反映在 `TeamMember.role` 中，其值可以是 `"created"` 或 `"invited"` [src/agentscope/app/storage/_model/_team.py:45-54]()。

### `AgentCreate` 与权限
`AgentCreate` 将新的工作者智能体生成到团队中 [src/agentscope/app/_tool/_agent_create.py:2-3]()。此新智能体的权限派生自 `SubAgentTemplate` [src/agentscope/app/_types.py:114-174]()。

- **权限上下文继承**：`_merge_leader_permissions` [src/agentscope/app/_tool/_agent_create.py:67-112]() 合并模板的 `PermissionContext` 与领导者的运行时 `PermissionContext`。这样可以灵活控制工作者的能力：
    - `override_leader_mode`：决定模板的权限模式是否覆盖领导者的权限模式 [src/agentscope/app/_tool/_agent_create.py:94-95]()。
    - `extend_leader_permission_rules`：将领导者的权限规则追加到模板规则之后 [src/agentscope/app/_tool/_agent_create.py:104-110]()。
    - `extend_leader_working_directories`：将领导者的工作目录合并到工作者的上下文中 [src/agentscope/app/_tool/_agent_create.py:97-102]()。

### 团队工具权限
所有团队工具（`TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay`、`TeamDelete`）都继承自 `_TeamToolBase` [src/agentscope/app/_tool/_team_tool_base.py:22-25]()。这些工具在 `check_permissions` 方法中会无条件允许自身 [src/agentscope/app/_tool/_team_tool_base.py:134-155]()。哪些团队工具可供智能体使用，实际由 `get_toolkit` 中的工具包装配阶段根据会话的团队角色（领导者与工作者）进行门控 [src/agentscope/app/_tool/__init__.py:13-32]()。

来源：[src/agentscope/app/_tool/_agent_invite.py:2-16]()，[src/agentscope/app/_tool/_agent_create.py:2-3]()，[src/agentscope/app/_tool/_agent_create.py:67-112]()，[src/agentscope/app/_tool/__init__.py:13-32]()，[src/agentscope/app/_tool/_team_tool_base.py:22-25]()，[src/agentscope/app/_tool/_team_tool_base.py:134-155]()，[src/agentscope/app/_service/_toolkit.py:58-134]()，[src/agentscope/app/_service/_toolkit.py:250-254]()，[src/agentscope/app/_types.py:114-174]()，[src/agentscope/app/storage/_model/_team.py:45-54]()，[tests/service_team_tools_test.py:114-136]()

---

## 验证模式

系统使用展示常见实现模式的测试套件进行验证：

1.  **共享策略**：演示为智能体和凭据的特定硬编码资源 ID 授予 `READ` 访问权限 [tests/storage_redis_test.py:140-148]()。
2.  **编辑策略**：演示授予 `EDIT` 访问权限，使查看者能够通过特定智能体的变更检查。
3.  **所有者检查**：验证基础策略保留所有者隔离行为，除非显式覆盖 [tests/storage_redis_test.py:140-148]()。

### 与存储后端集成
存储层（`RedisStorage` [src/agentscope/app/storage/_redis_storage.py:53-55]() 和 `AsyncSQLAlchemyStorage` [src/agentscope/app/storage/_sql/_storage.py:90-91]()）在数据库查询级别强制执行严格的所有者作用域（例如 `list_credentials(user_id)` [src/agentscope/app/storage/_base.py:68-78]()，`list_agents`、`list_knowledge_bases`）。`ResourceAccessService` 在 `ResourceAccessPolicyBase` 授予跨所有者引用时，通过编排多所有者获取来桥接多租户共享。

来源：[tests/storage_redis_test.py:140-148]()，[src/agentscope/app/access/_policy.py:79-112]()，[src/agentscope/app/storage/_base.py:68-78]()

---
