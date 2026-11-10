# CI/CD 与开发工作流

本文记录 AgentScope 2.0 的自动化流水线、开发环境搭建、贡献标准、负责任 AI 指南、自动化 issue 分类脚本，以及模型示例测试运行器。框架利用 `uv` 等现代工具实现高性能依赖管理，并使用 GitHub Actions 进行持续集成、自动化 issue 分类、安全门禁和包发布。

Sources: [CONTRIBUTING.md:1-15](), [.github/workflows/unittest.yml:1-15]()

---

## 1. 开发环境搭建

AgentScope 依靠 `uv` 作为主要的包和环境管理器，以确保快速、可复现的构建和严格的依赖解析 [CONTRIBUTING.md:123-130]()。

### 使用 `uv` 管理依赖
项目在 `pyproject.toml` 中定义了若干依赖组。对于本地开发，需要 `[dev]` extra，它会引入测试工具（`pytest`）、lint 工具、文档构建器，以及 `full` extra（包括 `models`、`service` 和 `storage`）[CONTRIBUTING.md:136-139]()。

**标准安装命令：**
1. 通过官方安装器安装 `uv` [CONTRIBUTING.md:123]()。
2. 创建隔离的虚拟环境：`uv venv` [CONTRIBUTING.md:124]()。
3. 激活环境：`source .venv/bin/activate` [CONTRIBUTING.md:125]()。
4. 以可编辑模式并安装开发依赖来安装 AgentScope：`uv pip install -e ".[dev]"` [CONTRIBUTING.md:127-130]()。
5. 启用 pre-commit 钩子：`pre-commit install` [CONTRIBUTING.md:132-135]()。

Sources: [CONTRIBUTING.md:118-140](), [.github/workflows/unittest.yml:17-29]()

### Pre-commit 钩子
AgentScope 通过 `pre-commit` 钩子强制执行代码质量和格式化 [CONTRIBUTING.md:132-135]()。这些检查必须在任何代码审查之前通过 [CONTRIBUTING.md:198]()。

- **强制检查**：AST 校验、YAML lint、`mypy` 严格类型检查、代码格式化和错误码验证 [.github/workflows/pre-commit.yml:33-38]()。
- **手动执行**：运行 `pre-commit run --all-files` 在本地格式化并检查所有仓库文件 [.github/workflows/pre-commit.yml:37-38]()。

Sources: [CONTRIBUTING.md:118-135](), [.github/workflows/pre-commit.yml:1-38]()

---

## 2. 贡献标准与负责任 AI 指南

对 AgentScope 的贡献必须遵守结构、风格和治理方面的约束。

### 负责任地使用 AI
AgentScope 允许贡献者使用 AI 编码助手（例如 Claude Code、Cursor、Copilot 或 Codex），前提是负责任地使用 [CONTRIBUTING.md:46-51]()。
- **人类问责**：作者是人类贡献者，而不是 AI [CONTRIBUTING.md:55]()。贡献者必须逐行检查差异，并在推送前理解每一处更改 [CONTRIBUTING.md:55-60]()。作者无法解释其代码的 PR 将被关闭 [CONTRIBUTING.md:59-60]()。
- **原子化 PR**：由 LLM 一次性生成、超过数千行的整体式 PR 无法审查，将被拒绝 [CONTRIBUTING.md:66-70]()。工作必须拆分为聚焦的、单一目的的 PR [CONTRIBUTING.md:68-70]()。
- **遵守约定**：AI 生成的代码必须遵守所有项目规则，包括模块化、可选依赖的惰性导入以及测试覆盖率 [CONTRIBUTING.md:71-75]()。

### 约定式提交与 PR 标题校验
提交消息和 PR 标题必须遵循 **Conventional Commits** 规范（`<type>(<scope>): <description>`）[CONTRIBUTING.md:128-132]()。
- **允许的类型**：`feat`、`fix`、`docs`、`ci`、`refactor`、`test`、`chore`、`perf`、`style`、`build`、`revert` [CONTRIBUTING.md:135-144]()。
- **范围规则**：范围是可选的，但必须为小写（仅允许小写字母、数字、连字符和下划线）[CONTRIBUTING.md:156-163]()。
- **Issue 与认领配额**：为维护跟踪器质量，单个贡献者同时最多只能有 5 个未关闭 issue 和 5 个活动认领 [CONTRIBUTING.md:95-98]()。

