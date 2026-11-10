# AgentScope 学习项目约定

当用户要求学习、理解、追踪或改造 AgentScope 时，优先阅读 `.agents/skills/agentscope-learning/SKILL.md` 并执行其中流程。

- 技术栈：Python 3.11+、uv、FastAPI、Pydantic；Redis/MySQL/RAG 按阶段引入。
- 输出语言：简体中文；保留英文技术术语。
- 基于当前安装版本及真实源码分析，不虚构 API；先核验版本、源码路径和目标类/函数是否存在。
- 每个重要结论标注源码文件、函数或测试依据，并说明未运行验证的原因。
- 优先小实验和可验证交付物；每轮只推进一个有深度的工程问题。
- 每个关键行为必须设计正常、异常、并发三类测试；学习阶段通过明确验收标准推进。
- 不重复 Msg、Model、Agent、Toolkit、Memory、Streaming、Hook 等基础 API 教学。
