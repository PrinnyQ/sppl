---
name: sppl-tweak
description: 当活动的SPPL变更使用微调（tweak）工作流，且必须在SPPL门控下完成无行为变化的小型文案、配置值、文档、提示词或外观微调时使用。
---

# SPPL Tweak

## 工具与硬约束

在创建或修改任何文件前，先定位根 SPPL CLI。CodeBuddy 项目安装的首选路径为：

```powershell
$env:SPPL_SCRIPT = ".codebuddy/skills/sppl/scripts/sppl.py"
python $env:SPPL_SCRIPT --help
```

若该路径不存在，按根 `sppl` 的工具契约搜索 `sppl/scripts/sppl.py`；仍找不到则停止。
下文 `<sppl>` 均表示 `python "$SPPL_SCRIPT"`。不得手写或直接编辑
`.sppl/state.yaml`、`.sppl/trace.jsonl`、phase/gates/artifacts，不得创建
`trace.yaml`，不得手动移动目录完成归档；只能使用 `<sppl>` 命令。

## 适用条件

- 不新增 capability，不改变行为、API、schema、架构或依赖。
- 仅调整文案、文档、提示词、样式细节或既有配置值。
- 范围通常不超过 3 个任务、4 个文件；触发升级条件时转 full 或 hotfix。

## 契约

- 阶段：`open -> build -> verify -> archive -> done`。
- OpenSpec/OPSX 拥有 `proposal.md` 和 `tasks.md`；需要 delta spec 时升级。
- `execution.build_mode=executing-plans`，`execution.tdd_policy=exempt-with-reason`。
- Tweak 特有硬证据：`no-behavior-change-confirmed`。

## 连续执行

调用后自动走完 open、build、verify、archive；除非触发升级、阻塞或需要用户澄清，不在阶段之间等待确认。

## 步骤

1. 若 `.sppl/state.yaml` 已存在，不要 `state init`、不要 `--force`、不要删除状态文件。读取 phase；若仍为 `open`，跳过步骤 2 和 3，从缺失的 open 证据或 task-gates 继续；若已不是 `open`，立即停止本 skill，由路由器按 phase 调用 `sppl-build`、`sppl-verify` 或后续 skill。

```bash
<sppl> state get --state openspec/changes/<name>/.sppl/state.yaml phase
```

2. 调用 OPSX/OpenSpec 创建最小变更：`proposal.md` 写目标、范围和无行为变化意图；`tasks.md` 不超过 3 项。如需要 delta spec，停止 tweak 并升级。
3. 初始化并记录委托：

```bash
<sppl> state init --change-dir openspec/changes/<name> --change-name <name> --workflow tweak
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=openspec-delegation --data artifact=proposal.md,tasks.md
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=no-behavior-change-intent --data artifact=proposal.md
```

4. 写 `task-gates.yaml`，设置 tweak 默认值并进入 build。最小结构：

```yaml
tasks:
  - id: T1
    source: openspec/changes/<name>/tasks.md#1
    description: Apply the behavior-neutral tweak
    required_evidence:
      - type: file
        path: <changed-file>
    completion_rule: all_evidence_present
task_results: []
```

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.isolation <branch|worktree>
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.build_mode executing-plans
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.tdd_policy exempt-with-reason
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml change.base_ref "$(git rev-parse --verify HEAD)"
<sppl> state validate --file openspec/changes/<name>/.sppl/task-gates.yaml --schema skills/sppl/schemas/task-gates-yaml.schema.json
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to build
```

5. 修改前运行 `git status --short`，归因已有改动；不覆盖未归因用户改动。按 `tasks.md` 应用 tweak，每个通过的 `task-gates.yaml.task_results[]` 必须有 observed/verified 证据；记录成功 `command_run`。相关提交使用 `tweak: <short>`，只包含 tweak diff；不提交则在 evidence 写理由。
6. 推进并立即调用 verify：

```bash
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to verify
```

`sppl-verify` 必须在确认 diff 未改变行为、API、schema、依赖或验收场景后记录：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event evidence_added --data type=no-behavior-change-confirmed --data artifact=verification-report.md
```

> **REQUIRED NEXT SKILL：** 调用 `sppl-verify`。通过后它会进入 `sppl-archive`。

## 升级条件

- 需要 delta spec，或验收场景/行为/API/schema/依赖发生变化。
- 配置 key 新增或删除，而非仅调整既有值。
- 改动涉及 5+ 文件、跨模块协调，或需要复杂测试。
- verify 发现 P0/BLOCKER 或无 justification 的 P1/GAP 行为问题。

升级时停止 tweak：缺陷修复转 hotfix；能力、设计或接口变化转 full。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。

| 触发条件 | 动作 |
|---|---|
| 发现行为/API/schema 变化或需要 delta spec | 停止 tweak，转 hotfix 或 full |
