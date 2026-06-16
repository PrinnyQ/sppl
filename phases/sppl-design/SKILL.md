---
name: sppl-design
description: 当 SPPL 变更处于 design 阶段时使用：运行 brainstorming/review，定稿 OPSX 产物，生成 handoff，然后进入 prepare。
---

# SPPL Design

## 工具

使用根 `sppl` 定义的 `<sppl>`。

## 入口条件

- Open 门控已通过。
- `proposal.md` 存在。
- 若 `exploration.md` 存在，必须读取作为 brainstorming 输入。

## 步骤

在 pre-design handoff 前读取 `.sppl/codebase/ARCHITECTURE.md` 和
`.sppl/codebase/STRUCTURE.md`（存在时）；涉及技术栈、集成、测试或质量风险时再按需
读取其他地图文档。地图是项目认知输入，不替代 OpenSpec 变更制品。

### 1. Pre-design handoff

```bash
<sppl> handoff --state openspec/changes/<name>/.sppl/state.yaml --mode pre-design
```

生成 `.sppl/handoff/pre-design-context.json` 和 `.md`，作为 brainstorming 输入。

### 2. Brainstorming

立即加载 `superpowers:brainstorming`，输入 `.sppl/handoff/pre-design-context.md`、`.json` 和变更名。按 `skills/sppl/reference/layered-inquiry.md` 关闭 L0-L5；每层至少一项。

技术路径/方案对比（L2）必须优先选择项目已有的库、模块、接口和设计模式；只有现有方案明显不满足需求、会放大风险或成本更高时，才引入新依赖、新模块或新抽象，并在设计文档或澄清项中记录理由。

Brainstorming 必须追加一项 **E2E Verification Contract**（建议 `L4.E2E`，即使结论是不需要 e2e 也要关闭此项）：本任务需要什么程度的 e2e（`none` / `smoke` / `critical-path` / `full-flow` / `external-system`）、覆盖哪些用户路径或端到端场景、达到该 e2e 需要哪些服务/fixtures/数据/凭据，以及 build 阶段的执行命令、通过标准和证据标准。若判定 `none`，必须写清为什么单元/集成/静态检查足够。

将歧义写入 `clarifications.md`。格式：`- [resolved] L0.Q1: ...`。状态只能是 `resolved`、`assumption`、`non-goal`、`open` 或 `pending`；退出前不得保留 `open` / `pending`。

每个 `non-goal` 必须使用稳定编号（例如 `L3.NG1`），并同步成为 OpenSpec
`proposal.md` 的正式范围边界：

```markdown
## Non-Goals

- [L3.NG1] 不迁移历史数据
```

同一编号还必须写入 `design-snapshot.yaml.boundaries.non_goals`。Superpowers
设计文档和 `clarifications.md` 不能成为 Non-Goals 的唯一记录位置。

在定稿 OPSX 产物前，设置：

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml configuration.status <confirmed|not-applicable>
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml verification.e2e.required <true|false>
```

若 `verification.e2e.required=true`，同时设置 `verification.e2e.command`；否则设置 `verification.e2e.reason`。这些状态值必须来自已关闭的 E2E Verification Contract，不得在 design 退出前临时拍脑袋补值。

**e2e 环境暂不可用：** 仍可在 design 定 `required=true` + `command`；prepare 阶段 `doctor --snapshot` 会把 `environment.e2e_snapshot_status` 记为 `blocked`（允许进 build）。**禁止**在 build/verify 手改 `.sppl/state.yaml` 把 `required` 改为 false 来绕过。

### 3. Design review

生成 `openspec/changes/<name>/design-review.md`。默认主 agent 审查；跨模块、安全、数据、schema 或 e2e 关键变更，且 subagent 可用时，委托审查 subagent。

格式三段：Coverage、Adversarial、Blockers。检查 L0-L5 覆盖，以及边界、权限、配置、e2e、回滚、兼容性。Blockers 必须为 none；假设和 non-goal 写回 `clarifications.md`。

```bash
<sppl> state review-design --state openspec/changes/<name>/.sppl/state.yaml --artifact openspec/changes/<name>/design-review.md --coverage <passed|blocked> --adversarial <passed|blocked> --blockers <none|blocked> --reviewer <main|subagent>
```

该命令会自动写入 `evidence_added type=design-coverage-review` 和 `evidence_added type=design-adversarial-review`，不要再手动重复追加这两类 trace 事件。

### 4. 定稿 OPSX 产物

使用 `/opsx:proposal` 定稿 `proposal.md`、`tasks.md`、`design.md` 或 delta specs。
调用时把所有带稳定编号的 Non-Goals 作为输入，输出后核对 `proposal.md` 的
`## Non-Goals` 与 `design-snapshot.yaml.boundaries.non_goals` 编号一致。不要在
design 阶段写执行计划、`task-gates.yaml` 或环境基线。

**Delta spec 路径（重要）：** capability 的 `spec.md` 必须落在变更目录下：

```text
openspec/changes/<name>/specs/<capability>/spec.md
```

不要提前写入或 promote 到 `openspec/specs/`；主规格树只在 `openspec archive` 成功后由 OpenSpec 更新。handoff 锁只采集 `changes/<name>/specs/` 下的文件，主树上的 spec 不会进入锁，但会导致 Agent 误以为 design 已完成。

Delta requirement 使用 OpenSpec 原生格式，并把验收稳定 ID 放进标题或正文：

