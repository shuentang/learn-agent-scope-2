# 权限系统

## 目的与范围

AgentScope 2.0 中的权限系统为工具执行提供了细粒度的、基于规则的安全与策略强制执行层。它介于智能体生成的工具调用与其执行环境之间，确保智能体在与文件系统修改、shell 执行等敏感能力交互时的安全性与合规性 [src/agentscope/permission/_types.py:3-13]()。

**关键能力：**
- **动态策略执行**：在运行时依据工具名称和具体工具参数（例如文件路径、命令子串），通过 `PermissionEngine.check_permission()` 评估权限 [src/agentscope/permission/_engine.py:17-31]()。
- **安全护栏**：针对危险操作的内置防护（例如破坏性 shell 命令、编辑 `.bashrc` 等敏感文件、命令注入模式），即使在宽松模式下也依然生效，这由 `bypass_immune` 标志实现 [src/agentscope/permission/_decision.py:33-68]()。
- **人机协同（HITL）**：支持 `ASK` 行为，可中断智能体执行循环以请求用户显式确认 [src/agentscope/permission/_types.py:88-102]()。
- **运行模式**：可配置的执行策略（`PermissionMode`），涵盖从严格的 `DEFAULT` 到 `BYPASS` 以及 `EXPLORE`（只读）[src/agentscope/permission/_types.py:18-86]()。

来源：[src/agentscope/permission/_types.py:3-102]()、[src/agentscope/permission/_engine.py:17-31]()、[src/agentscope/permission/_decision.py:10-68]()

---

## 核心组件与数据结构

权限架构围绕若干核心类展开，它们分别负责持有规则、上下文、决策与评估逻辑。

### 权限实体

| 类 / 枚举 | 角色 | 关键属性 / 方法 |
| :--- | :--- | :--- |
| `PermissionRule` | 定义一个具体的权限规则匹配模式与行为。 | `tool_name`、`rule_content`、`behavior`、`source` [src/agentscope/permission/_engine.py:49-62]() |
| `PermissionContext` | 持有会话当前生效的运行时配置与规则集合。 | `mode`、`allow_rules`、`deny_rules`、`ask_rules`、`working_directories` [src/agentscope/permission/_engine.py:33-47]() |
| `PermissionDecision` | 表示一次评估的结果。 | `behavior`（ALLOW/DENY/ASK）、`message`、`suggested_rules`、`bypass_immune` [src/agentscope/permission/_decision.py:10-68]() |
| `PermissionEngine` | 编排策略评估与规则匹配。 | `check_permission()`、`add_rule()`、`_check_default()` [src/agentscope/permission/_engine.py:17-115]() |

### 权限模式（`PermissionMode`）

引擎行为由 `PermissionMode` 中定义的五个具体模式决定 [src/agentscope/permission/_types.py:18-86]()：

1.  **`DEFAULT`**：严格运行模式。除非匹配只读快速路径，否则每个操作都需要显式的 `ALLOW` 规则或通过工具安全检查 [src/agentscope/permission/_types.py:27-35]()。
2.  **`ACCEPT_EDITS`**：开发模式。当目标路径解析到已授权的工作目录内时，自动允许文件写入/读取和目录操作 [src/agentscope/permission/_types.py:37-42]()。
3.  **`EXPLORE`**：只读模式。允许标记为只读的工具（如 `Read`、`Grep`、`Glob`）和只读 bash 命令，但阻止任何修改 [src/agentscope/permission/_types.py:44-50]()。
4.  **`BYPASS`**：沙箱模式。绕过标准确认规则与安全检查，除非存在用户显式配置的 `DENY` 或 `ASK` 规则 [src/agentscope/permission/_types.py:52-59]()。
5.  **`DONT_ASK`**：无人值守模式。将所有 `ASK` 决策（包括安全 ASK）转换为 `DENY`，以便进行无头后台执行 [src/agentscope/permission/_types.py:61-63]()。

