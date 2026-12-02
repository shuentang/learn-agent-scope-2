# 分类器模型

## 目的与范围
`agentscope.classifier` 包为 AgentScope 2.0 提供了一个类型化、概率化的分类接口。与返回自由文本的标准聊天模型不同，分类器模型会针对一组具名的类型化问题来评估结构化输入（文本、JSON 状态或多模态图像块），并返回概率分布、置信度分数、期望值以及明确的拒答。本页详细介绍核心抽象（`ClassifierModelBase`）、与提供方无关的问题与响应类型、用量跟踪，以及具体的 `OpenAIClassifierModel` 与 `JevClassifierModel` 实现。

Sources: `src/agentscope/classifier/__init__.py:1-41`()

---

## 分类器基础架构
所有分类器模型都继承自抽象基类 `ClassifierModelBase`。它定义了通用的初始化流程以及用于模型执行的抽象 `__call__` 方法。

*   `ClassifierModelBase`：抽象基类，接收一个 `CredentialBase` 实例、一个模型名称字符串以及可选的提供方专属参数 `[src/agentscope/classifier/_base.py:13-38]()`。
*   `ClassifierModelBase.Parameters`：用于存放提供方专属配置选项的内部容器 `[src/agentscope/classifier/_base.py:16-17]()`。
*   `__call__`：异步抽象方法，接收输入状态（`str | dict`）、一组具名 `ClassifierQuestion` 对象的映射以及任意关键字参数，返回规范化的 `ClassifierResponse` `[src/agentscope/classifier/_base.py:39-59]()`。

### 分类器模型继承关系与核心接口
```mermaid
graph TD
    A["ClassifierModelBase"] --> B["OpenAIClassifierModel"]
    A --> C["JevClassifierModel"]
    A --> D["__init__(credential,model,parameters)"]
    A --> E["__call__(state,questions,**kwargs)"]
```
Sources: `src/agentscope/classifier/_base.py:13-60`(), `src/agentscope/classifier/_openai/_model.py:125-171`(), `src/agentscope/classifier/_jev/_model.py:70-123`()

---

## 问题类型与判定标准
该包使用 Pydantic 定义了与提供方无关的问题模式（schema）。每种问题类型都通过 `model_config = ConfigDict(extra="forbid")` 进行校验。

*   `BinaryCriteria`：二元问题中正向（`true`）与负向（`false`）结果的可选描述 `[src/agentscope/classifier/_question.py:8-18]()`。
*   `BinaryQuestion`：一个问题，评估结果为 0 到 1 之间的概率。包含可选的 `instructions` 与 `criteria` `[src/agentscope/classifier/_question.py:20-33]()`。
*   `ChoiceQuestion`：一个问题，从一组选项中选出某个具名备选项（`dict[str, str | None]`），最小长度强制为 1 `[src/agentscope/classifier/_question.py:35-48]()`。
*   `ScoreQuestion`：一个问题，使用从 0 分开始的有序评分标准列表（`list[str]`）给出期望分数 `[src/agentscope/classifier/_question.py:50-63]()`。
*   `ClassifierQuestion`：由 `BinaryQuestion`、`ChoiceQuestion` 和 `ScoreQuestion` 组成的可辨识 `TypeAlias` 联合类型 `[src/agentscope/classifier/_question.py:65-69]()`。

### 问题模式层级
```mermaid
graph TD
    Q["ClassifierQuestion"] --> B["BinaryQuestion"]
    Q --> C["ChoiceQuestion"]
    Q --> S["ScoreQuestion"]
    B --> BC["BinaryCriteria"]
```
Sources: `src/agentscope/classifier/_question.py:8-69`(), `tests/classifier_test.py:44-90`()

---

## 答案、响应与用量类型
分类器的输出会被规范化与提供方无关的响应和答案数据结构。

*   `BinaryAnswer`：包含 0 到 1 之间的 `probability` 浮点数，以及设置为 `"binary_answer"` 的 `type` 判别字段 `[src/agentscope/classifier/_response.py:13-22]()`。
*   `ChoiceAnswer`：包含所选备选项（`choice`）、提供方报告的 `confidence`，以及一个 `probabilities` 字典 `[src/agentscope/classifier/_response.py:26-41]()`。
*   `ScoreAnswer`：包含按概率加权的期望 `score`、`confidence`、以整数为键的评分标准 `legend`，以及各分数层级的 `probabilities` `[src/agentscope/classifier/_response.py:45-70]()`。
*   `RefusalAnswer`：表示对某个特定问题的拒答，且独立于其他答案，其 `type` 设置为 `"refusal_answer"` `[src/agentscope/classifier/_response.py:73-80]()`。
*   `ClassifierAnswer`：由 `BinaryAnswer | ChoiceAnswer | ScoreAnswer | RefusalAnswer` 组成的 `TypeAlias` 联合类型 `[src/agentscope/classifier/_response.py:82-85]()`。
*   `ClassifierResponse`：顶层容器，包含 `model` 标识符、将问题名称映射到 `ClassifierAnswer` 实例的 `content` 字典、可选的 `ClassifierUsage`、生成的 `id`、`created_at` 时间戳以及 `metadata` `[src/agentscope/classifier/_response.py:88-115]()`。
*   `ClassifierUsage`：跟踪实际执行耗时 `time`、可选的 `input_tokens` 以及可选的 `output_tokens` `[src/agentscope/classifier/_usage.py:1-25]()`。