```markdown
## ADDED Requirements

### Requirement: [R1] Config exposes validation

Config MUST expose `Config.Validate() error`.

#### Scenario: Invalid config is rejected

- Given ...
- When ...
- Then ...
```

定稿后立即运行本地格式预检和原生严格校验，失败时在 design 修复，不要把格式问题拖到 build：

```bash
<sppl> openspec lint-delta --state openspec/changes/<name>/.sppl/state.yaml --phase design
<sppl> openspec validate --state openspec/changes/<name>/.sppl/state.yaml --phase design --json
```

### 5. 记录设计证据

确保设计文档位于 `docs/superpowers/specs/<date>-<name>-design.md`，然后用仓库相对路径记录：

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml artifacts.design_doc docs/superpowers/specs/<date>-<name>-design.md
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase design --event evidence_added --data type=superpowers-brainstorming --data artifact=docs/superpowers/specs/<date>-<name>-design.md
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase design --event evidence_added --data type=openspec-delegation --data artifact=proposal.md,tasks.md,specs
```

要求用户确认已关闭澄清项和 OPSX 产物后记录：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase design --event evidence_added --data type=user-confirmation --data artifact=design.md --data confirmed_at=<utc>
```

若 `.sppl/state.yaml.request.contract` 非空，brainstorming 前先读取锁定的
`.sppl/request.md` 和 `.sppl/request-contract.yaml`。对每条 requirement：

- 在 `required_in` 指定的 proposal、design doc、tasks、delta specs 中保留稳定 ID（如 `[R1]`）。
- 原样保留每个 `required_terms`，尤其是公开 API、类型名、方法名和“不允许”约束。
- 若存在 `allowed_paths`，proposal/design/tasks/plan 只能引用其中的仓库路径；发现需求需要越界时先回到用户澄清，不得自行扩项。
- 不得以“包装层过薄”“更符合架构”等理由把明确 API 要求迁移到其他类型；确需改变时必须回到用户澄清并更新外部验收契约。

`guard` 会机械检查请求/契约 SHA、requirement ID、必保留术语和路径范围；缺失或越界时不得进入 prepare。

### 6. Design snapshot

写入 `openspec/changes/<name>/.sppl/design-snapshot.yaml`，覆盖接口契约、副作用、风险标签、边界、配置、e2e、回滚、capability 映射与 **architecture 复用契约**；`layered_inquiry.levels` 必须为 L0-L5。`e2e` 必须包含 level、coverage、environment、execution_standard，并与 `.sppl/state.yaml` 中 `verification.e2e.*` 一致。

`architecture` 必须记录 L2 技术路径审查结果：至少列出一条 `existing_patterns_reviewed` 路径，或设 `review_status=not-applicable` 并附 `reason`；新增抽象写入 `new_abstractions` 并附 `reason`（可选 `path`）。优先引用代码库地图确认的真实路径。所有路径必须是仓库相对路径，禁止绝对路径和 `..`。契约细节见 `skills/sppl/reference/architecture-reuse-contract.md`。

If YAML/schema repair is consuming time, scaffold the file first and then replace every placeholder with real design evidence:

```bash
<sppl> artifact design-snapshot --state openspec/changes/<name>/.sppl/state.yaml --update-state
```

The scaffold is not completion evidence. `SPPL_TODO` placeholders are rejected by the design gate.

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml artifacts.design_snapshot openspec/changes/<name>/.sppl/design-snapshot.yaml
<sppl> state validate --file openspec/changes/<name>/.sppl/design-snapshot.yaml --schema skills/sppl/schemas/design-snapshot-yaml.schema.json
```

### 7. Design handoff 并进入 prepare

```bash
<sppl> handoff --state openspec/changes/<name>/.sppl/state.yaml --mode design --update-state
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
```

handoff 会锁定 `design-snapshot.yaml` 的 SHA。进入 build 后若设计契约需要变化，必须返回 design、重新确认并生成 handoff，不得直接改 snapshot 后继续退出 build/verify。

`guard` 退出码为 0 后：

```bash
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to prepare
```

## 退出

`guard` 与 `set-phase` 校验澄清项、设计评审、design-snapshot、委托证据与 handoff 锁；失败时按输出修复。

> **REQUIRED NEXT SKILL：** 立即调用 `sppl-prepare`，无需等待用户输入。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。

| 触发条件 | 动作 |
|---|---|
| Superpowers 不可用 | 停止，要求启用 Superpowers |
| 准备手写 OPSX 产物或提前写执行计划 / task gates | 交给 OPSX / 留给 `sppl-prepare` |
| `design-review.md` 有 blocker 或缺 `user-confirmation` | 回到 brainstorming / 澄清，确认后再 `set-phase` |
| 准备引入新依赖/新模块/新设计模式但未核查项目已有方案 | 回到 L2 技术路径选择，优先复用已有实现或记录不复用理由 |
| `[non-goal]` 只存在于 Superpowers/clarifications，未进入 `proposal.md` | 用 `/opsx:proposal` 同步 `## Non-Goals` 和稳定编号，再更新 design snapshot |
| `design-snapshot.yaml.architecture` 缺 reviewed path 或 new abstraction reason | 补齐 architecture 块后再 `set-phase` |
| brainstorming 未关闭 E2E Verification Contract 或 `design-snapshot.yaml.e2e` 缺 level/coverage/environment/execution_standard | 回到 brainstorming 补齐，不得进入 prepare |
