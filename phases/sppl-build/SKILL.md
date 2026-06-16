---
name: sppl-build
description: 当 SPPL 变更处于 build 阶段时使用：按 prepare/task gates 执行实现、记录证据、运行验证命令，然后进入 verify。
---

# SPPL Build

## 入口条件

- `phase == build`。
- full workflow 已通过 prepare；hotfix/tweak 已有轻量 `task-gates.yaml`。
- `task-gates.yaml` 存在，`execution.build_mode` 已确定。

## 步骤

1. 读取 `.sppl/state.yaml`、`tasks.md`、`.sppl/task-gates.yaml`；full workflow 还要读取 `prepare.md`、锁定的 `.sppl/patterns.md` 和 `.sppl/design-snapshot.yaml` 的 `architecture` 块。先运行 `sppl audit` 确认 pattern SHA 和任务引用未漂移。实现应对齐 assignment、reuse 路径或 `new_abstractions`；需要改变文件级对标时回 prepare，需要改变架构决策时回 design。
2. full workflow 先确认工作区隔离已生效：
   - `execution.isolation=branch`：确认已在实现分支上。
   - `execution.isolation=worktree`：确认当前目录是目标 worktree，且状态/计划文件可访问。

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase build --event evidence_added --data type=workspace-isolation-confirmed --data artifact=.sppl/state.yaml --data mode=<branch|worktree>
```

3. 按 `execution.build_mode` 加载一个执行技能：
   - `subagent-driven-development`
   - `executing-plans`
4. 若使用 `subagent-driven-development`，遵循该 skill 的原生 subagent 调度，并执行 `skills/sppl/reference/orchestration-policy.md`：
   - 主控只派发、沟通、门控和整合共享状态，不写业务实现。
   - 每个 Worker 只接收一个紧凑任务包：验收条件、允许修改范围、pattern assignment、接口、测试和质量重点。
   - Worker 不得修改 `.sppl/state.yaml`、`tasks.md`、`task-gates.yaml` 或设计制品，只返回修改文件、命令/退出码、证据、偏差和风险。
   - 并行任务必须拥有不重叠的修改范围。
   - 宿主不支持执行子代理时，在写代码前回 prepare，将 build mode 改为 `executing-plans`，在 `prepare.md` 记录能力缺失与用户确认，再重新进入 build；禁止保持 subagent 模式却由主控实现。
5. 触及行为或新代码时加载 `test-driven-development`；修复 bug、测试失败或异常行为前加载 `systematic-debugging`。`tdd_policy=exempt-with-reason` 时按 prepare 理由执行。
6. 逐项执行 `tasks.md`。每项任务都遵循：
   - 开始任务前写恢复点：

```bash
<sppl> state checkpoint --state openspec/changes/<name>/.sppl/state.yaml --task-id <id> --status in-progress --note "<current step>"
```

   - 遇到环境、依赖或需求阻塞时，将同一任务更新为 `status=blocked` 并写明
     `--note`；不要仅在对话中说明。
   - 在 `task-gates.yaml.task_results[]` 记录 `status` 和证据；每个 pass 至少一个 `observed` 或 `verified` evidence。
   - 同步勾选 `tasks.md`。
   - 倾向于按任务提交；不提交则在 evidence 写理由。
   - 完成共享状态更新后写 `status=completed`；checkpoint 只能通过
     `<sppl> state checkpoint` 更新，不要手写 `.sppl/build-checkpoint.yaml`。
7. 运行必要的 build/test/lint，并记录成功命令。若 `verification.e2e.required=true`，必须按 `design-snapshot.yaml.e2e.execution_standard` 和 `verification.e2e.command` 执行 e2e；成功命令写入 `command_run`，相关任务的 `task-gates.yaml.task_results[].evidence` 写入 `type: e2e_test`，否则不得进入 verify：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase build --event command_run --actor <main|subagent:executor> --data command="<cmd>" --data exit_code=0
```

声明 `level: verified` 的 test/e2e/integration evidence 必须同时记录 `command`、机器报告 `format`、原始 `output_ref`、文件 `sha256`、`exit_code: 0`、当前 `head_ref` 和 `collected_at`。报告必须可解析且无失败；报告变化、业务实现前进或实现工作区仍有未提交改动时必须重跑并更新证据。

禁止手工拼接上述字段。先提交业务实现，再使用原子命令运行测试并更新
`task-gates.yaml` / trace，例如：

```bash
<sppl> evidence run --state openspec/changes/<name>/.sppl/state.yaml --task-id T1 --type test --format go-test-json --output openspec/changes/<name>/.sppl/evidence/T1-go-test.json --mark-pass -- go test -json ./path/to/package
```

`required_evidence.command` 必须与 `--` 后命令的规范化字符串一致。命令拒绝未提交的实现改动，
并把报告固定在仓库内 `.sppl/evidence/`。随后只提交 OpenSpec/SPPL 元数据不会使证据失效；
业务实现发生变化仍会被 freshness gate 拦截。

