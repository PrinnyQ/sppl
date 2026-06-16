---
name: sppl
description: 在启动、继续、恢复、验证或归档基于 OpenSpec 和 Superpowers 的项目变更的 SPPL s-pipeline 工作流时使用。
---

# SPPL

SPPL 是 `s-pipeline` 工作流路由器。OpenSpec/OPSX 拥有持久变更制品，Superpowers 拥有执行方法，SPPL 负责编排阶段、门控、证据、追踪事件和归档闭环。

## 决策核心（Decision Core）

被调用时只按文件状态决策，不依赖对话历史。

### 活跃变更发现

被调用后先执行 `openspec list --json` 获取所有活跃变更。

| 活跃变更数 | 用户输入 | 行为 |
|---|---|---|
| 0 个 | 任意 | 先选择 workflow；`full` 调用 `sppl-open`，`hotfix` 调用 `sppl-hotfix`，`tweak` 调用 `sppl-tweak` |
| 恰好 1 个 | 带描述 | 询问：继续该变更 还是 创建新变更 |
| 恰好 1 个 | 无描述（仅 `/sppl`）| 自动选中，进入 Phase 路由 |
| 多个 | 带描述 | 询问：继续现有变更 或 创建新变更；选继续则列出清单让用户选择 |
| 多个 | 无描述 | 列出清单让用户选择 |

获取到活跃变更后：

1. 运行 `<sppl> status --root .`（多变更时加 `--state openspec/changes/<name>/.sppl/state.yaml`），按输出的 `next_action` 恢复；禁止重新初始化或重做已通过任务。
2. 仅在 `status` 信息不足时，再读 `.sppl/state.yaml`、`.sppl/trace.jsonl` 和 phase 对应制品。
3. 如果状态缺失，仅从可验证制品推断；修复状态前询问用户。
4. 恢复已有变更时优先按 `phase` 路由；仅 `workflow: hotfix/tweak` 且 `phase: open` 时使用预设 skill。

### Workflow 选择

当不存在 `.sppl/state.yaml` 时，先选择 `workflow`，再调用对应入口 skill。

| 选择 | 适用场景 |
|---|---|
| `tweak` | 复制、配置值、文档、提示词或外观变更，无行为变更 |
| `hotfix` | 有界缺陷修复，单个函数/模块，无 API 或架构变更 |
| `full` | 其他情况：新功能、多模块变更、API 变更、需要设计 |

不确定时使用 `full`。Hotfix/tweak 范围扩大时必须升级回 `full`：

| 升级触发条件 | 类型 |
|---|---|
| 改动涉及 3+ 文件 | hotfix → full |
| 涉及架构变更（新模块、新接口、新依赖）| hotfix → full |
| 修复引入新的 public API | hotfix → full |
| 改动涉及 5+ 文件 | tweak → full |
| 涉及多个模块的协调修改 | tweak → full |
| 涉及配置项的新增或删除（非值修改）| tweak → full |

### Phase 路由

从上到下匹配；第一条命中即生效。恢复已有变更时优先按 `phase` 路由；hotfix/tweak 只在 `phase: open` 使用预设 skill。

| 条件 | 操作 |
|---|---|
| 无活动的 SPPL 变更 | 返回 Workflow 选择 |
| `workflow: hotfix` 且 `phase: open` | 调用 `sppl-hotfix` |
| `workflow: tweak` 且 `phase: open` | 调用 `sppl-tweak` |
| `phase: open` | 调用 `sppl-open` |
| `phase: design` | 调用 `sppl-design` |
| `phase: prepare` | 调用 `sppl-prepare` |
| `phase: build` | 调用 `sppl-build` |
| `phase: verify` | 调用 `sppl-verify` |
| `phase: archive` | 调用 `sppl-archive` |
| `phase: done` | 总结已归档运行；未经用户确认不要重新打开 |

### 自动推进

从检测到的阶段开始，agent 必须自动走完后续所有阶段。**「自动推进」是当前阶段专用退出命令成功后立刻调用下一阶段 skill**；退出失败时必须留在当前 phase 修复，不得用 `--force-with-reason` 自行绕过（除非用户在本轮对话中明确要求强制推进并带上 `--user-confirmed`）。

