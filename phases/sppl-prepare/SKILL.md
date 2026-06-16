---
name: sppl-prepare
description: 当一个活跃的 SPPL 变更处于 prepare 阶段时使用，必须在 SPPL 门控下完成执行计划、验证指南、任务门控、环境基线和构建策略。
---

# SPPL Prepare

## 入口条件

- Design 门控已通过。
- OpenSpec 产物存在。
- 用户已确认 design 阶段输出。

## 步骤

1. 先记录当前 `HEAD`：

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml change.base_ref <git-rev-parse-HEAD>
```

2. 读取 `design-snapshot.yaml.architecture` 和 `.sppl/codebase/`。按
   `skills/sppl/reference/pattern-map-contract.md` 派发初始
   `sppl-pattern-mapper`：
   - `reviewed`：生成 `required: true` 的初始 assignments。
   - `not-applicable`：生成 `required: false` 的轻量 `patterns.md`，理由直接来自设计快照。
   - 子代理不可用时，主控可按同一只读分析契约串行完成。
3. 加载 `superpowers:writing-plans`，输入 OpenSpec 产物、handoff、closed
   clarifications、design doc、`design-snapshot.yaml.e2e`、代码库地图和初始
   `patterns.md`。不可用则停止。
4. 根据计划目标文件再次派发 `sppl-pattern-mapper` 做定向补充，只补新增或变化
   的目标，不改变已有 assignment id 的含义。
5. 生成 `prepare.md`、`verification-guide.md` 和覆盖所有 `tasks.md` 项的
   `task-gates.yaml`。计算最终 `patterns.md` SHA-256，写入
   `pattern_map.path/sha256/required`；每个任务写 `pattern_refs` 或
   `pattern_not_applicable_reason`。随后验证
   `skills/sppl/schemas/task-gates-yaml.schema.json`；最终 guard 会进一步检查
   assignment 交叉引用和 SHA。pattern 缺失、引用无效或 SHA 漂移时留在 prepare 修复。

   If pattern-map YAML repair is consuming time, scaffold the file and task-gate references first:

   ```bash
   <sppl> artifact patterns --state openspec/changes/<name>/.sppl/state.yaml
   ```

   The scaffold is not completion evidence. `SPPL_TODO` placeholders are rejected by the prepare gate.

6. 若 design 要求 e2e，`verification-guide.md` 必须写明 e2e level、环境准备、
   命令、通过标准；`task-gates.yaml` 必须为相关任务预留 `e2e_test` 证据。
   读取或创建 `openspec/project-gates.yaml`。配置所有权或 e2e 环境未知、或与
   E2E Verification Contract 不一致时，记录 `clarification_needed` 并
   `set-phase --to design --no-pass`。
7. 运行 doctor 写入 baseline：

```bash
<sppl> doctor --state openspec/changes/<name>/.sppl/state.yaml --check-forbidden --snapshot --out openspec/changes/<name>/.sppl/baseline-snapshot.yaml --update-state
```

8. 验证 `task-gates.yaml` 和 `baseline-snapshot.yaml` schema。
9. 按 `skills/sppl/reference/orchestration-policy.md` 推荐并让用户确认执行策略，然后记录：
   - `execution.isolation`: `branch` 或 `worktree`
   - `execution.build_mode`: 任务数 >= 3、跨模块、>20 分钟或有 `independent: true` 时推荐 `subagent-driven-development`，否则推荐 `executing-plans`
   - `execution.tdd_policy`

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.isolation <branch|worktree>
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.build_mode <subagent-driven-development|executing-plans>
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml execution.tdd_policy <strict|characterization|exempt-with-reason>
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase prepare --event evidence_added --data type=build-mode-confirmation --data artifact=prepare.md
```

在 `prepare.md` 简短记录推荐理由和用户确认结果。

10. 记录计划委托证据：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase prepare --event evidence_added --data type=superpowers-writing-plans --data artifact=prepare.md
```

11. 如果计划暴露需求歧义，记录 `clarification_needed` 并返回 design；如果只是计划歧义，留在 prepare 修正。
12. 运行 guard，**仅当退出码为 0** 时进入 build：

```bash
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to build
```

`guard` 失败（含 `handoff_drift`）时：

1. **不要**在 prepare 重跑 `handoff --mode design`（那是 design 步骤 7 的职责；prepare 重跑也治不好 prepare 期间对 `tasks.md` 等的继续修改）。
2. 读 `handoff_drift:` 逐文件列表，确认是哪些 design 制品变了。
3. `set-phase --to design --no-pass`，在 design 稳定制品后执行 `handoff --update-state`，再 `set-phase --to prepare` 重做 prepare。
4. 若 `openspec_path:` 警告主树 `openspec/specs/` 已有 spec 但 `changes/<name>/specs/` 为空：把 delta 移入变更目录，或 revert 主树 spec，不要带着错误路径继续。

禁止 Agent 自行使用 `--force-with-reason`；仅当用户在本轮明确要求强制推进时才可 `--force-with-reason "<reason>" --user-confirmed`。

## 退出

`guard` 与 `set-phase` 校验 prepare 制品、执行字段、baseline、e2e 快照与委托证据；失败时按输出修复。

> **REQUIRED NEXT SKILL：** `guard` 退出码为 0 后，立即调用 `sppl-build`，无需等待用户输入。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。

| 触发条件 | 动作 |
|---|---|
| 准备写实现代码 | 立即调用 `sppl-build`，不要停在 prepare |
| 未调用 `superpowers:writing-plans` 或用户未确认 isolation/build_mode | 停止；确认后记录 `build-mode-confirmation` |
| `patterns.md` 缺失、任务没有 pattern 引用/不适用理由或 SHA 漂移 | 留在 prepare，按 `pattern-map-contract.md` 修复并重新锁定 |
| e2e 环境/命令/通过标准未从 design 契约展开到 `verification-guide.md` / `task-gates.yaml` | 补齐 prepare 制品；需求歧义则 `clarification_needed` 回 design |
| `handoff_drift` | 回 design 稳定 handoff，不要在 prepare 重跑 handoff |
