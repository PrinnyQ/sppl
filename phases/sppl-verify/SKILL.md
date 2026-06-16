---
name: sppl-verify
description: 当 SPPL 变更处于 verify 阶段时使用：验证任务、spec、评审和报告；失败按规则返回，成功进入 archive。
---

# SPPL Verify

## 入口条件

- `phase == verify`；`tasks.md` 全 `[x]`；`task-gates.yaml` 全 `pass` 且证据含 `observed` 或 `verified`。

## 步骤

1. **预检**

```bash
<sppl> audit --state openspec/changes/<name>/.sppl/state.yaml
```

2. **工作区**：实现/测试/spec/tasks/design 有未提交改动 → `return_to_build` + `set-phase --to build --no-pass`（verify 报告草稿可留）。
3. **OpenSpec 终检**

```bash
<sppl> openspec validate --state openspec/changes/<name>/.sppl/state.yaml --phase verify --json
```

4. **只读 subagent 评审** — 规则见 `skills/sppl/reference/verify-agent-mapping.md`（发现 → 映射 → 派发；raw 写入 `.sppl/subagents/<role>.md`）。默认使用一次 bundled read-only dispatch 覆盖四个逻辑 role；仅高风险或显式 specialist mapping 时拆分派发。主 agent 不得自审；禁止未扫描 agent 就 `@<SPPL-role>` / `TeamCreate`。findings 表格只写真实问题，检查通过/符合规范/无需处理的观察写在表格外。maintainability reviewer 必须同时读取锁定的 `.sppl/patterns.md` 和 `skills/sppl/reference/pattern-map-contract.md`，核对实现是否遵循 assignment 和 architecture reuse decisions。
5. **组装报告与 trace** — 运行 `<sppl> review assemble --state <path>`；工具生成三份报告、链接制品、采集 findings，并按固定顺序记录四个逻辑 role。P0/P1 按 policy 返工；P2/P3 只记录，本轮不得修改实现或返回 build。
6. **检查组装结果** — 确认三份报告、四份 raw 输出和结构化 findings 均存在；`verification-pass` 仅由 `verify-exit` 写入。
8. **失败** → `return_to_build` + `set-phase --to build --no-pass`。
9. **完成前核查** — 按 `superpowers:verification-before-completion` 逐项确认：`audit` / OpenSpec validate 已读输出，subagent raw 输出存在且 trace actor/artifact 正确，三份报告已链接，失败路由已处理。缺任何一项时不得说 verify 通过，不得 archive。

10. **退出**

```bash
<sppl> verify-exit --state openspec/changes/<name>/.sppl/state.yaml
```

`go test`/lint 通过 ≠ verify 完成。`verify_exit_pending` → 立刻 `verify-exit`，不要总结后暂停。

## 分支

- `review.cross_model.enabled=true`：设 `review.cross_model.reviewer_model`，记录 `cross-model-review`。
- `workflow=tweak`：记录 `no-behavior-change-confirmed`（见 `verify-agent-mapping.md`）。

## 退出

`verify-exit` 成功后立即调用 `sppl-archive`。门控细节由 `guard` / `set-phase` 执行，见根 `sppl` 停止条件。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。失败路由见 `review-policy.md` § Failure Routing。

| 触发 | 动作 |
|---|---|
| spec 歧义 | 记录 `clarification_needed`，返回 design |
| subagent 不可用 | 停止并向用户确认，禁止主 agent 自审 |
| 未查项目 agent 就 `@<SPPL-role>` / `TeamCreate` | 先走 `verify-agent-mapping.md` 发现与映射 |
| trace 用 `actor=main`、artifact 指向最终报告，或以 `verify_ritual`/手写通过替代 raw subagent 输出 | 停止；补齐 raw 输出，trace 必须用 `actor=subagent:<role>` + `.sppl/subagents/<role>.md` |
| Agent 准备自行传 `review resolve --user-confirmed` | 停止；只有用户在当前 verify 周期明确批准该 finding 变为 non-goal 时才可使用，不得从设计确认或已有 non-goal 推断 |
| 准备声明 verify 通过但未重新核对 fresh evidence / raw reports / `verify-exit` 输出 | 按 `superpowers:verification-before-completion` 补核查；缺证据则返回 build 或运行 `review assemble` |
| P2/RISK 或 P3/NIT finding | 记录后继续 verify；除非用户明确要求本轮 polish，否则不得修改实现或返回 build |
