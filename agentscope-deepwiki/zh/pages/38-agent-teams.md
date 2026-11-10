# 智能体团队

本页的目的与范围是记录 AgentScope 2.0 中的多智能体团队系统。这包括分层的领导者/工作者会话架构、团队工具实现（`TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay`、`TeamDelete`）[src/agentscope/app/_tool/__init__.py]()、`TeamRecord`、`TeamData` 和 `TeamMember` 存储模型 [src/agentscope/app/storage/_model/_team.py:10-124]()、工具包角色门控 [src/agentscope/app/_service/_toolkit.py:40-135]()、状态变更与事件通知、收件箱交接协议 [tests/service_inbox_handoff_test.py:31-176]()，以及通过 `SessionService` 进行的级联删除 [src/agentscope/app/_service/_session.py:98-140]()。

---

## 架构概览与领导者/工作者会话

多智能体团队系统将单智能体 ReAct 循环扩展为协作网络，其中**领导者智能体（Leader Agent）**可以动态生成、配置和协调**工作者智能体（Worker Agents）**。

- **领导者-工作者关系**：领导者智能体启动一个团队，并使用 `AgentCreate` 生成工作者 [src/agentscope/app/_tool/_agent_create.py:146-176]()。
- **智能体借用**：领导者可以通过 `AgentInvite` 将用户拥有的现有智能体“邀请”到团队中 [src/agentscope/app/_tool/_agent_invite.py:141-153]()。这通过在现有 `AgentRecord` 之上铸造一个新的、团队范围的 `SessionRecord` 来借用预先存在的智能体。
- **会话隔离**：每个工作者智能体都在自己的会话中运行，由会话服务跟踪，并由隔离的存储提供支持。
- **通信**：协调通过 `TeamSay` 进行，它利用消息总线推送消息并触发运行 [src/agentscope/app/_tool/_team_say.py:121-148]()。
- **工具包角色门控**：工具包装配（`get_toolkit`）会根据调用方解析出的 `team_role`（`"leader"` 或 `"worker"`）注入团队工具 [src/agentscope/app/_service/_toolkit.py:73-75]()。

| 实体 | 角色 | 来源属性 | 工具集 |
| :--- | :--- | :--- | :--- |
| **领导者（Leader）** | 编排者 | `user` | `TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay`、`TeamDelete` |
| **工作者（创建）** | 专家 | `team` | `TeamSay`（工作者角色） |
| **工作者（邀请）** | 专家 | `user` | `TeamSay`（工作者角色） |

### 图：团队创建与工具包装配

```mermaid
graph TD
    subgraph "Natural Language Space"
        NL_Leader["LeaderAgentDecidesToCreateATeam"]
    end

    subgraph "Code Entity Space"
        GT["get_toolkit"]
        TC["TeamCreate"]
        AC["AgentCreate"]
        AI["AgentInvite"]
        TS["TeamSay"]
        TD["TeamDelete"]
        ST["StorageBase"]
        TR["TeamRecord"]
        SR["SessionRecord"]
        AR["AgentRecord"]
        MB["MessageBus"]
        WM["WorkspaceManagerBase"]
        SCHED["SchedulerManager"]
        BTM["BackgroundTaskManager"]
        RAS["ResourceAccessService"]
        TK["Toolkit"]
    end

    NL_Leader --> GT
    GT -- "if_team_role_leader" --> TC
    GT -- "if_team_role_leader" --> AC
    GT -- "if_team_role_leader" --> AI
    GT -- "if_team_role_leader_or_worker" --> TS
    GT -- "if_team_role_leader" --> TD

    TC --> ST
    AC --> ST
    AC --> SR
    AC --> AR
    AI --> ST
    AI --> SR
    AI --> AR
    TS --> MB
    TD --> ST

    GT -- "uses" --> ST
    GT -- "uses" --> WM
    GT -- "uses" --> SCHED
    GT -- "uses" --> BTM
    GT -- "uses" --> MB
    GT -- "uses" --> RAS
    GT -- "returns" --> TK
```
来源：[src/agentscope/app/_service/_toolkit.py:40-135]()，[src/agentscope/app/_tool/_agent_create.py:146-176]()，[src/agentscope/app/_tool/_team_say.py:78-148]()，[src/agentscope/app/storage/_model/_team.py:100-124]()

---

## 团队数据模型与存储

团队由 `TeamRecord`、`TeamData` 和 `TeamMember` 模型表示 [src/agentscope/app/storage/_model/_team.py:10-124]()。