Sources: [CONTRIBUTING.md:46-188](), [.github/PULL_REQUEST_TEMPLATE.md:1-25]()

---

## 3. GitHub Actions 工作流

持续集成和仓库自动化由一组专用的 GitHub Actions 工作流驱动。

### 1. Python 单元测试覆盖率（`unittest.yml`）
在跨多操作系统的矩阵上执行 pytest 测试套件，以验证核心和工具功能 [.github/workflows/unittest.yml:1-15]()。
- **矩阵**：使用 Python 3.11 在 `ubuntu-latest`、`windows-latest` 和 `macos-26` 上运行 [.github/workflows/unittest.yml:11-12]()。
- **条件**：在 `push` 和 `pull_request` 时触发，如果 PR 标题包含 `WIP` 则跳过运行 [.github/workflows/unittest.yml:3-7]()。
- **执行**：使用 `coverage run -m pytest tests -v` 测量代码覆盖率 [.github/workflows/unittest.yml:31-35]()。
- **平台依赖**：在 Linux 运行器上，安装 `bubblewrap` 以支持沙箱化工作区后端 [.github/workflows/unittest.yml:22-26]()。

Sources: [.github/workflows/unittest.yml:1-38]()

### 2. Pre-commit（`pre-commit.yml`）
在每次 push 和 pull request 时运行 `pre-commit run --all-files`，验证仓库格式化、lint 和类型检查 [.github/workflows/pre-commit.yml:1-38]()。

Sources: [.github/workflows/pre-commit.yml:1-38]()

### 3. 自动化 Issue 分类与认领工作流（`issue-triage.yml`、`issue-claim.yml`）
- **`issue-triage.yml`**：当有新 issue 打开时触发 [.github/workflows/issue-triage.yml:10-13]()。它检查作者配额（每个用户最多 5 个未关闭 issue）[.github/workflows/issue-triage.yml:19-72]()，并在设置了 `persist-credentials: false` 的沙箱化运行器内，使用 `TRIAGE_MODEL: qwen3.8-max` 执行 `scripts/issue_triage.py`，针对 `main` 验证缺陷报告而不暴露写令牌 [.github/workflows/issue-triage.yml:18-153]()。结果写入 JSON 并映射到 GitHub 标签（`triage/confirmed`、`triage/suggest-close` 等）[.github/workflows/issue-triage.yml:154-178]()。
- **`issue-claim.yml`**：拦截贡献者请求认领 issue 的 issue 评论 [.github/workflows/issue-claim.yml:10-54]()。它调用 `scripts/claim_intent.py` 评估用户意图，并安全地分配符合条件的贡献者 [.github/workflows/issue-claim.yml:70-173]()。

Sources: [.github/workflows/issue-triage.yml:1-178](), [.github/workflows/issue-claim.yml:1-172]()

### 4. 发布与监控工作流
- **`publish-pypi.yml`**：使用 `build` 构建 Python 源码分发包和 wheel，并在 GitHub release 发布时通过 `pypa/gh-action-pypi-publish` 将其发布到 PyPI [.github/workflows/publish-pypi.yml:9-45]()。
- **`github-monitor.yml`**：将仓库事件（issue、评论、PR 更新）转发到集中式监控仓库，并通知钉钉 webhook [.github/workflows/github-monitor.yml:11-66]()。
- **`web-ui.yml`**：使用 pnpm 构建并测试 `examples/web_ui` 下的 Web UI 配套应用 [.github/workflows/web-ui.yml:1-46]()。
- **`stale.yml`**：在 60 天无活动后自动标记并关闭不活跃的 issue 和 pull request [.github/workflows/stale.yml:6-35]()。

Sources: [.github/workflows/publish-pypi.yml:1-45](), [.github/workflows/github-monitor.yml:1-66](), [.github/workflows/web-ui.yml:1-46](), [.github/workflows/stale.yml:1-35]()

---

## 4. 模型集成验证（`scripts/model_examples/`）

`scripts/model_examples/` 目录存放可执行的示例脚本，作为聊天模型提供商的功能集成测试 [scripts/model_examples/openai_chat_call.py:1-191]()。