**仅在以下节点暂停**：design 需用户确认、`guard` 未通过（含 prepare 的 handoff drift）、build 需选择执行方式、verify 失败、状态冲突、hotfix/tweak 升级。

**不算合法暂停**：`tasks.md` 全部勾选、编译/测试/lint 通过、输出文件结构总结——若 `phase` 仍为 build/verify/archive，必须继续运行对应的 `build-exit`、`verify-exit` 或 `archive`，不得因用户问「为什么停了」而只加载本路由器口头解释。

## 硬门控（Hard Gates）

对于 `workflow: full`，在 `prepare` 门控通过前不要编写生产代码。`design` 门控要求 `clarifications.md` 中所有已注册歧义都已关闭，状态为 `resolved`、`assumption` 或 `non-goal`。

对于 `workflow: hotfix`，在重现缺陷或记录无法重现原因前不要编写代码。

对于 `workflow: tweak`，在记录无行为变更意图前不要编写代码。

### tasks.md 是事实源

OpenSpec `tasks.md` 是任务完成状态的唯一事实来源。`build -> verify`、`verify -> archive` 和 `archive -> done` 都要求 `tasks.md` 条目标记为 `- [x]`。如果 `task-gates.yaml` 通过但 `tasks.md` 仍有未完成条目，转换失败。标记为 `[x]` 的延期条目必须包含 `non-goal` 或拆分为新的变更。

### 证据级别

`task-gates.yaml` 中每个证据条目必须包含 `level: claimed | observed | verified`。build 阶段硬门控要求每个任务至少有一个 `observed` 或 `verified` 证据；纯 `claimed` 证据不能通过阶段转换。`verify -> archive` 时，任务声明的每个 `test`、`integration_test`、`e2e_test` 必须有命令匹配的 `verified` 证据，并通过报告哈希、退出码、HEAD 与时间戳校验。

### 技能组合

SPPL 处于活动状态时，其他技能只能作为当前阶段内的辅助工具使用。其他技能不得：

- 绕过 SPPL Entry/Exit Conditions。
- 在当前 SPPL 工作流不允许时编写生产代码。
- 在已注册澄清仍为 `open` 或 `pending` 时越过完整 `design` 阶段。
- 直接修改 `.sppl/state.yaml` 的 `phase` 或 `gates.<x>` 字段。
- 直接向 `trace.jsonl` 追加 `phase_enter` 或 `phase_exit`。
- 在当前阶段范围之外建议或执行工作。

创建或最终确定 OpenSpec/Superpowers 拥有的制品前，阅读 `skills/sppl/reference/delegation-policy.md`。如果其他技能与 SPPL 冲突，遵循 SPPL，并在阶段制品或 `type=skill-conflict` 的 `evidence_added` 事件中记录理由。

## 工具契约（Tool Contract）

本文中的 `<sppl>` 均表示：

```bash
python "$SPPL_SCRIPT"
```

使用前定位脚本，缓存到 `SPPL_SCRIPT`。**POSIX 示例**（macOS / Linux / Git Bash）：

```bash
SPPL_SCRIPT="${SPPL_SCRIPT:-$(find . "$HOME/.claude/skills" "$HOME/.cursor/skills" "$HOME/.codebuddy/skills" "$HOME/.codex/skills" -path '*/sppl/scripts/sppl.py' -type f -print -quit 2>/dev/null)}"

if [ -z "$SPPL_SCRIPT" ]; then
  echo "ERROR: sppl.py not found. Ensure the sppl skill is installed." >&2
  # 停止流程，不继续执行。
fi
```

**Windows / PowerShell**：`find` 不可用，优先使用仓库内固定路径，或手动设置：

```powershell
$env:SPPL_SCRIPT = "skills/sppl/scripts/sppl.py"
```

必须通过 `<sppl>` 调用 SPPL 工具；不要直接调用 `sppl_state.py`、手动编辑 `.sppl/state.yaml` 阶段/门控字段，或手写 `phase_enter`/`phase_exit` 事件。Python 解释器选择和版本要求见 `skills/sppl/reference/runtime-contract.md`。