### 团队成员结构
`TeamMember` 模型维护带角色的显式成员名册 [src/agentscope/app/storage/_model/_team.py:10-53]()：
- **`role='created'`**：通过 `AgentCreate` 从 `SubAgentTemplate` 生成。团队解散时会完全删除。
- **`role='invited'`**：通过 `AgentInvite` 借用的用户拥有的智能体。仅清理团队范围的会话；底层 `AgentRecord` 会保留。

诸如 `_ensure_team_members` 和 `_resolve_team_leader` 之类的存储工具负责旧版 `member_ids` 的惰性迁移和运行时领导者解析 [src/agentscope/app/storage/_model/_team.py:74-122]()。

来源：[src/agentscope/app/storage/_model/_team.py:10-124]()

---

## 子智能体模板与权限合并

`SubAgentTemplate` 作为通过 `AgentCreate` 生成的工作者智能体的蓝图 [src/agentscope/app/_tool/_agent_create.py:45-65]()。

### 配置继承
当创建智能体时，`_merge_leader_permissions` 会将模板的配置与领导者的运行时 `PermissionContext` 合并 [src/agentscope/app/_tool/_agent_create.py:67-112]()：
- **`override_leader_mode`**：如果为 `False`，工作者继承领导者的 `PermissionMode` [src/agentscope/app/_tool/_agent_create.py:94-95]()。
- **`extend_leader_permission_rules`**：在模板规则之后追加领导者权限规则 [src/agentscope/app/_tool/_agent_create.py:104-110]()。
- **`extend_leader_working_directories`**：合并来自领导者上下文的工作目录 [src/agentscope/app/_tool/_agent_create.py:97-102]()。

来源：[src/agentscope/app/_tool/_agent_create.py:45-112]()

---

## 核心团队工具与基类

所有团队工具都继承自 `_TeamToolBase`，绑定请求作用域标识符（`user_id`、`session_id`、`agent_id`）和共享依赖（`storage`、`message_bus`、`workspace_manager`）。

- **`TeamCreate`**：初始化 `TeamRecord`，并将 `team_id` 标记到调用会话上 [tests/service_team_tools_test.py:178-214]()。
- **`AgentCreate`**：生成新的工作者智能体，创建 `SessionRecord`，并初始化其执行运行 [src/agentscope/app/_tool/_agent_create.py:146-176]()。
- **`AgentInvite`**：通过铸造团队范围的会话来借用现有的用户拥有的智能体 [src/agentscope/app/_tool/_agent_invite.py:141-153]()。
- **`TeamDelete`**：通过将清理级联委托给 `SessionService.delete_team` 来解散团队 [src/agentscope/app/_service/_session.py:98-140]()。
- **`TeamSay`**：向队友发送消息或向所有队友广播，并根据调用方是 `leader` 还是 `worker` 调整其描述 [src/agentscope/app/_tool/_team_say.py:78-120]()。

来源：[src/agentscope/app/_tool/_agent_create.py:146-176]()，[src/agentscope/app/_tool/_agent_invite.py:141-153]()，[src/agentscope/app/_tool/_team_say.py:78-120]()，[src/agentscope/app/_service/_session.py:98-140]()，[tests/service_team_tools_test.py:178-214]()

---

## 消息路由、收件箱交接与投递

会话间消息传递依赖于消息总线以及通过 `deliver_to_inbox` 管理的收件箱注入模式 [src/agentscope/app/_bus_ops.py:23-30]()，并通过 `register_inbox_consumer` 和 `has_pending_inbox_or_release` 进行协调 [tests/service_inbox_handoff_test.py:68-102]()。当工作者轮次结束或失败时，通知和提示会直接投递到目标收件箱。

### 图：消息路由与投递

```mermaid
graph TD
    subgraph "Natural Language Space"
        NL_Msg["WorkerReportsResultOrLeaderSendsInstruction"]
    end

    subgraph "Code Entity Space"
        TS["TeamSay"]
        MB["MessageBus"]
        DTI["deliver_to_inbox"]
        WAKE["enqueue_run_trigger"]
        HINT["HintBlock"]
        TEXT["TextBlock"]
        TC["ToolChunk"]
    end

    NL_Msg --> TS
    TS -- "resolves_recipients" --> DTI
    DTI -- "pushes" --> HINT
    DTI -- "pushes" --> WAKE
    TS -- "returns" --> TC
    TS -- "returns" --> TEXT
```
来源：[src/agentscope/app/_tool/_team_say.py:121-148]()，[src/agentscope/app/_bus_ops.py:23-30]()

---