Sources: `src/agentscope/classifier/_response.py:1-116`()

---

## OpenAI 分类器实现
`OpenAIClassifierModel` 将 OpenAI 的 Decisions API 集成到 AgentScope 中。它要求 `openai>=3.26.0` `[src/agentscope/classifier/_openai/_model.py:125-135]()`。

### SDK 转换与输入转换
*   `_to_sdk_question(name: str, question: ClassifierQuestion)`：将二元问题转换为谓词（predicate）、将选择题转换为选项、将评分题转换为评分层级 `[src/agentscope/classifier/_openai/_model.py:30-62]()`。
*   `_from_sdk_answer(answer: Any)`：将 SDK 的谓词、选择、评分与拒答响应转换为 AgentScope 的 `BinaryAnswer`、`ChoiceAnswer`、`ScoreAnswer` 与 `RefusalAnswer` 实例 `[src/agentscope/classifier/_openai/_model.py:65-90]()`。
*   `_to_sdk_input(state: str | dict | list[TextBlock | DataBlock])`：将文本字符串、JSON 字典或有序的文本与 base64 图像数据块转换为 Decisions 端点接受的输入载荷 `[src/agentscope/classifier/_openai/_model.py:92-123]()`。

### OpenAI 决策流程（自然语言空间到代码实体空间）
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["UserTextOrImagePrompt"]
    end

    subgraph "CodeEntitySpace"
        S["ClassifierQuestion"] -->|"_to_sdk_question()"| SDKQ["OpenAIDecisionsQuestion"]
        ST["str | dict | blocks"] -->|"_to_sdk_input()"| SDICK["DecisionsInputPayload"]
        SDKQ --> CLI["openai.AsyncOpenAI.decisions.create()"]
        SDICK --> CLI
        CLI -->|"_from_sdk_answer()"| ANS["ClassifierAnswer"]
        ANS --> RES["ClassifierResponse"]
    end

    NL --> ST
    NL --> S
```
Sources: `src/agentscope/classifier/_openai/_model.py:30-123`(), `tests/classifier_openai_test.py:38-174`()

---

## Jev 分类器实现
`JevClassifierModel` 将 TypeSafe 的 Jev System One API 集成到 AgentScope 中。它需要可选的 `typesafe-sdk` 依赖 `[src/agentscope/classifier/_jev/_model.py:70-111]()`。

### SDK 转换层
AgentScope 的问题与答案对象会与 TypeSafe SDK 模型之间进行相互转换：

*   `_to_sdk_question(question: ClassifierQuestion)`：将 `BinaryQuestion` 转换为 TypeSafe 的 `Noul` 原语、将 `ChoiceQuestion` 转换为 `Choice`、将 `ScoreQuestion` 转换为 `Score` `[src/agentscope/classifier/_jev/_model.py:26-47]()`。
*   `_from_sdk_answer(answer: Any)`：将 SDK 的答案类型转换为 AgentScope 的 `BinaryAnswer`、`ChoiceAnswer` 和 `ScoreAnswer` `[src/agentscope/classifier/_jev/_model.py:49-68]()`。

### Jev 问题转换流程（自然语言空间到代码实体空间）
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NLQ["UserQuestionsAndCriteria"]
    end

    subgraph "CodeEntitySpace"
        Q["ClassifierQuestion"] -->|"_to_sdk_question()"| SDKQ["typesafe_sdk_Primitive"]
        SDKQ --> SDK["AsyncTypeSafeClient.system_one()"]
        SDK -->|"_from_sdk_answer()"| ANS["ClassifierAnswer"]
        ANS --> RES["ClassifierResponse"]
    end

    NLQ --> Q
```
Sources: `src/agentscope/classifier/_jev/_model.py:26-68`(), `tests/classifier_jev_test.py:30-170`()

### 调用与执行流程
当调用 `JevClassifierModel.__call__` 时：
1. 使用 `perf_counter()` 记录起始实际时间 `[src/agentscope/classifier/_jev/_model.py:146]`。
2. 将执行委托给 `self.client.system_one(...)`，并传入状态与映射后的问题 `[src/agentscope/classifier/_jev/_model.py:148-158]()`。
3. 将原始 SDK 响应包装进规范化的 `ClassifierResponse`，并填入用量统计与延迟指标 `[src/agentscope/classifier/_jev/_model.py:159-170]()`。

### Jev 分类器执行流程
```mermaid
graph TD
    Call["JevClassifierModel.__call__(state,questions)"] --> Start["perf_counter()"]
    Start --> SDKCall["AsyncTypeSafeClient.system_one()"]
    SDKCall --> MapAns["_from_sdk_answer() for each answer"]
    MapAns --> BuildResp["ClassifierResponse and ClassifierUsage"]
```
Sources: `src/agentscope/classifier/_jev/_model.py:124-171`(), `tests/classifier_jev_test.py:30-170`()

---
