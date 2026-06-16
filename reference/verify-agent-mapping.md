# SPPL Verify Agent Mapping

Verify 阶段需要四个**逻辑 role**（SPPL 契约固定），但不要求四个物理 agent。
项目里的 agent **名字可以不同**；主 agent 必须先发现、再匹配、最后才动态创建。

## Fixed SPPL Roles

| SPPL role | evidence `type` | trace `actor` | raw output path |
|---|---|---|---|
| `openspec-conformance-checker` | `spec-conformance` | `subagent:openspec-conformance-checker` | `.sppl/subagents/openspec-conformance-checker.md` |
| `test-auditor` | `test-audit` | `subagent:test-auditor` | `.sppl/subagents/test-auditor.md` |
| `correctness-reviewer` | `correctness-review` | `subagent:correctness-reviewer` | `.sppl/subagents/correctness-reviewer.md` |
| `maintainability-reviewer` | `maintainability-review` | `subagent:maintainability-reviewer` | `.sppl/subagents/maintainability-reviewer.md` |

无论实际派发给哪个项目 agent，`artifact` 与 `actor` **必须**使用上表 SPPL role，不得用项目 agent 名替代。

## Discovery Order

对每个 SPPL role，按以下顺序选择执行体（禁止跳过 inventory 直接 `TeamCreate` 或用 SPPL role 名 `@`）：

1. **变更级显式映射** — `openspec/changes/<name>/.sppl/verify-agents.yaml`
2. **项目级显式映射** — `.codebuddy/project.yaml` 的 `sppl.verify_agents`
3. **平台 inventory** — 若宿主暴露 `TeamList` / `AgentList` / `RoleList` 或等价能力，先列出现有 active team、注册 agent、role；能匹配则复用
4. **仓库能力匹配** — 扫描 `.codebuddy/agents/`、`.codebuddy/teams/`（及 `project.yaml` 的 `agents` 段），按 description / 名称关键词匹配
5. **动态只读评审** — 在已有 team/agent 能力上用 `Task` / `generalPurpose` / `explore` subagent，prompt 声明 SPPL role 与只读约束
6. **平台创建兜底** — CodeBuddy `TeamCreate` 等；须先说明前 1–5 步为何不可用
7. **停止确认** — 若仍无法派发只读评审，停止并向用户确认；禁止主 agent 自审

## Explicit Mapping Files

### Change-level (preferred for one-off tests)

`openspec/changes/<name>/.sppl/verify-agents.yaml`:

```yaml
schema_version: 1
kind: sppl-verify-agents
agents:
  openspec-conformance-checker: project-explorer
  test-auditor: qa-reviewer
  correctness-reviewer: code-reviewer
  maintainability-reviewer: refactor-reviewer
```

值为项目 agent 的 **id**（`.codebuddy/agents/<id>.md` 或平台注册名），不是 SPPL role 名。

### Project-level (team default)

`.codebuddy/project.yaml`:

```yaml
sppl:
  verify_agents:
    openspec-conformance-checker: project-explorer
    test-auditor: null          # null = always use capability match / dynamic create
    correctness-reviewer: code-reviewer
    maintainability-reviewer: code-reviewer
```

变更级映射覆盖项目级；未列出的 role 继续走能力匹配。

## Capability Keywords

无显式映射时，用 agent 的 name / description 匹配（任一命中即可考虑，只读优先）：

| SPPL role | 匹配关键词（中英） |
|---|---|
| `openspec-conformance-checker` | spec, conformance, openspec, requirement, 需求, 规格, 一致性 |
| `test-auditor` | test, audit, qa, coverage, 测试, 审计, 验收 |
| `correctness-reviewer` | correctness, bug, logic, security, 正确性, 逻辑, 安全 |
| `maintainability-reviewer` | maintainability, refactor, complexity, simplification, 可维护, 重构, 简化 |

一个只读项目 agent 可以在**一次 bundled dispatch** 中承担四个 SPPL role，但必须
按 role 分别保存四份 raw 输出。宿主把 subagent turn 计入主会话预算时，bundle 是默认路径。

## Cost-aware Dispatch

默认派发一个 read-only reviewer bundle，输入一次共享上下文，并要求它依次执行四套
checklist、写入四个固定文件。四个逻辑结论、表格和 trace 仍保持独立，不能合并成一份
泛化 code review。