`go-test-json` 必须使用 `go test -json ...`；工具会在执行测试前拒绝缺少
`-json` 的命令。文件、diff 和普通命令证据不要手写 task result 或 trace，使用：

```bash
<sppl> evidence observe --state openspec/changes/<name>/.sppl/state.yaml --task-id T2 --type file --path apps/example/config.go --mark-pass
<sppl> evidence observe --state openspec/changes/<name>/.sppl/state.yaml --task-id T3 --type diff --path apps/example/config.go --mark-pass
<sppl> evidence observe --state openspec/changes/<name>/.sppl/state.yaml --task-id T4 --type command --mark-pass -- go vet ./apps/example/...
```

`file` 读取当前提交，`diff` 比较 `change.base_ref..HEAD`；三种模式都会原子写入
成功 `command_run` 和 task evidence。

若 `openspec/project-gates.yaml` 启用 `application_assembly.required=true`，逐条完成 `critical_paths`：composition root 必须存在，列出的 verification task 必须通过，并包含 fresh verified `integration_test` 或 `e2e_test` evidence。

8. 失败任务必须成对记录：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase build --event task_failed --data task_id=<id> --data reason="<short>"
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase build --event task_recovered --data task_id=<id>
```

9. 范围漂移处理：
   - 需求/验收/边界不清：`clarification_needed` 后 `set-phase --to design --no-pass`。
   - 计划拆分、任务粒度、build_mode 不合适：`set-phase --to prepare --no-pass`。
   - 新 capability 或超出原任务一半以上：停止，创建新 change。
10. 恢复上下文时先运行 `<sppl> status --state
    openspec/changes/<name>/.sppl/state.yaml`，再按其 `next_action` 继续。诊断依据仍是
    `.sppl/state.yaml`、`tasks.md`、`.sppl/task-gates.yaml`、`.sppl/trace.jsonl`、工作区和
    `.sppl/build-checkpoint.yaml`；full workflow 另读 `prepare.md`。只继续首个
    未完成任务，不重复已通过任务。
11. `workflow: hotfix` 时，进入 verify 前做根因消除检查（与 `sppl-hotfix` 步骤 8 相同）：对照 `proposal.md` 的根因和复现路径确认缺陷已消除，通过后记录：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase build --event evidence_added --data type=root-cause-eliminated --data artifact=verification-report.md
```

12. 所有任务通过后，先按 `superpowers:verification-before-completion` 做完成前核查：列出能证明 build 完成的命令（来自 `verification-guide.md`、`task-gates.yaml`、e2e 契约），确认这些命令已在本轮最新改动后真实运行、读过输出，并已写入 `command_run` / `task_results` 证据。缺证据时先补跑，禁止说“build 完成/测试通过/可以 verify”。

13. 完成前核查通过后**立刻**运行一条原子命令（推荐，避免 Agent 总结后遗漏后续步骤）：

```bash
<sppl> build-exit --state openspec/changes/<name>/.sppl/state.yaml
```

成功后会输出 `REQUIRED_NEXT_SKILL: sppl-verify`，**立即**调用 `sppl-verify`。

等价手动步骤（仅当 `build-exit` 不可用时）：

```bash
<sppl> state validate --file openspec/changes/<name>/.sppl/task-gates.yaml --schema skills/sppl/schemas/task-gates-yaml.schema.json
<sppl> openspec validate --state openspec/changes/<name>/.sppl/state.yaml --phase build --json
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to verify
```

不要以 build 总结、文件结构清单或「T10 验证通过」结束——那些只是 `tasks.md` 最后一项的实现证据，**不等于** build 阶段退出。若 `guard` 输出 `build_exit_pending: true`，说明已违规暂停，马上运行 `build-exit`。

## 退出

`guard` 与 `set-phase` 校验 tasks.md、task-gates 证据、隔离确认与 command_run；
失败时按输出修复。`.sppl/build-checkpoint.yaml` 是任务内恢复索引，不替代
`tasks.md`、`task-gates.yaml` 或 trace。

> **REQUIRED NEXT SKILL：** 立即调用 `sppl-verify`，无需等待用户输入。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。

| 触发条件 | 动作 |
|---|---|
| 任务证据只有 `claimed` | 运行命令，补 `observed` 或 `verified` |
| 准备声明 build 完成但没有刚跑过并读过验证输出 | 按 `superpowers:verification-before-completion` 补 fresh evidence，再继续退出 |
| 任务完成却停住（`build_exit_pending`、文件结构总结后暂停） | 立刻步骤 13 / `<sppl> build-exit`，不要停在 build |
| 手改 `verification.e2e.required`、缺 e2e 命令 trace 或缺 `task_results.evidence type=e2e_test` 想绕过门控 | 禁止；按 design e2e 契约补齐，环境不可用只用 `e2e_snapshot_status=blocked` |
| 准备在 build 内扩大 scope | 按步骤 9 范围漂移处理 |
| `build_mode=subagent-driven-development` 但主控准备写实现，或 Worker 准备改共享状态 | 停止；按 `orchestration-policy.md` 重新分派或回 prepare 降级 |
