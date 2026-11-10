# 智能体配置

## 目的与范围

本页面记录 AgentScope 2.0 中 `Agent` 类的配置系统 [src/agentscope/agent/_agent.py:117-189]()。配置被组织为 `src/agentscope/agent/_config.py` 中定义的模块化 Pydantic 模型：`ContextConfig` 用于记忆管理和压缩，`ReActConfig` 用于推理-行动循环控制，`ModelConfig` 用于执行弹性，`InjectionConfig` 用于运行时状态感知，`InviteConfig` 用于跨团队智能体借用，以及 `SummarySchema` 用于结构化记忆摘要 [src/agentscope/agent/_config.py:1-249]()。

来源：[src/agentscope/agent/_agent.py:117-189]()、[src/agentscope/agent/_config.py:1-249]()

---

## 配置架构与初始化

`Agent` 类在 `Agent.__init__()` 中实例化时聚合这些配置模式 [src/agentscope/agent/_agent.py:120-190]()。这种模块化设计确保实例级隔离，使 `max_iters` 或 `trigger_ratio` 等参数不会泄漏到全局状态中 [tests/agent_basic_test.py:143-184]()。

标题："AgentConfigurationComponentMap"
```mermaid
graph TD
    Agent["Agent (src/agentscope/agent/_agent.py)"]
    
    subgraph "Configuration Entities (src/agentscope/agent/_config.py)"
        ContextConfig["ContextConfig"]
        ReActConfig["ReActConfig"]
        ModelConfig["ModelConfig"]
        InviteConfig["InviteConfig"]
        InjectionConfig["InjectionConfig"]
        SummarySchema["SummarySchema"]
    end

    Agent -->|"owns"| ContextConfig
    Agent -->|"owns"| ReActConfig
    Agent -->|"owns"| ModelConfig
    Agent -->|"owns"| InviteConfig
    Agent -->|"owns"| InjectionConfig
    ContextConfig -->|"uses_schema_from"| SummarySchema
```
来源：[src/agentscope/agent/_agent.py:120-190]()、[src/agentscope/agent/_config.py:1-249]()、[tests/agent_basic_test.py:143-184]()

---

## ContextConfig 与 SummarySchema

`ContextConfig` 管理上下文窗口阈值、压缩触发条件和回退机制 [src/agentscope/agent/_config.py:51-165]()。

### 参数

| 参数 | 类型 | 默认值 | 描述 |
|-----------|------|---------|-------------|
| `trigger_ratio` | `float` | `0.8` | 触发压缩的最大上下文长度 token 阈值比例（$0 < \text{trigger\_ratio} \le 0.9$）[src/agentscope/agent/_config.py:57-60]()。 |
| `reserve_ratio` | `float` | `0.1` | 压缩后要保留的 token 目标比例（$0 < \text{reserve\_ratio} < \text{trigger\_ratio}$）[src/agentscope/agent/_config.py:62-64]()。 |
| `context_buffer_ratio` | `float` | `0.2` | 位于 `trigger_ratio` 之前的缓冲区，用于警告智能体即将发生压缩 [src/agentscope/agent/_config.py:66-77]()。 |
| `compression_prompt` | `str` | `<system-hint>...` | 引导模型生成结构化续接摘要的提示词 [src/agentscope/agent/_config.py:82-108]()。 |
| `summary_template` | `str` | `<system-info>...` | 将结构化摘要渲染回智能体上下文的模板 [src/agentscope/agent/_config.py:119-132]()。 |
| `summary_schema` | `dict` | `SummarySchema` | 从 `SummarySchema` 派生的 JSON 模式，用于强制结构化输出 [src/agentscope/agent/_config.py:140-144]()。 |
| `tool_result_limit` | `int` | `50000` | 单个工具输出的 token 限制，以防止上下文突发膨胀 [src/agentscope/agent/_config.py:146-154]()。 |
| `compression_fallback_to_truncation` | `bool` | `True` | 若摘要生成失败则截断最旧上下文的后备行为 [src/agentscope/agent/_config.py:156-164]()。 |

来源：[src/agentscope/agent/_config.py:51-164]()

### SummarySchema 定义

`SummarySchema` 通过 Pydantic 强制进行结构化记忆浓缩 [src/agentscope/agent/_config.py:9-50]()。

| 字段 | 描述 |
|-------|-------------|
| `task_overview` | 用户的核心请求、约束条件和成功标准 [src/agentscope/agent/_config.py:12-17]()。 |
| `current_state` | 已完成的动作、修改的文件和产出的工件 [src/agentscope/agent/_config.py:18-24]()。 |
| `important_discoveries` | 技术约束、决策和已解决的错误 [src/agentscope/agent/_config.py:25-32]()。 |
| `next_steps` | 具体的剩余操作、阻碍因素和优先级 [src/agentscope/agent/_config.py:33-38]()。 |
| `context_to_preserve` | 用户偏好、领域细节和已做出的承诺 [src/agentscope/agent/_config.py:40-48]()。 |