| 动作 | 命令 |
|---|---|
| 初始化变更 | `<sppl> state init --change-dir <dir> --change-name <name> --workflow <full|hotfix|tweak>` |
| 运行并记录 verified 测试证据 | `<sppl> evidence run --state <path> --task-id <id> --type <test|integration_test|e2e_test> --format <format> --output <change>/.sppl/evidence/<file> --mark-pass -- <command...>` |
| 原子记录 observed 文件/差异/命令证据 | `<sppl> evidence observe --state <path> --task-id <id> --type <file|diff|command> [--path <repo-path>] --mark-pass [-- <command...>]` |
| open/design/prepare 前向推进 | `<sppl> state set-phase --state <path> --to <phase>` |
| 设置阶段/回退 | `<sppl> state set-phase --state <path> --to <phase>` |
| 用户明确要求强制恢复/迁移 | `<sppl> state set-phase --state <path> --to <phase> --force-with-reason "<reason>" --user-confirmed` |
| 记录非阶段事件 | `<sppl> state trace --state <path> --phase <phase> --event <name>` |
| 执行归档闭环 | `<sppl> archive --state openspec/changes/<name>/.sppl/state.yaml` |
| 归档后重写路径（恢复用） | `<sppl> state rewrite-paths --state <new path> --from <old prefix> --to <new prefix>` |
| 检查门控 | `<sppl> guard --state <path>` |
| 查看进度并恢复 | `<sppl> status --root .`；多变更时加 `--state <path>` |
| 检查代码库地图 | `<sppl> codebase status --root <project-root>` |
| build 阶段原子退出 | `<sppl> build-exit --state <path>` |
| verify 阶段原子退出 | `<sppl> verify-exit --state <path>` |
| 采集结构化评审结论 | `<sppl> review collect --state <path>` |
| 组装 verify 报告与 trace | `<sppl> review assemble --state <path>` |
| 处理结构化评审结论 | `<sppl> review resolve --state <path> --id <id> --status fixed\|accepted\|non-goal ...`；`non-goal` 还需 `--user-confirmed --non-goal-ref <stable-id>` |
| 生成预设计上下文 | `<sppl> handoff --state <path> --mode pre-design` |
| 生成设计交接上下文 | `<sppl> handoff --state <path> --mode design --update-state` |
| Scaffold design snapshot draft | `<sppl> artifact design-snapshot --state <path> --update-state` |
| Scaffold pattern map draft | `<sppl> artifact patterns --state <path>` |
| 生成环境快照 | `<sppl> doctor --state <path> --snapshot --out <path> --update-state` |
| 生成运行摘要 | `<sppl> summary --state <path> --out openspec/changes/<name>/.sppl/run-summary.yaml --update-state` |
| 生成评分卡 | `<sppl> score --state <path> --out openspec/changes/<name>/.sppl/scorecard.yaml --update-state` |
| 审计真相状态 | `<sppl> audit --state <path>`；恢复已有变更时用 `<sppl> audit --state <path> --strict` |
| 记录 OpenSpec 原生校验 | `<sppl> openspec validate --state <path> --phase <phase> --json` |

### 阶段门控

阶段制品、证据与退出条件由 SPPL 工具强制执行，不必对照子 skill 中的清单自检。

1. `open`、`design`、`prepare` 完成后运行 `guard`，通过后用 `state set-phase`。
2. `build` 用 `build-exit`，`verify` 用 `verify-exit`，`archive` 用 `archive`；不要拆成手动转换。
3. 任一失败：按 stderr / guard 输出的 `missing` 项修复；禁止手改 `.sppl/state.yaml` 的 `phase` 或 `gates.*`。
4. 完整规则与 schema 见 `skills/sppl/reference/state-schema.md`、`evidence-contract.md`、`trace-events.md`。

`request-contract.yaml` 设置 `force_allowed: false` 时，任何
`--force-with-reason` 都被机器拒绝。`archive -> done` 始终不可强制绕过；
归档失败必须根据命令直接输出的 OpenSpec 错误修复制品后重试。

检查状态、证据或追踪结构时，按需阅读：

- `skills/sppl/reference/state-schema.md`
- `skills/sppl/reference/evidence-contract.md`
- `skills/sppl/reference/trace-events.md`
- `skills/sppl/reference/codebase-map-contract.md`
- `skills/sppl/reference/pattern-map-contract.md`
- `skills/sppl/reference/orchestration-policy.md`
- `skills/sppl/CHANGELOG.md`

## 停止条件（Stop Conditions）

