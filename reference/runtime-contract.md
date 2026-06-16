# SPPL Runtime Contract

SPPL 脚本需要 Python 3.10+。主机上的默认 `python` / `python3` 可能是旧版本；必须通过启动器调用 SPPL 工具。

## Script Location

启动器脚本 `sppl.py` 随 skill 包分发。**不要硬编码路径**，用以下方式定位并缓存：

```bash
SPPL_SCRIPT="${SPPL_SCRIPT:-$(find . "$HOME/.claude/skills" "$HOME/.cursor/skills" "$HOME/.codebuddy/skills" "$HOME/.codex/skills" -path '*/sppl/scripts/sppl.py' -type f -print -quit 2>/dev/null)}"
```

搜索根按需扩展；也可通过环境变量直接指定：

```bash
export SPPL_SCRIPT=/absolute/path/to/sppl.py
```

## Launcher

始终使用（`SPPL_SCRIPT` 定位方式见根 `SKILL.md` 工具契约节）：

```bash
python "$SPPL_SCRIPT" <subcommand> ...
```

不要直接使用：

```bash
python3 skills/sppl/scripts/sppl_state.py ...
```

直接调用内部脚本可能在 Python 3.6 等旧解释器上失败，例如 `SyntaxError: from __future__ import annotations`。

## Interpreter Selection

启动器本身可在 Python 2.7 和任何 3.x 上运行，并会在报告 `>= 3.10` 的第一个解释器下重新执行实际脚本。

解释器搜索顺序：

1. 当前 `sys.executable`，如果版本 `>= 3.10`。
2. `$SPPL_PYTHON`。
3. Windows: `py -3.12` 到 `py -3.10`，再到 `py -3`。
4. POSIX: `python3.12` 到 `python3.10`，再到 `python3`、`python`。

要固定解释器，设置：

```bash
SPPL_PYTHON=<absolute-path>
```

## Failure Handling

Python 版本错误不是“技能不可用”的条件。不要因此手工创建或编辑 `.sppl/state.yaml`、`trace.jsonl` 或阶段制品。应停止并请用户安装或选择 Python 3.10+。

可用子命令：

- `state`
- `guard`
- `doctor`
- `handoff`
- `score`
- `audit`
- `status`

子命令之后的所有参数会原样转发给实际脚本。