来源：[src/agentscope/agent/_config.py:9-50]()、[tests/compress_context_test.py:108-160]()

---

## ReActConfig、ModelConfig、InjectionConfig 与 InviteConfig

### ReActConfig
控制 `Agent` 中推理-行动执行循环的参数 [src/agentscope/agent/_agent.py:117-190]()。
- `max_iters`：每次回复执行的最大推理-行动迭代次数（默认 `20`）。
- `parallel_tool_calls`：启用对单轮中发出的多个工具调用进行并发执行（默认 `True`）。
- `stop_on_reject`：若 `PermissionEngine` 拒绝了某个工具调用，则停止 ReAct 循环（默认 `False`）。
- `structured_output_grace_iters`：允许用于修正结构化模式格式错误的宽限轮次（默认 `2`）。

来源：[src/agentscope/agent/_config.py:167-190]()

### ModelConfig
定义用于模型调用弹性和错误恢复的执行参数 [src/agentscope/model/_model.py:68-73]()。
- `max_retries`：在对主模型 API 调用失败转移之前进行的重试次数（默认 `0`）。
- `fallback_model`：当主模型失败或耗尽重试时调用的备用 `ChatModelBase` 实例（默认 `None`）。

来源：[src/agentscope/agent/_config.py:192-204]()

### InjectionConfig
管理环境元数据（实际时间、活动任务列表、上下文 token 压力）如何注入到智能体上下文流中 [src/agentscope/agent/_agent.py:166-170]()。
- `inject_runtime_state`：启用时间和任务状态的自动注入（默认 `True`）。
- `timezone`：时间注入期间使用的参考时区（默认 `UTC`）。
- `context_buffer_ratio`：为保持向后兼容而保留，已被 `ContextConfig.context_buffer_ratio` 取代 [src/agentscope/agent/_agent.py:180-189]()。

来源：[src/agentscope/agent/_agent.py:166-189]()、[src/agentscope/agent/_config.py:206-226]()

### InviteConfig
控制智能体实例是否可以通过 `AgentInvite` 工具机制被其他团队发现和借用 [6.5]。
- `invitable`：布尔标志，指示在跨智能体共享池中的可见性（默认 `False`）。
- `invite_description`：向团队负责人描述该智能体具体能力的语义文本（默认 `""`）。

来源：[src/agentscope/agent/_config.py:228-249]()

---

## 实现与数据流

配置参数决定了 `Agent.reply_stream()` 及底层辅助函数内的运行时控制流 [src/agentscope/agent/_agent.py:117-190]()。

标题："ConfigurationDrivenDataFlow"
```mermaid
sequenceDiagram
    participant Agent as "Agent (src/agentscope/agent/_agent.py)"
    participant ContextConfig as "ContextConfig (src/agentscope/agent/_config.py)"
    participant ModelConfig as "ModelConfig (src/agentscope/agent/_config.py)"
    participant InjectionConfig as "InjectionConfig (src/agentscope/agent/_config.py)"
    participant ChatModelBase as "ChatModelBase (src/agentscope/model/_model.py)"

    Agent->>Agent: "reply_stream() starts"
    Agent->>InjectionConfig: "Check inject_runtime_state"
    alt "inject_runtime_state is True"
        Agent->>Agent: "_inject_runtime_state()"
        Agent->>InjectionConfig: "Get timezone"
        Agent->>Agent: "Inject HintBlock with current time/tasks"
    end

    Agent->>ContextConfig: "Check context length vs trigger_ratio"
    alt "Tokens > trigger_ratio"
        Agent->>ContextConfig: "Get compression_prompt & summary_schema"
        Agent->>ChatModelBase: "_call_api_with_structured_output()"
        Agent->>Agent: "Replace history with summary_template"
    end

    loop "ReAct Loop (up to ReActConfig.max_iters)"
        Agent->>ModelConfig: "Get max_retries"
        Agent->>ChatModelBase: "call_api()"
        alt "API Error"
            Agent->>ModelConfig: "Check fallback_model"
            Agent->>ChatModelBase: "call_api(fallback_model)"
        end
        Agent->>Agent: "Execute tools via Toolkit"
    end
```
来源：[src/agentscope/agent/_agent.py:117-190]()、[src/agentscope/agent/_config.py:51-164]()、[src/agentscope/agent/_config.py:167-249]()、[tests/agent_injection_test.py:141-156]()

### 验证逻辑

配置一致性在初始化期间通过 `self._validate_configs()` 进行验证 [src/agentscope/agent/_agent.py:190]()。例如，`ContextConfig` 验证 `reserve_ratio` 严格小于 `trigger_ratio`，以防止压缩窗口阈值发生重叠 [src/agentscope/agent/_config.py:62-64]()。不一致的比例设置会抛出 `ValueError` [tests/agent_basic_test.py:185-199]()。

来源：[src/agentscope/agent/_agent.py:117-190]()、[src/agentscope/agent/_config.py:51-165]()、[tests/agent_basic_test.py:185-199]()

---
