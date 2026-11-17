---
name: agentscope-learning
description: 基于当前安装源码学习 AgentScope 初级组件与高级执行机制，并逐阶段构建和验证 FastAPI Agent 后端。适用于 AgentScope 源码追踪、Tool、Model、Context、HITL、Memory、SSE 和生产交付。
---

# AgentScope 学习

## 适用范围

学习路径分为初级和高级。初级路径覆盖 AgentScope 的核心组件与最小实验；高级路径在初级验收后分析内部执行机制并构建生产级后端。

项目目标是“用 AgentScope 交付诊断服务”为主（约 90%），“掌握 AgentScope 并具备二次开发能力”为辅（约 10%）。课程取舍以诊断服务能否交付为准。

学习周期由阶段验收决定，不预设总时长。

## 路径选择

- 项目默认目标是“用 AgentScope 交付诊断服务”，学习与实验优先服务这条主线；框架源码机制作为支撑，不单独展开。
- 用户要求快速过一遍框架组件、首次学习或指定初级课程时，选择初级路径。
- 用户已掌握核心 API，要求服务端并发、持久化、可观测性或部署时，选择高级路径。
- 用户可以从初级任一模块开始；高级路径以初级六个核心模块验收完成为前提。
- 多 Agent、Hub、Channel、Realtime Voice、DockerWorkspace 等属于选修，除非用户明确要求，不插入当前主线。

## 开始前的事实核验

每节课先完成以下检查，再给出任何 API 或行为结论：

1. 读取项目的 `pyproject.toml`、lockfile、源码目录和本地虚拟环境；记录实际版本、源码路径与运行命令。
2. 搜索目标类、函数和对应测试。目标名称在当前版本不存在时，说明版本差异，定位替代实现；禁止套用旧版本名称或文档。
3. 每个重要结论标注 `文件路径 + 类/函数 + 测试`。未能运行的命令必须写明原因，不得把源码树版本表述为已安装运行时版本。

## 初级课程体系

每个模块都要阅读当前版本的源码和一个对应测试，交付最小可运行脚本、调用链、正常/异常/并发测试与验收记录。

1. **ReAct / Agent / HITL**：Msg 输入、推理-行动循环、`reply` / `reply_stream`、结构化输出、人工确认、中断恢复。Streaming 作为该模块的事件消费内容。
2. **Toolkit**：Python Tool、MCP、Skill 的统一注册、schema、调用和错误处理。
3. **Model / Context / Middleware**：LLM、Embedding、TTS 的厂商适配，上下文压缩、运行时注入，以及 `on_reply`、`on_reasoning`、`on_acting` 等钩子。
4. **RAG 检索注入**：Excel 数据校验、Embedding、向量库、`RAGMiddleware` 注入与引用溯源。
5. **Mem0 长期记忆**：用户长期事实的写入、召回、隔离与删除。
6. **Workspace / Offloader**：`LocalWorkspace` 的 session 隔离、Context/ToolResult 卸载与数据去重。

`Multi-Agent`、Docker/K8s Workspace、Scheduler 是初级完成后的选修实验。Session 生命周期、持久化和并发隔离进入高级路径，避免在初级阶段同时引入存储与服务端复杂度。

## 高级课程体系

按顺序推进，下阶段以前一阶段验收通过为前提。主线是单 Agent 诊断服务：

0. **服务层装配与请求边界**：`create_app()`、Router、Storage、MessageBus、WorkspaceManager 的职责。（已完成）
1. **FastAPI + AgentScope + SSE**：事件映射、断连取消、错误事件。（已完成）
2. **Session 生命周期、并发隔离和持久化**：状态归属、同 Session 串行、跨 Session 隔离、SQLite/Redis 恢复与幂等。（已完成）
3. **RAG 服务化**：全量索引、限流、超时、断点续跑、幂等、引用契约与检索评估。（下一课）
4. **OpenTelemetry / Langfuse 可观测性**：Trace 上下文、Span 边界、事件关联、脱敏与采样策略。
5. **认证与 Resource Access Policy**：`user_id` 由认证结果注入、防伪造、同租户允许与跨租户拒绝。
6. **测试、性能、可靠性与 Docker 部署**：正常/异常/并发测试、基准与压测、限流、超时、健康检查、镜像与部署验收。
7. **收口**：最小生产诊断 Agent 服务，端到端正常、异常、并发验收。

选修（不阻塞主线）：DockerWorkspace + WorkspaceManager、ToolOffloadMiddleware、Scheduler、预算/模型路由/意图分类、多 Agent（Team/SOP/A2A）。

## 每节课交付要求

每节只处理一个有深度的工程问题，并包含：

1. 问题定义、边界和验收标准。
2. 基于当前源码的调用链；关键节点写明设计原理、替代方案、适用条件和风险。
3. 可运行的最小实验，固定依赖和运行命令，避免接入无关基础设施。
4. 正常、异常、并发三类测试。并发测试至少验证隔离性、顺序性或取消语义中的一项。
5. 可运行交付物与验收记录。测试未运行时记录阻塞原因和复现命令。

## 下一课：RAG 服务化补完

先核验 `basic_lessons/lesson_04_memory_rag/lesson_app/service.py` 的 `index_excel` 分批参数，再处理全量索引：

- 9,533 行 Excel 的批次、并发上限、成功/失败/重试记录；
- 以 `code` 或 `source_row` 记录检查点，支持断点续跑；
- 同一来源重复导入的幂等性，用 `document_id` 与 `chunk_index` 验证；
- 回答引用 `code`、`source_row`、`score`，无命中明确说明；
- 至少 20 条查询的检索评估；
- 正常、异常、并发、恢复四类测试。

## 记录与变更边界

保留 `learning-notes/进度与验收.md` 中的既有记录，只能追加高级课程记录。课程纲要维护在 `learning-notes/高级课程大纲.md`，当前顺序与交接事项维护在 `learning-notes/下一窗口实施清单.md`。修改实验代码前说明范围；除非用户授权，不接入真实模型、外部存储或生产服务。