来源：[src/agentscope/permission/_types.py:18-86]()、[src/agentscope/permission/_engine.py:104-115]()、[src/agentscope/tool/_builtin/_bash.py:25-136]()

---

## 评估引擎与优先级架构

`PermissionEngine` 通过将请求分发给特定模式的内部处理器（例如 `_check_default()`、`_check_accept_edits()`）来协调权限检查 [src/agentscope/permission/_engine.py:104-115]()。

### 图：权限评估代码实体流程
```mermaid
graph TB
    Agent["Agent"] -->|calls| PermissionEngine["PermissionEngine.check_permission()"]
    PermissionEngine -->|dispatches| ModeHandler["PermissionEngine._check_default()"]
    
    ModeHandler -->|1. checks| DenyCheck["PermissionEngine._check_deny_rules()"]
    DenyCheck -->|matched| DenyDecision["PermissionDecision(DENY)"]
    
    ModeHandler -->|2. checks| AskCheck["PermissionEngine._check_ask_rules()"]
    AskCheck -->|matched| AskDecision["PermissionDecision(ASK)"]
    
    ModeHandler -->|3. checks| ReadOnlyCheck["PermissionEngine._check_read_only_fast_path()"]
    ReadOnlyCheck -->|matched| AllowDecision1["PermissionDecision(ALLOW)"]
    
    ModeHandler -->|4. invokes| ToolCheck["ToolBase.check_permissions()"]
    ToolCheck -->|sensitive path| SafetyAsk["PermissionDecision(ASK,bypass_immune=True)"]
    
    ModeHandler -->|5. checks| AllowCheck["PermissionEngine._check_allow_rules()"]
    AllowCheck -->|matched| AllowDecision2["PermissionDecision(ALLOW)"]
    
    ModeHandler -->|6. fallback| DefaultFallback["PermissionDecision(ASK)"]
```
来源：[src/agentscope/permission/_engine.py:77-176]()、[src/agentscope/permission/_decision.py:10-68]()

### 规则优先级顺序
在标准模式（如 `DEFAULT`）下评估权限时，执行会遵循严格的优先级顺序 [src/agentscope/permission/_engine.py:117-176]()：
1.  **`DENY` 规则**：最高优先级。若存在匹配的拒绝规则，执行会被立即阻止 [src/agentscope/permission/_engine.py:150-155]()。
2.  **`ASK` 规则**：提示用户确认，并附带建议规则 [src/agentscope/permission/_engine.py:157-166]()。
3.  **只读快速路径**：自动允许已知的只读工具与命令 [src/agentscope/permission/_engine.py:168-173]()。
4.  **`tool.check_permissions`**：工具特有的安全逻辑。若其返回 **bypass-immune**（免疫绕过）的 `ASK`（例如访问 `/etc/passwd` 或 `.bashrc` 等敏感路径），则不能被允许规则覆盖 [src/agentscope/permission/_engine.py:117-176]()。
5.  **`ALLOW` 规则**：若没有更高优先级的规则或安全护栏阻止，则授予权限 [src/agentscope/permission/_engine.py:77-115]()。
6.  **默认回退**：在 `DEFAULT` 模式下解析为 `ASK`，在 `DONT_ASK` 模式下解析为 `DENY` [src/agentscope/permission/_types.py:18-86]()。

来源：[src/agentscope/permission/_engine.py:117-176]()、[tests/permission_engine_test.py:30-130]()

---

## Bash 命令解析与只读分析

`Bash` 工具与权限引擎借助 `BashCommandParser`，使用 `tree-sitter-bash` 对 shell 命令进行精确的语法分析 [src/agentscope/tool/_builtin/_bash_parser.py:144-150]()。

