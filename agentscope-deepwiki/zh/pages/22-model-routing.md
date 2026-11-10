# 模型路由

## 目的与范围

本页介绍 AgentScope 2.0 中的模型路由与解析架构。具体而言，它详细说明了 `ModelRouterMiddleware` 与 `ChatModelCandidate`，它们通过文本分类或结构化回退生成来实现按请求的动态模型选择 [src/agentscope/middleware/_model_router.py:23-158]()，以及应用层的模型工厂服务（`get_model` 与 `get_realtime_model`），这些服务根据持久化的用户凭据与配置记录构造并配置聊天模型与实时模型实例 [src/agentscope/app/_service/_model.py:11-145]()。

Sources: `src/agentscope/middleware/_model_router.py:23-158](), `src/agentscope/app/_service/_model.py:11-146`()

---

## 模型路由器架构与候选模型

模型路由子系统允许智能体通过分类器模型（`ClassifierModelBase`）或结构化输出聊天模型（`ChatModelBase`）分析用户输入文本，从而按请求动态切换其底层聊天模型 [src/agentscope/middleware/_model_router.py:37-43]()。

### `ChatModelCandidate`

`ChatModelCandidate` 是一个配置数据类，定义了一个具名候选模型以及选择该模型的标准 [src/agentscope/middleware/_model_router.py:23-36]()。

*   `name`（`str`）：分类器返回的稳定唯一标识符 [src/agentscope/middleware/_model_router.py:27-28]()。
*   `model`（`ChatModelBase`）：当该候选模型被选中时使用的具体聊天模型实例 [src/agentscope/middleware/_model_router.py:30-31]()。
*   `description`（`str`）：说明该候选模型何时适用的自然语言标准文本 [src/agentscope/middleware/_model_router.py:33-34]()。

### `ModelRouterMiddleware`

`ModelRouterMiddleware` 继承自 `MiddlewareBase`，并拦截智能体的 `on_reply` 钩子 [src/agentscope/middleware/_model_router.py:37-89]()。在初始化期间，它会校验候选名称是否唯一，使用这些标准描述编译一个 `ChoiceQuestion`，并为结构化回退生成准备 JSON 模式 [src/agentscope/middleware/_model_router.py:45-82]()。

Sources: `src/agentscope/middleware/_model_router.py:23-83](), `tests/middleware_model_router_test.py:26-28`()

---

## 路由执行流程与回退

当智能体处理一次回复时，`ModelRouterMiddleware.on_reply` 会执行一系列检查，以决定是保留现有的已路由模型、对新输入进行分类，还是回退到智能体的默认模型 [src/agentscope/middleware/_model_router.py:84-111]()。

### 图：模型路由执行流程（自然语言空间到代码实体空间）

```mermaid
graph TD
    AgentReply["Agent.reply_stream()"] --> RouterOnReply["ModelRouterMiddleware.on_reply()"]
    RouterOnReply --> CheckNew{"Is New Reply?"}
    CheckNew -- "No / Resuming" --> RetrieveRouted["agent.state.middle_context[key]"]
    CheckNew -- "Yes" --> EmitStart["Emit ReplyStartEvent"]
    EmitStart --> RouterMethod["ModelRouterMiddleware._route()"]
    RouterMethod --> CheckClassifier{"ClassifierModelBase?"}
    CheckClassifier -- "Yes" --> CallClassifier["ClassifierModelBase.__call__()"]
    CheckClassifier -- "No" --> CallStructured["ChatModelBase.generate_structured_output()"]
    CallClassifier --> CheckChoice{"Valid ChoiceAnswer?"}
    CallStructured --> CheckChoice
    CheckChoice -- "Yes" --> SetModel["agent.model = _models[name]"]
    CheckChoice -- "No / Error" --> FallbackModel["Keep original agent.model"]
    SetModel --> YieldEvents["Yield Reply Events"]
    FallbackModel --> YieldEvents
    RetrieveRouted --> YieldEvents
    YieldEvents --> RestoreModel["Restore original agent.model (finally block)"]
```

Sources: `src/agentscope/middleware/_model_router.py:84-150](), `tests/middleware_model_router_test.py:92-186`()

### 关键路由方法

*   `on_reply`：管理请求生命周期，在事件生成期间将 `agent.model` 切换为选中的候选模型，并在 `finally` 块中恢复原始模型 [src/agentscope/middleware/_model_router.py:84-110]()。
*   `_route`：使用专用的 `ClassifierModelBase` 或回退的结构化生成来评估最新的用户文本 [src/agentscope/middleware/_model_router.py:112-150]()。如果分类失败或返回未知的候选名称，会通过 `logger.warning` 记录一条警告，并保留智能体的主模型 [src/agentscope/middleware/_model_router.py:135-147]()。
*   `_latest_user_text`：从输入载荷中提取最近一条角色为 `"user"` 的消息的文本内容 [src/agentscope/middleware/_model_router.py:151-158]()。

Sources: `src/agentscope/middleware/_model_router.py:84-158`()

---

## 应用层模型服务

在应用层，聊天模型与实时模型通过 `get_model`、`get_realtime_model` 等工厂函数，根据持久化配置与已存储凭据动态构造 [src/agentscope/app/_service/_model.py:11-145]()。

### 图：应用层模型解析（自然语言空间到代码实体空间）

```mermaid
graph TD
    ApiRequest["API Request / Agent Session"] --> GetModelFunc["get_model(user_id, config, access)"]
    GetModelFunc --> ResolveCred["ResourceAccessService.resolve_credential()"]
    ResolveCred --> CredFactory["CredentialFactory.from_dict()"]
    CredFactory --> GetChatClass["credential.get_chat_model_classes()"]
    GetChatClass --> InitParams["model_cls.Parameters()"]
    InitParams --> InstantiateModel["model = model_cls(credential, model, parameters)"]
    InstantiateModel --> ListCards["model_cls.list_models()"]
    ListCards --> CheckCard{"Matching Model Card Found?"}
    CheckCard -- "Yes" --> OverrideProps["Override context_size and input_types"]
    CheckCard -- "No" --> KeepDefaults["Keep Class Defaults"]
    OverrideProps --> ReturnModel["Return ChatModelBase instance"]
    KeepDefaults --> ReturnModel
```

Sources: `src/agentscope/app/_service/_model.py:11-90](), `tests/service_model_test.py:51-121`()

### 模型工厂机制

*   **凭据解析**：`ResourceAccessService.resolve_credential` 为发起请求的用户（`user_id`）解析凭据记录，并遵循多租户共享规则 [src/agentscope/app/_service/_model.py:45-48]()。
*   **实例化**：`CredentialFactory.from_dict` 重建凭据实例，随后该实例通过 `get_chat_model_class()` 或 `get_realtime_model_classes()` 提供正确的模型类 [src/agentscope/app/_service/_model.py:50-61]()、[src/agentscope/app/_service/_model.py:117]()。
*   **模型卡片覆盖**：工厂会检查内置模型卡片（`model_cls.list_models()`），若发现匹配的卡片，则覆盖模型的 `context_size` 及其格式化器的 `input_types` [src/agentscope/app/_service/_model.py:77-87]()。

Sources: `src/agentscope/app/_service/_model.py:11-146](), `tests/service_model_test.py:51-176`()

---