### 提供商测试脚本
集成或更新模型提供商的开发者必须使用这些脚本验证核心能力：
- **简单文本调用**：通过 `ChatModelBase` 子类进行非流式和流式生成 [scripts/model_examples/openai_chat_call.py:27-52]()。
- **工具调用**：与 `Toolkit`、`FunctionTool` 集成，通过 `Toolkit.get_tool_schemas()` 进行模式序列化，以及多轮执行 [scripts/model_examples/openai_chat_call.py:71-134]()。
- **结构化输出**：通过 `generate_structured_output()` 使用 Pydantic `BaseModel` 模式强制输出类型化结果 [scripts/model_examples/openai_chat_call.py:140-186]()。

**关键示例运行器：**
- `openai_chat_call.py`：测试 `OpenAIChatModel` 和 `OpenAICredential` [scripts/model_examples/openai_chat_call.py:17-191]()。
- 其他提供商运行器包括 `openai_response_call.py`、`xai_call.py`、`dashscope_call.py`、`anthropic_call.py`、`gemini_call.py`、`deepseek_call.py`、`moonshot_call.py` 和 `ollama_call.py`。

Sources: [scripts/model_examples/openai_chat_call.py:1-191]()

---

## 5. 技术实现细节

### Issue 分类与认领数据流
下图说明 GitHub 事件如何调用沙箱化的 Python 脚本（`scripts/issue_triage.py` 和 `scripts/claim_intent.py`），以安全处理自然语言输入而不危及仓库写令牌。

图："Issue 分类与认领数据流"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        E_ISSUE["issues:opened"] --> W_TRIAGE[".github/workflows/issue-triage.yml"]
        E_COMM["issue_comment:created"] --> W_CLAIM[".github/workflows/issue-claim.yml"]
    end

    subgraph "CodeEntitySpace"
        W_TRIAGE --> UV_T["uv venv setup"]
        UV_T --> SCR_T["scripts/issue_triage.py"]
        W_CLAIM --> UV_C["uv venv setup"]
        UV_C --> SCR_C["scripts/claim_intent.py"]
        SCR_T --> RES_T["/tmp/triage/result.json"]
        RES_T --> GHS_T["github.rest.issues.addLabels()"]
        RES_T --> GHS_T_COMMENT["github.rest.issues.createComment()"]
        SCR_C --> RES_C["wants_to_claim:bool"]
        RES_C --> GHS_C["github.rest.issues.addAssignees()"]
        GHS_T --> G_ISSUE["GitHub Issue"]
        GHS_T_COMMENT --> G_ISSUE
        GHS_C --> G_ISSUE
    end
```
Sources: [.github/workflows/issue-triage.yml:10-178](), [.github/workflows/issue-claim.yml:10-172](), [.github/workflows/unittest.yml:1-38]()

### 从开发到发布的流水线
下图将本地工作区开发任务和模型验证脚本与远程 GitHub Actions 持续集成及 PyPI 部署工作流关联起来。

图："从代码到部署的流程"
```mermaid
graph TD
    subgraph "LocalDevelopmentSpace"
        VENV["uv venv"] --> PIP["uv pip install -e .[dev]"]
        PIP --> PRE["pre-commit install"]
        PRE --> RUN_SCRIPTS["scripts/model_examples/openai_chat_call.py"]
    end

    subgraph "GitHubActionsCI"
        RUN_SCRIPTS -- "git push / pull_request" --> UNIT[".github/workflows/unittest.yml"]
        UNIT --> COV_RUN["coverage run -m pytest tests"]
        UNIT --> PRE_CHK[".github/workflows/pre-commit.yml"]
    end

    subgraph "ReleasePipeline"
        PRE_CHK -- "release published event" --> PUB[".github/workflows/publish-pypi.yml"]
        PUB --> BUILD["python -m build"]
        BUILD --> TEST_INSTALL["uv pip install dist/*.whl"]
        TEST_INSTALL --> PYPI["pypa/gh-action-pypi-publish"]
    end
```
Sources: [CONTRIBUTING.md:118-140](), [.github/workflows/unittest.yml:1-38](), [.github/workflows/publish-pypi.yml:1-45](), [.github/workflows/pre-commit.yml:1-38](), [scripts/model_examples/openai_chat_call.py:27-191]()

---
