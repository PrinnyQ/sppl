# SPPL 快速迭代飞轮

目标是把高成本 gamesvr 实验从“每次改动都跑”降为发布候选验证。默认飞轮不调用 LLM，token 成本为 0。

## 分层

| 层级 | 内容 | 触发频率 |
|---|---|---|
| L0 | skill pack 静态校验、Python 编译 | 每次改动 |
| L1 | blocking regressions，对 GAP、non-goal、verified evidence、project gates 做负例变异 | 每次改动 |
| L2 | full/hotfix/tweak 工作流 E2E | 每次候选 |
| L3 | 完整 P1 enforcement 套件 | 合并前 |
| L4 | 小型真实 Agent canary | 每 3 到 5 个候选 |
| L5 | gamesvr 100M-token 实验 | 发布候选或每 8 到 10 个有效改动 |

## 命令

快速一轮：

```powershell
python skills/sppl/evals/sppl_flywheel.py --mode quick --rounds 1
```

完整两轮：

```powershell
python skills/sppl/evals/sppl_flywheel.py --mode full --rounds 2
```

报告默认写入 `docs/reports/sppl-flywheel/`，每轮包含 JSON 和 Markdown，`summary.md` 给出 promote/reject 决策。

## 自动修复循环

飞轮可以在失败轮次后调用外部修复器，再自动重跑下一轮：

```powershell
python skills/sppl/evals/sppl_flywheel.py `
  --mode quick `
  --rounds 3 `
  --repair-command "powershell -File tools/repair-sppl.ps1"
```

修复器会收到：

- `SPPL_FLYWHEEL_REPORT`：失败轮次 JSON。
- `SPPL_FLYWHEEL_ROUND`：当前轮次。
- `SPPL_FLYWHEEL_ROOT`：仓库根目录。

修复器可以是 Codex、其他 Agent 或确定性补丁脚本。飞轮负责验收和拒绝错误候选，不应由修复器自行宣布成功。

## Promote 标准

只有当本轮所有检查退出码均为 0 时才 `promote`。任一对抗负例未被拦截、工作流 happy path 失败或完整 P1 套件失败，候选都为 `reject`。

gamesvr 实验只用于验证无法被本地重放覆盖的长程行为，不再承担基础规则回归职责。