仅列**跨阶段反模式**（QGame 实测 Agent 常犯、且 CLI 拦不住的行为选择）。`guard` / `set-phase` 失败 → 按 stderr 修复；禁止 Agent 擅自 `--force-with-reason`（须用户本轮授权 + `--user-confirmed`）。各 phase 另有少量本阶段条目，见对应 `sppl-*` skill。

| 触发条件 | 修复动作 |
|---|---|
| 未读 `.sppl/state.yaml` 就写生产代码，或 full 在 prepare 前编码 | 先恢复状态；full 调用 `sppl-prepare` |
| 手改 `.sppl/state.yaml` 的 `phase` / `gates.*` / `artifacts.*` / 任务结果 | 用 `<sppl> state set-phase` / `state set`；任务结果写入 `task-gates.yaml` |
| 手改 `verification.e2e.*` / `configuration.status`（非 design） | 禁止；e2e 不可用 → `e2e_snapshot_status=blocked`，不改 `required` |
| 手写 `trace.jsonl`、发明事件名、直接写 `phase_enter`/`phase_exit` | 仅用 `<sppl> state trace` 与 `trace-events.md` 白名单 |
| 删除或 `--force` 重建 `.sppl/state.yaml` / `.sppl/trace.jsonl`；`init already exists` | 停止 init；读取现有状态并按 phase 路由 |
| `empty_shell: true` / `handoff_drift` / `design_contract_drift` | 按 `guard` 输出修复；须用户二选一，不得自动删目录 |
| 任务做完却停住（`build_exit_pending` / `verify_exit_pending`）或用户问「为什么停了」 | 立刻 `build-exit` 或 `verify-exit`，不要只解释 |
| 会话中断、上下文压缩或不确定完成度 | 先运行 `<sppl> status --root .`，按 `next_action` 恢复；禁止重新初始化或重做已通过任务 |
| 准备说“完成/通过/ready/done”但没有 fresh verification evidence | 按 `superpowers:verification-before-completion` 跑完并读输出；缺证据先补证据 |
| verify：`go test` 通过就想 archive；主 agent 自写评审；未查 agent 就 `@`/`TeamCreate` | 完整 `sppl-verify` + `verify-exit`；见 `verify-agent-mapping.md` |
| hotfix 跳过复现/证据；无 `clarification_needed` 却回 design | 走 `sppl-hotfix`；先记录澄清事件 |
| archive 前跳过 `scorecard`；手移归档目录或手补 `done` | 用 `<sppl> archive` 闭环，勿跳过 validate |

## 设计模型（Design Model）

SPPL 组合了以下技能设计模式。维护或评审子技能结构时参考。

- **Pipeline**（`sppl`、`sppl-prepare`、`sppl-archive`）：有序阶段；使用各阶段专用退出命令，不要跳过步骤。
- **Reviewer**（`sppl-verify`）：根据 `task-gates.yaml`、规格说明和 `review-policy.md` 评估发现，将失败路由回构建阶段。
- **Inversion**（`sppl-design`）：推进前要求用户显式确认；不要假定对话历史已经足够。
- **Generator**（`sppl-prepare`、`sppl-archive`）：生成固定结构制品（`prepare.md`、`task-gates.yaml`、`run-summary.yaml`），并通过 JSON Schema 验证。
- **Tool Wrapper**（所有子技能）：状态变更必须通过 SPPL 工具完成，避免手动编辑阶段、门控或 trace 事件。

硬性约定来自：阶段专用退出命令、`sppl_guard.py` 预审、`sppl_state.py set-phase` 退出前置条件、`state validate` 的 JSON Schema、`trace` 事件白名单。子 skill 不重复列举校验项。

## 参考资料（References）

- 运行时契约：`skills/sppl/reference/runtime-contract.md`
- 委托策略：`skills/sppl/reference/delegation-policy.md`
- 状态结构：`skills/sppl/reference/state-schema.md`
- 证据契约：`skills/sppl/reference/evidence-contract.md`
- 追踪事件：`skills/sppl/reference/trace-events.md`
- 代码库地图：`skills/sppl/reference/codebase-map-contract.md`
- 深层模式复用：`skills/sppl/reference/pattern-map-contract.md`
- 主控与执行分工：`skills/sppl/reference/orchestration-policy.md`