以下情况才拆分 specialist：

- 变更涉及安全、数据/schema 迁移或 application assembly 关键路径。
- 单文件新增超过 200 行、跨三个以上实现模块或引入新抽象层。
- 显式 `verify-agents.yaml` / `project.yaml` 把 role 映射到不同 specialist。
- bundled reviewer 发现 P0/P1 或明确声明某一 role 无法可靠判断。

Bundle prompt 必须明确：

1. 只读，不修改实现与测试。
2. 四个 role 的输入/checklist 分开执行。
3. 每个文件都包含 review 表头
   `| priority | severity | area | finding | evidence | required_action |`。
4. 表格只写真实缺陷、风险或可执行 NIT；检查通过、符合规范、无需处理的观察写在表格外。
5. 没有 finding 时保留表头并在表格外写清 PASS，不得省略文件。

## Dispatch Checklist

派发前：

```bash
mkdir -p openspec/changes/<name>/.sppl/subagents
```

对 bundle 中的每个 role：

1. 记录选用来源：`verify-agents.yaml` / `project.yaml` / capability / dynamic
2. 只读派发；禁止评审 agent 修改实现代码
3. 将**原始** findings 写入 `.sppl/subagents/<SPPL-role>.md`（含评审表头）
4. 运行 `<sppl> review assemble --state <path>`，由工具从 raw 输出生成三份报告
5. `review assemble` 使用上表 `actor` + `artifact=.sppl/subagents/<SPPL-role>.md` 记录 trace

`maintainability-reviewer` 还必须读取 `.sppl/patterns.md`、
`design-snapshot.yaml.architecture` 和实现 diff，检查任务是否遵循锁定的 analog、
符号/接口以及不复用理由。

## Anti-patterns

| 错误做法 | 为什么错 |
|---|---|
| 直接用 `@openspec-conformance-checker` | 假定项目存在与 SPPL role 同名的 agent |
| 未做平台 inventory / 未扫描 `.codebuddy/agents/` / `.codebuddy/teams/` 就 `TeamCreate` | 跳过「先查现有 team/agent」 |
| trace `artifact=review-report.md` | 必须指向 raw subagent 输出 |
| 主 agent 写 `.sppl/subagents/*.md` 并伪造通过 | 违反只读委派；`guard` 无法验证真实派发 |

## Trace Recording

评审完成后优先运行：

```bash
<sppl> review assemble --state openspec/changes/<name>/.sppl/state.yaml
```

该命令校验四份 raw 输出、生成三份最终报告、链接 `artifacts.*_report`、
采集结构化 findings，并按正确顺序记录四个逻辑 role 的 trace。命令可幂等重跑。

仅在调试工具本身时才手工执行以下等价 trace 命令：

```bash
# spec + test（步骤 6）
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event evidence_added \
  --actor subagent:<role> --data type=<evidence-type> --data artifact=.sppl/subagents/<role>.md

# correctness / maintainability：先 review_loop，再 evidence_added（步骤 7）
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event review_loop --data kind=correctness
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event evidence_added \
  --actor subagent:correctness-reviewer --data type=correctness-review --data artifact=.sppl/subagents/correctness-reviewer.md
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event review_loop --data kind=maintainability
<sppl> state trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event evidence_added \
  --actor subagent:maintainability-reviewer --data type=maintainability-review --data artifact=.sppl/subagents/maintainability-reviewer.md
```

`workflow=tweak` 另需 `no-behavior-change-confirmed` → `verification-report.md`。`review.cross_model.enabled=true` 另需 `cross-model-review`。

verify 退出：

```bash
<sppl> verify-exit --state openspec/changes/<name>/.sppl/state.yaml
```

禁止手工写入 `verification-pass`。`verify-exit` 在 audit、guard 和结构化 finding
门控通过后，使用可信操作写入该事件并推进到 `archive`；若旧进程在写入 pass 后中断，
再次运行 `verify-exit` 会恢复推进而不是形成不可处理的卡死状态。

## Related

- `skills/sppl/phases/sppl-verify/SKILL.md` — 阶段步骤清单
- `skills/sppl/reference/review-policy.md` — 评审顺序、严重级别、报告模板
- `skills/sppl/reference/delegation-policy.md` — 委派硬规则
- `skills/sppl/reference/trace-events.md` — `actor` / `artifact` 契约
