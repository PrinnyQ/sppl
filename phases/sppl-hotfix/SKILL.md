---
name: sppl-hotfix
description: 当活动的SPPL变更使用热修复（hotfix）工作流，且必须在SPPL门控下完成有界缺陷修复、复现、根因消除、验证和归档时使用。
---

# SPPL Hotfix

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

- 修复已有行为缺陷，不新增 capability。
- 无公共 API、schema、架构或依赖变更。
- 范围通常不超过 2 个文件；触发升级条件时转 full。

## 契约

- 阶段：`open -> build -> verify -> archive -> done`。
- OpenSpec/OPSX 拥有 `proposal.md`、`tasks.md` 和必要 delta spec。
- Superpowers `systematic-debugging` 用于根因分析。
- Hotfix 特有硬证据：`root-cause-eliminated`。

## 连续执行

调用后自动走完 open、build、verify、archive；除非触发升级、阻塞或需要用户澄清，不在阶段之间等待确认。

## 步骤

1. 若 `.sppl/state.yaml` 已存在，不要 `state init`、不要 `--force`、不要删除状态文件。读取 phase；若仍为 `open`，跳过步骤 2 和 3，从缺失的 open 证据或 task-gates 继续；若已不是 `open`，立即停止本 skill，由路由器按 phase 调用 `sppl-build`、`sppl-verify` 或后续 skill。

```bash
<sppl> state get --state openspec/changes/<name>/.sppl/state.yaml phase
```

2. 调用 OPSX/OpenSpec 创建聚焦变更：`proposal.md` 写缺陷、复现、根因假设和修复目标；`tasks.md` 写最小任务。如修复改变验收场景，补 delta spec。
3. 初始化并记录委托：

```bash
<sppl> state init --change-dir openspec/changes/<name> --change-name <name> --workflow hotfix
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=openspec-delegation --data artifact=proposal.md,tasks.md
```

4. 复现缺陷，或记录不可复现理由；写入 open 阶段 trace evidence：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=bug-reproduction --data artifact=proposal.md
# 或不可复现但有替代证据时：
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=reproduction-impossible --data artifact=proposal.md
```

5. 加载 `superpowers:systematic-debugging`，定位根因；不得跳过后直接猜修。
6. 写 `task-gates.yaml`，设置 hotfix 默认值并进入 build。最小结构：

```yaml
tasks:
  - id: T1
    source: openspec/changes/<name>/tasks.md#1
    description: Reproduce and fix the bounded defect
    required_evidence:
      - type: test
        command: <reproduction-or-regression-command>
    completion_rule: all_evidence_present
task_results: []
```

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.isolation <branch|worktree>
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.build_mode executing-plans
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.tdd_policy characterization
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml change.base_ref "$(git rev-parse --verify HEAD)"
<sppl> state validate --file openspec/changes/<name>/.sppl/task-gates.yaml --schema skills/sppl/schemas/task-gates-yaml.schema.json
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to build
```

7. 修改前运行 `git status --short`，归因已有改动；不覆盖未归因用户改动。按 `tasks.md` 修复，每个通过的 `task-gates.yaml.task_results[]` 必须有 observed/verified 证据；记录成功 `command_run`。相关提交使用 `fix: <short>`，只包含 hotfix diff；不提交则在 evidence 写理由。
8. 根因消除检查：对照 `proposal.md` 的根因和复现路径确认问题已消除；通过后记录：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase build --event evidence_added --data type=root-cause-eliminated --data artifact=verification-report.md
```

9. 推进并立即调用 verify：

```bash
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to verify
```

> **REQUIRED NEXT SKILL：** 调用 `sppl-verify`。通过后它会进入 `sppl-archive`。

## 升级条件

- 改动涉及 3+ 文件。
- 需要架构、schema、公共 API 或依赖变更。
- 根因检查发现跨模块或设计问题。
- 无法复现且没有可验证的替代证据。

升级时停止 hotfix，补齐 full workflow 所需设计/prepare 制品。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。

| 触发条件 | 动作 |
|---|---|
| 根 SPPL CLI 未定位，或准备手写 state/trace/归档目录 | 停止；先完成工具 bootstrap，所有状态与归档只走 `<sppl>` |
| 未复现且无 `reproduction-impossible` 证据 | 停止，不得编码 |
| 触发升级条件（见上文） | 停止 hotfix，转 full workflow |
