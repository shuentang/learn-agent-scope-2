# AgentScope 2.0 DeepWiki 全量文档（中英对照）

本目录是对 <https://deepwiki.com/modelscope/agentscope> 的全量抓取、Markdown 化与中文翻译产物。

## 目录结构

```
agentscope-deepwiki/
├── README.md                      # 本文件
├── 学习路线与总结.md               # ★ 建议从这里开始：四阶段路线 + 8 周计划 + 概念对照
├── agentscope-deepwiki-zh.md      # 中文全量文档（68 页，含目录）
├── agentscope-deepwiki-en.md      # 英文原文（68 页，含目录）
├── manifest.json                  # 页面清单（编号/标题/文件名/字符数）
├── en/pages/                      # 英文单页 Markdown（按编号命名）
└── zh/pages/                      # 中文单页 Markdown（与英文同名）
```

## 内容范围（12 个一级章节）

| 章节 | 主题 | 页数 |
|---|---|---|
| 1 | 概览、安装、核心概念与架构 | 3 |
| 2 | 智能体系统（Agent、ReAct、消息、中间件、权限、流水线） | 8 |
| 3 | 模型接入（ChatModelBase、各厂商、格式化器、流式/结构化输出、嵌入、TTS、分类器、路由、ASR） | 12 |
| 4 | 工具系统（Toolkit、注册与适配、内置工具、MCP） | 5 |
| 5 | 工作区系统（Local/Docker/E2B/K8s 等、工作区管理器） | 4 |
| 6 | Agent 服务层（App 工厂、存储、会话、调度、团队、Hub、通道、访问策略） | 9 |
| 7 | 可观测性（OpenTelemetry、追踪中间件） | 3 |
| 8 | Web UI（前端架构、聊天组件、管理界面、面板） | 5 |
| 9 | 进阶主题（多模态、HITL、扩展、CI/CD、长期记忆、TUI） | 10 |
| 10 | RAG 系统（核心流水线、向量库、服务层、中间件） | 5 |
| 11 | 实时语音智能体 | 3 |
| 12 | 术语表 | 1 |

## 精度说明

- 正文与结构 1:1 对照原文；代码块、Mermaid 图、类名/函数名/文件路径/源码行号引用均保持原文。
- Mermaid 图中的文字标签保留英文，以确保图表可正常渲染。
- 原文中形如 `[src/agentscope/agent/_agent.py:117]()` 的源码引用保留原样，便于对照仓库源码。

## 来源与许可

- 内容来源：DeepWiki（基于模型自动生成的仓库百科），对应仓库 <https://github.com/agentscope-ai/agentscope>（Apache 2.0）。
- 本文档为学习用途的翻译整理，框架实现细节可能随版本变化，以仓库源码为准。
