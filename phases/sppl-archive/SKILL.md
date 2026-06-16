---
name: sppl-archive
description: 当活动的SPPL变更处于归档（archive）阶段，且必须在SPPL门控下完成归档制品、最终检查及OpenSpec归档执行时使用。
---

# SPPL Archive

## 工具

- 使用根 `sppl` 定义的 `<sppl>`。
- Schemas: `skills/sppl/schemas/`
- 参考文档: `skills/sppl/reference/trace-events.md`（成本/鲁棒性推导规则）。

## 入口条件

- Verify 门控通过（`gates.verify == passed`）。
- `verification-report.md`、`review-report.md` 和 `maintainability-report.md` 均存在。
- 执行 `set-phase --to archive` 后 `phase` 为 `archive`。

## 步骤

1. 验证 `verification-report.md`、`review-report.md` 和 `maintainability-report.md` 存在。
2. 生成并验证 `run-summary.yaml`：

```bash
<sppl> summary --state openspec/changes/<name>/.sppl/state.yaml --out openspec/changes/<name>/.sppl/run-summary.yaml --update-state
<sppl> state validate --file openspec/changes/<name>/.sppl/run-summary.yaml --schema skills/sppl/schemas/run-summary-yaml.schema.json
```

`sppl_summary.py` 从 `trace.jsonl`、`.sppl/state.yaml` 和 `task-gates.yaml` 推导命令数、review loop、失败/恢复数量、任务成功状态和 evidence 文件列表；不要手工拼装 summary 字段。
3. 确认 `artifacts.run_summary` 已更新。
4. 使用 `<sppl> score --state <path> --out openspec/changes/<name>/.sppl/scorecard.yaml --update-state` 生成 `scorecard.yaml`；使用 `<sppl> state validate --file scorecard.yaml --schema skills/sppl/schemas/scorecard-yaml.schema.json` 进行验证。
5. 确认阻塞性简化问题已解决或已附理由延迟处理。
6. 处理实现归宿并记录 evidence：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase archive --event evidence_added --data type=implementation-branch-handled --data artifact=run-summary.yaml --data outcome=<merged|pr-created|kept-with-reason|worktree-removed>
```

`execution.isolation=branch` 需 merged、pr-created 或 kept-with-reason；`worktree` 需 worktree-removed 或 kept-with-reason。

7. 按 `superpowers:verification-before-completion` 做归档前核查：确认 summary/scorecard schema 校验输出已读、实现归宿证据已记录、没有准备跳过 OpenSpec validate/archive；缺证据时不得声明 done、merged 或 ready。

8. 执行归档闭环：

```bash
<sppl> archive --state openspec/changes/<name>/.sppl/state.yaml
```

该命令按固定顺序执行：验证 summary/scorecard，运行 `openspec archive <name> -y`，定位归档后的 state，重写 artifact/handoff 物理路径，记录 `command_run`，执行终态前 `audit --strict`，再 `set-phase --to done`，最后复跑终态 strict audit。任一审计失败均返回非零；终态前失败时保持 `phase=archive`。不要手动传 `--skip-specs` 或 `--no-validate`。

## 退出

`<sppl> archive` 闭环执行 summary/scorecard 校验、`openspec archive`、路径改写与 `set-phase --to done`；勿手动移动目录或跳过 validate。失败时按命令输出修复。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。

| 触发条件 | 动作 |
|---|---|
| 实现分支/worktree 归宿未处理 | 先处理或记录 `implementation-branch-handled` |
| 企图跳过 `openspec archive` validate 或手移目录 / 手补 `done` | 只用 `<sppl> archive` 闭环 |
| 准备声明 done/merged/ready 但未读 fresh summary/scorecard/archive 输出 | 按 `superpowers:verification-before-completion` 补核查，再执行闭环 |