### 图：Bash 命令解析实体流程
```mermaid
graph LR
    BashTool["Bash.check_permissions()"] -->|passes command| BashCommandParser["BashCommandParser.is_read_only_command()"]
    
    BashCommandParser -->|parses AST| TreeSitter["Parser(Language(tsbash.language()))"]
    TreeSitter -->|splits compound| SplitCmd["BashCommandParser.split_compound_command()"]
    
    SplitCmd -->|evaluates subcommands| SingleCheck["BashCommandParser._is_single_command_read_only()"]
    SingleCheck -->|checks| ReadOnlySet["READ_ONLY_COMMANDS / SAFE_COMMANDS"]
    
    ReadOnlySet -->|valid| ReturnTrue["Returns True (Read-Only)"]
    ReadOnlySet -->|mutating/unknown| ReturnFalse["Returns False (Requires Permission)"]
```
来源：[src/agentscope/tool/_builtin/_bash.py:25-136]()、[src/agentscope/tool/_builtin/_bash_parser.py:144-198]()

- **复合命令拆分**：包含 `&&`、`||`、`;` 或 `|` 的表达式会通过 AST 检查被分解为各个子命令，确保*每一个*子命令都是只读的，整个复合命令才符合只读快速路径的条件 [src/agentscope/tool/_builtin/_bash_parser.py:151-194]()。
- **前缀匹配**：`match_rule()` 支持针对 shell 命令的前缀与通配符模式匹配（例如 `git:*`）[src/agentscope/tool/_builtin/_bash.py:25-136]()。
- **安全环境变量**：解析器在提取命令前缀时会识别并忽略安全的环境变量赋值（例如 `NODE_ENV=prod`），防止它们干扰规则匹配 [src/agentscope/tool/_builtin/_bash_parser.py:38-63]()。
- **危险节点类型**：解析器可以识别 AST 中的危险节点类型，例如命令替换或进程替换，这些用于检测潜在恶意命令 [src/agentscope/tool/_builtin/_bash_parser.py:21-21]()。

来源：[src/agentscope/tool/_builtin/_bash.py:25-136]()、[src/agentscope/tool/_builtin/_bash_parser.py:21-154]()、[src/agentscope/tool/_builtin/_bash_parser.py:38-63]()、[tests/permission_bash_parser_test.py:53-79]()

---

## 工具特有权限集成

内置工具通过重写 `check_permissions()`、`match_rule()` 及相关钩子来实现自定义安全策略 [src/agentscope/tool/_builtin/_bash.py:25-136]()。

- **危险路径检查**：文件工具（`Write`、`Edit`、`Read`）会针对敏感文件与目录校验路径，以触发 bypass-immune 的 `ASK` 决策 [src/agentscope/tool/_builtin/_bash.py:10-12]()。
- **工作目录集成**：在 `ACCEPT_EDITS` 模式下，若目标路径位于已授权的工作目录内，文件和文件系统操作会自动放行 [src/agentscope/permission/_types.py:37-42]()。
- **Write 工具预读要求**：`Write` 工具强制要求现有文件必须已在当前对话中被智能体读取过，才能被覆盖，以防止意外的数据丢失 [tests/builtin_bash_test.py:1-190]()。

来源：[src/agentscope/tool/_builtin/_bash.py:25-136]()、[src/agentscope/permission/_types.py:37-42]()、[tests/builtin_bash_test.py:1-190]()

---

## 使用示例

配置带有自定义规则的 `PermissionEngine` 实例并执行检查：

```python
from agentscope.permission import (
    PermissionEngine, 
    PermissionContext, 
    PermissionRule, 
    PermissionMode, 
    PermissionBehavior
)
from agentscope.tool import Bash

# 1. Setup Context with an ALLOW rule for git commands
context = PermissionContext(
    mode=PermissionMode.DEFAULT,
)
engine = PermissionEngine(context)
engine.add_rule(PermissionRule(
    tool_name="Bash",
    rule_content="git:*",
    behavior=PermissionBehavior.ALLOW,
    source="user"
))

# 2. Check permission for an allowed command
decision = await engine.check_permission(Bash(), {"command": "git status"})

# 3. Check permission for an unhandled command (returns ASK)
decision = await engine.check_permission(Bash(), {"command": "rm -rf tmp/"})
```

来源：[src/agentscope/permission/_engine.py:33-75]()、[tests/permission_engine_test.py:1-100]()

---
