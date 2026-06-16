---
name: sppl-open
description: 当 full workflow 的 SPPL 变更处于 open 阶段时使用：委托 OPSX 创建变更壳，初始化 .sppl/state.yaml 和 .sppl/trace.jsonl，然后进入 design。
---

# SPPL Open

## 工具

使用根 `sppl` 定义的 `<sppl>`。

## 入口条件

- 变更名已确定，slug-case，且在 `openspec/changes/` 下唯一。
- 新建变更时目标目录没有 `.sppl/state.yaml`；已有状态走恢复路径。
- `workflow == full`。hotfix/tweak 新建或 open 阶段恢复使用 `sppl-hotfix` / `sppl-tweak`。

## 步骤

### 0. 代码库地图

在创建或继续 full change 前运行：

```bash
<sppl> codebase status --root <project-root>
```

`reuse` / `reuse-with-code-drift` 直接继续，不询问是否重新生成。`missing` /
`stale` 按 `skills/sppl/reference/map-codebase.md` 生成或刷新；支持子代理时派发
`sppl-codebase-mapper` 的四个焦点，否则主控按相同只读契约串行生成。结构输入有
未提交变化或地图含敏感值时停止，不得带病写入 `MANIFEST.yaml`。

### 1. OPSX 前置

OPSX 可用条件（由 project-bootstrap 的 `openspec init` 保证文件存在）：

- 目标项目存在 `openspec-explore` 技能或 `/opsx:explore` 命令。
- `openspec` CLI 可用（用于 `openspec new change <name>`）。

- 意图不清：
  1. 用 `/opsx:explore`（技能 `openspec-explore`）探索问题空间。
  2. 将探索结论（目标、边界、约束、非目标、已知风险）归纳写入 `openspec/changes/<name>/exploration.md`。
  3. 再用 `openspec new change <name>` 创建变更壳（仅 `.openspec.yaml`，不生成 proposal/design/tasks）。
- 意图明确：直接运行 `openspec new change <name>` 创建变更壳。
- 不在 open 阶段调用 `/opsx:propose` 或 `/opsx:ff`；它们会生成后续阶段拥有的产物。

如果 OPSX 文件或 `openspec` CLI 不可用，停止并要求运行 project-bootstrap / `openspec init`。

### 2. 已有状态

若 `openspec/changes/<name>/.sppl/state.yaml` 已存在，不要 `state init`、不要 `--force`、不要删除 `.sppl/state.yaml`/`trace.jsonl`。读取 phase；若仍为 `open`，跳过步骤 1 和 3，从缺失的 open 证据继续；若已不是 `open`，立即停止本 skill，由路由器按 phase 调用 `sppl-design`、`sppl-prepare` 或后续 skill。

```bash
<sppl> state get --state openspec/changes/<name>/.sppl/state.yaml phase
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
```

若 `guard` 输出 `empty_shell: true`，说明这是 **open 阶段残留壳**（通常只有 `.sppl/state.yaml` / `trace.jsonl`，无 proposal、exploration、design、tasks、specs）。**暂停**，向用户说明并二选一：

| 用户选择 | 动作 |
|---|---|
| **A 补齐** | 走下方「部分变更恢复」，用 `openspec instructions proposal` 委托撰写 `proposal.md` |
| **B 废弃重来** | 用户明确确认后：删除或 `openspec archive` 该变更目录 → 回到步骤 1 与 3 全新创建 |

不得在未询问用户时自动删目录或覆盖状态。若 `empty_shell` 为 false 但仍有缺件，直接走部分变更恢复。

修复或重开 abandoned 状态前，先说明依据并等待用户确认。

#### 部分变更恢复（目录已存在、`openspec new change` 报 already exists）

典型症状：`openspec/changes/<name>/` 仅有 `trace.jsonl` 或 `.sppl/state.yaml`，缺少 `proposal.md`、缺少 `openspec-delegation` 证据，有时还缺 `.openspec.yaml`。此时**不要**再跑 `openspec new change`、**不要**凭经验手写 `proposal.md`、**不要**删除目录重来（除非用户明确同意放弃该变更名）。

1. 若缺 `.openspec.yaml`，补写与 `openspec new change` 相同的变更壳（仅两行，不是 proposal 委托）：

```yaml
schema: spec-driven
created: <YYYY-MM-DD>
```

2. 用 OpenSpec 委托补齐 `proposal.md`：

```bash
<sppl> openspec instructions --state openspec/changes/<name>/.sppl/state.yaml --artifact proposal --phase open
```

或直接：`openspec instructions proposal --change <name>`。按输出中的 `<instruction>` 与 `<output>` 路径撰写 `proposal.md`（遵循 OpenSpec 模板，不是自由发挥）。

3. 确认 `proposal.md` 已落盘后记录委托证据：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=openspec-delegation --data artifact=proposal.md
```

4. 回到步骤 4（`guard` → `set-phase --to design`）。

若变更名本身错误或应废弃：先与用户确认，再 `openspec archive` 或移走目录后重新 `openspec new change`；不要静默覆盖已有目录。

### 3. 初始化状态

```bash
<sppl> state init --change-dir openspec/changes/<name> --change-name <name> --workflow full
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=openspec-delegation --data artifact=proposal.md
```

若调用环境提供 `SPPL_REQUEST_FILE` / `SPPL_REQUEST_CONTRACT`，`state init`
会把原始请求和验收契约复制到 `.sppl/request.md` /
`.sppl/request-contract.yaml` 并记录 SHA。不得修改、重建或绕过这些锁定文件；
后续 design 制品必须保留契约中的稳定 requirement ID 与 `required_terms`；
若契约包含 `allowed_paths`，计划与实现都不得扩展到列表之外。

如果走过 `/opsx:explore`：

```bash
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=opsx-exploration --data artifact=exploration.md
```

如果 `primary_model` 已知：

```bash
<sppl> state set --state openspec/changes/<name>/.sppl/state.yaml change.primary_model <model>
```

### 4. 验证并进入 design

```bash
<sppl> state validate --file openspec/changes/<name>/.sppl/state.yaml --schema skills/sppl/schemas/sppl-yaml.schema.json
<sppl> guard --state openspec/changes/<name>/.sppl/state.yaml
```

两条命令退出码均为 0 后，执行：

```bash
<sppl> state set-phase --state openspec/changes/<name>/.sppl/state.yaml --to design
```

## 退出

`guard` 与 `set-phase` 校验制品、委托证据与 schema；失败时按输出修复。

> **REQUIRED NEXT SKILL：** 立即调用 `sppl-design`，无需等待用户输入。

## 停止条件

本阶段特有；通用规则见根 `sppl` § 停止条件。

| 触发条件 | 动作 |
|---|---|
| OPSX 不可用 | 停止，要求初始化或启用 OPSX |
| 准备手写 `proposal.md` 或 `openspec new change` 报 already exists | 委托 `openspec instructions proposal`；`guard` 见 `empty_shell` 时按步骤 2 处理，勿删目录 |
