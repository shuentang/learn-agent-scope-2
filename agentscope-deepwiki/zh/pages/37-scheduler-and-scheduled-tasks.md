# 调度器与定时任务

## 目的与范围

本节记录 AgentScope 2.0 应用层中基于 cron 的调度子系统。调度器通过利用 `SchedulerManager` 和 `APScheduler`，支持长时间运行的自动化工作流——例如周期性报告生成、后台监控和定时告警。被触发的运行会在核心会话基础设施、工作区隔离策略和中间件流水线中执行。

来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:33-53]()

---

## 调度器架构与 SchedulerManager

定时任务的核心编排器是 `SchedulerManager`，它封装了一个内存中的 `APScheduler` `AsyncIOScheduler` 实例 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:33-90]()。

### 所有权与同步
- **计时器所有权**：由于 APScheduler 维护内存中的作业存储，多副本部署中应当**恰好有一个节点**启用调度器（`enabled=True`）[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:45-52]()。其他节点仍可通过存储创建、更新和删除调度计划，但它们不会触发这些计划 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:79-83]()。
- **事实来源**：存储充当最终的事实来源 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:50-51]()。持有计时器的节点会定期将活动作业与存储进行对账（`RECONCILE_INTERVAL_SECS = 60`）[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:55-57]()。
- **即时通知**：通过 API 路由或工具创建或修改调度计划时，会调用 `notify_changed(schedule_id)`，立即提示调度器持有者重新加载作业，而无需等待周期性对账过程 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:50-52]()，[src/agentscope/app/_router/_schedule.py:134-136]()。
- **异步上下文生命周期**：通过 `__aenter__` 和 `__aexit__` 管理，它们会启动/停止底层 `AsyncIOScheduler`、生命周期后台任务和周期性对账器 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:100-146]()。

来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:33-146]()，[src/agentscope/app/_router/_schedule.py:134-136]()

---

## 触发器执行流程与数据流

当定时触发器触发时，`SchedulerManager` 会执行一个通过 `_build_trigger()` 构建的无参数协程 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:151-164]()。触发器不会直接调用 `ChatService`，而是通过消息总线基础设施推送工作 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:37-43]()。

### 自然语言空间到代码实体空间：触发器执行

```mermaid
graph TD
    subgraph Natural_Language_Space
        UserIntent[""User intent for recurring task""] --> CronExpr[""Cron Expression & Timezone""]
    end

    subgraph APScheduler_Space
        CronExpr --> APScheduler[""AsyncIOScheduler""]
        APScheduler --> TriggerFire[""Job Trigger Event""]
    end

    subgraph SchedulerManager_Space
        TriggerFire --> BuildTrigger[""SchedulerManager._build_trigger()""]
        BuildTrigger --> CheckEnabled[""ScheduleData.enabled check""]
        CheckEnabled --> ResolveSession[""Session Resolution stateful vs fresh""]
    end

    subgraph Message_Bus_Space
        ResolveSession --> CreateHint[""Wrap Prompt in HintBlock scheduled-task""]
        CreateHint --> DeliverInbox[""deliver_to_inbox()""]
        DeliverInbox --> RedisBus[""RedisMessageBus""]
        RedisBus --> EnqueueWake[""MessageBus.enqueue_run_trigger kind='wake'""]
    end

    subgraph Chat_Service_Space
        EnqueueWake --> WakeupDisp[""WakeupDispatcher""]
        WakeupDisp --> ChatServiceRun[""ChatService.run()""]
        ChatServiceRun --> AgentLoop[""Agent ReAct Loop Execution""]
    end
```
来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:151-214]()，[tests/service_scheduler_test.py:113-192]()

---

## 持久化与 ScheduleRecord

调度计划以 `ScheduleRecord` 条目的形式持久化到存储后端，从而在进程重启后仍能保留 [src/agentscope/app/storage/_model/_schedule.py:108-117]()。

