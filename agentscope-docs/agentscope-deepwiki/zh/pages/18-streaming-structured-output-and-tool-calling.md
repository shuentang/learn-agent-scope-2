# 流式、结构化输出与工具调用

本页详细说明 AgentScope 如何在流式与非流式执行模式下处理 LLM 响应。内容涵盖 `ChatResponse` 与 `ChatUsage` 数据结构、通过 Pydantic 模型生成结构化输出、工具选择模式（`tool_choice`）、JSON schema 扁平化，以及由 schema 引导的 JSON 参数修复。

---

## 流式执行与响应结构

AgentScope 实现了一套统一的流式架构，围绕 `ChatModelBase` 内的累加器模式构建。各提供方的实现会解析增量 API 流块，并更新一个累积的 `ChatResponse` 对象。

### 累加器模式与 `ChatResponse`
在流式执行期间，传入的块通过专门的变更方法累积到单个 `ChatResponse` 实例中：
- `append_text`：将文本增量累积到 `TextBlock` 中 [src/agentscope/model/_model_response.py:68-83]()。
- `append_thinking`：将推理增量以及提供方特定的额外属性（例如 Anthropic 签名）累积到 `ThinkingBlock` 中 [src/agentscope/model/_model_response.py:84-121]()。
- `append_tool_call`：将增量的 JSON 参数字符串累积到 `ToolCallBlock` 中 [src/agentscope/model/_model_response.py:123-164]()。
- `append_data_block`：将原始媒体字节累积到 base64 编码的 `DataBlock` 中 [src/agentscope/model/_model_response.py:166-190]()。

标题："Streaming Accumulator Flow"
```mermaid
graph TD
    APIStream["APIEventStream"] --> ParseChunk["_parse_stream_response"]
    ParseChunk --> UpdateAccumulator["UpdateContentBlocks"]
    UpdateAccumulator --> CheckLast["IsLastFlagCheck"]
    CheckLast --> YieldResponse["YieldChatResponse"]
    
    subgraph ChatResponseStructure ["ChatResponseStructure"]
        Content["content:List"]
        IsLast["is_last:bool"]
        Usage["usage:ChatUsage"]
        Reason["finished_reason:FinishedReason"]
    end
    
    YieldResponse --> ChatResponseStructure
    UpdateAccumulator -.->|"append_text"| Content
    UpdateAccumulator -.->|"append_thinking"| Content
    UpdateAccumulator -.->|"append_tool_call"| Content
    UpdateAccumulator -.->|"append_data_block"| Content
```
来源：[src/agentscope/model/_base.py:182-198]()、[src/agentscope/model/_model_response.py:32-190]()

### 响应与用量类
- **`ChatResponse`**：一个继承自 `DictMixin` 的 dataclass，封装响应内容块、`is_last` 标志、执行用量以及 `FinishedReason` [src/agentscope/model/_model_response.py:32-67]()。
- **`FinishedReason`**：定义完成状态（`COMPLETED` 与 `INTERRUPTED`）的枚举 [src/agentscope/model/_model_response.py:21-29]()。
- **`ChatUsage`**：跟踪消耗指标，包括输入 token、输出 token、执行时间以及缓存统计信息 [src/agentscope/model/_model_usage.py:19-30]()。

来源：[src/agentscope/model/_model_response.py:32-67]()、[src/agentscope/model/_model_usage.py:19-30]()、[src/agentscope/model/_model_response.py:21-29]()

---

## 使用 Pydantic 模型实现结构化输出

AgentScope 通过在智能体调用处接受 Pydantic `BaseModel` 类来支持结构化输出。

### Schema 注册与状态
结构化生成需求记录在 `ReplyContext` 中，它存储目标 Pydantic 模型或原始 JSON schema 字典 [src/agentscope/state/_state.py:182-196]()。当传入 Pydantic 类时，`_serialize_structured_schema` 会通过 `.model_json_schema()` 将其序列化 [src/agentscope/state/_state.py:197-203]()。

为确保跨 LLM 提供方的兼容性，schema 会经过净化处理：
- 剥离顶层与嵌套的 `title` 属性，以防止模型混淆。
- 在 PEP 563 下使用 `typing.get_type_hints` 动态解析字符串化的类型注解。
- 应用提供方特定的归一化处理（例如 Gemini 对 `$schema`、`additionalProperties` 的净化以及 `const` 转换）[src/agentscope/model/_gemini/_model.py:33-140]()。

来源：[src/agentscope/state/_state.py:182-203]()、[src/agentscope/model/_base.py:37-71]()、[src/agentscope/model/_gemini/_model.py:33-140]()

---

## 工具调用、ToolChoice 模式与 Schema 扁平化

### ToolChoice 模式
`tool_choice` 配置参数通过各提供方基础模块中定义的、经校验的字面量模式，控制模型如何选择工具（`auto`、`none`、`required` 或显式指定具名工具）[src/agentscope/model/_base.py:37-71]()。

### Schema 扁平化
工具参数定义中使用的复杂嵌套 Pydantic 结构会通过 `_flatten_json_schema()` 进行扁平化，以适配不支持任意嵌套层级的 LLM API [src/agentscope/_utils/_common.py:400-435]()。

来源：[src/agentscope/model/_base.py:37-71]()、[src/agentscope/_utils/_common.py:400-435]()

---

## JSON 参数修复（`_json_loads_with_repair`）

流式工具调用经常输出不完整的 JSON 载荷，或输出违反输入 schema 的参数类型（例如在需要整数的地方传入 `"42"`）。AgentScope 通过 `_json_loads_with_repair()` 解决此问题 [src/agentscope/_utils/_common.py:95-123]()。

### 修复工作流
1. **直接解析**：尝试标准 `json.loads()`。若存在 schema，则校验类型强制转换 [src/agentscope/_utils/_common.py:130-141]()。
2. **Schema 引导的修复**：使用 `json_repair.repair_json()`，配合 `stream_stable=True` 与提供的 `schema` 来纠正结构语法与不匹配的类型 [src/agentscope/_utils/_common.py:149-160]()。
3. **错误处理**：若修复失败或产生非法的 JSON 数字（`NaN`、`Infinity`），则抛出包含诊断提示的 `ToolJSONDecodeError` 异常，促使智能体在后续迭代中自我纠正 [src/agentscope/_utils/_common.py:172-202]()。

来源：[src/agentscope/_utils/_common.py:95-202]()、[tests/tool_argument_repair_test.py:61-143]()

---

## 代码实体映射

标题："Natural Language to Code Entity Space - Response Blocks"
```mermaid
graph TD
    subgraph NaturalLanguageSpace1 ["NaturalLanguageSpace"]
        UserPrompt["UserPrompt"]
        LLMThought["LLMReasoning"]
        LLMAnswer["LLMAnswer"]
    end

    subgraph CodeEntitySpace1 ["CodeEntitySpace"]
        MsgClass["agentscope.message.Msg"]
        ThinkingBlockClass["agentscope.message.ThinkingBlock"]
        TextBlockClass["agentscope.message.TextBlock"]
        ChatResponseClass["agentscope.model.ChatResponse"]
        ChatUsageClass["agentscope.model.ChatUsage"]
    end

    UserPrompt -.-> MsgClass
    LLMThought -.-> ThinkingBlockClass
    LLMAnswer -.-> TextBlockClass
    
    ThinkingBlockClass --> ChatResponseClass
    TextBlockClass --> ChatResponseClass
    ChatResponseClass --> ChatUsageClass
```
来源：[src/agentscope/model/_model_response.py:32-67]()、[src/agentscope/model/_model_usage.py:19-30]()

标题："Natural Language to Code Entity Space - Tool Execution and Repair"
```mermaid
graph TD
    subgraph NaturalLanguageSpace2 ["NaturalLanguageSpace"]
        ToolCall["ToolInvocationIntent"]
        MalformedJSON["IncompleteOrMalformedArgumentJSON"]
    end

    subgraph CodeEntitySpace2 ["CodeEntitySpace"]
        ToolCallBlockClass["agentscope.message.ToolCallBlock"]
        ChatResponseClass["agentscope.model.ChatResponse"]
        RepairFunc["agentscope._utils._common._json_loads_with_repair"]
        ErrorClass["agentscope.exception.ToolJSONDecodeError"]
    end

    ToolCall -.-> ToolCallBlockClass
    ToolCallBlockClass --> ChatResponseClass
    MalformedJSON -.-> RepairFunc
    RepairFunc -- "Failure" --> ErrorClass
```
来源：[src/agentscope/_utils/_common.py:95-202]()、[tests/tool_argument_repair_test.py:123-142]()

---