### 数据模型结构
- **标识符**：`id`（唯一的调度计划 UUID）、`user_id`（所有者）和 `agent_id`（要执行的智能体）[src/agentscope/app/_router/_schedule.py:108-113]()。
- **ScheduleData**：封装配置参数：
  - `name` 和 `description` [src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:28-33]()
  - `cron_expression` 和 `timezone`（根据 IANA 时区进行验证）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:35-43]()
  - `enabled`（布尔启用开关）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:45-49]()
  - `started_at` 和 `ended_at` 时间范围 [src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:51-61]()
  - `stateful`（如果为 `True`，则复用会话 `{record_id}_stateful`；如果为 `False`，则每次触发时创建全新会话）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:63-67]()
  - `permission_mode`（由于不存在用户，默认为 `PermissionMode.DONT_ASK`）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:69-76]()
  - `chat_model_config`（继承的模型凭据与参数设置）[src/agentscope/app/_router/_schedule.py:119-119]()
  - `source`（指示 `ScheduleSource.USER` 还是 `ScheduleSource.AGENT`）[src/agentscope/app/storage/_model/_schedule.py:13-22]()

来源：[src/agentscope/app/storage/_model/_schedule.py:1-117]()，[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:25-78]()，[src/agentscope/app/_router/_schedule.py:108-119]()

---

## 调度元工具

AgentScope 提供内置元工具，使智能体能够在运行时以编程方式检查和管理自己的定时任务 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]()。

| 工具名称 | 类名 | 描述 |
| :--- | :--- | :--- |
| `ScheduleCreate` | `ScheduleCreate` | 为智能体创建一个新的基于 cron 的周期性任务 [src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:79-89]() |
| `ScheduleList` | `ScheduleList` | 列出当前用户拥有的所有活动调度计划 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]() |
| `ScheduleDelete` | `ScheduleDelete` | 停止并删除现有调度计划，清理存储、会话和消息总线绑定 [src/agentscope/app/_manager/_scheduler/_tools/_schedule_delete.py:27-34]() |
| `ScheduleView` | `ScheduleView` | 检索调度计划的详细配置与执行元数据 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]() |

来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]()，[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:79-115]()，[src/agentscope/app/_manager/_scheduler/_tools/_schedule_delete.py:27-43]()

---

## 调度路由端点

FastAPI 应用通过 `/schedule` 前缀下的 `schedule_router` 暴露调度管理操作 [src/agentscope/app/_router/_schedule.py:31-35]()。

### 端点概览
- `GET /schedule/`：列出已认证用户拥有的所有调度计划 [src/agentscope/app/_router/_schedule.py:38-58]()。
- `POST /schedule/`：通过 `ResourceAccessService` 验证智能体可见性和凭据引用，构造 `ScheduleRecord`，验证 cron 表达式和时区，将其持久化到存储，并通知 `SchedulerManager` [src/agentscope/app/_router/_schedule.py:61-138]()。
- `PATCH /schedule/{schedule_id}`：部分更新调度属性，重新验证约束，并触发调度器对账 [src/agentscope/app/_router/_schedule.py:141-200]()。
- `DELETE /schedule/{schedule_id}`：从存储中移除该调度计划并停止其执行 [src/agentscope/app/_router/_schedule.py:203-207]()。

### 自然语言空间到代码实体空间：REST API 与验证流程

```mermaid
graph TD
    subgraph Natural_Language_Space
        UserRequest[""User API request to create/update schedule""] --> CronDesc[""Cron text & timezone configuration""]
    end

    subgraph Router_Endpoint_Space
        CronDesc --> ScheduleRouter[""schedule_router endpoint in _schedule.py""]
        ScheduleRouter --> ResolveAccess[""ResourceAccessService.resolve_agent()""]
        ResolveAccess --> ResolveCred[""ResourceAccessService.get_resource CREDENTIAL""]
    end

    subgraph Validation_And_Storage_Space
        ResolveCred --> BuildRecord[""Construct ScheduleRecord & ScheduleData""]
        BuildRecord --> ValidateSched[""SchedulerManager.validate_schedule()""]
        ValidateSched -- "Invalid raises 422" --> HttpError[""HTTPException 422 Unprocessable Content""]
        ValidateSched -- "Valid" --> StorageUpsert[""StorageBase.upsert_schedule()""]
        StorageUpsert --> NotifySched[""SchedulerManager.notify_changed()""]
    end
```
来源：[src/agentscope/app/_router/_schedule.py:31-207]()，[src/agentscope/app/storage/_model/_schedule.py:108-117]()，[tests/schedule_router_test.py:25-122]()

---
