#!/usr/bin/env python3
"""Deterministic SPPL evaluation and promotion flywheel."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from skill_digest import evaluation_digest, skill_digest

ROOT = Path(__file__).resolve().parents[3]
SPPL_ROOT = ROOT / "skills" / "sppl"
EVALS = SPPL_ROOT / "evals"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def commands_for(mode: str) -> list[tuple[str, list[str]]]:
    commands = [
        (
            "skill-pack",
            [sys.executable, str(EVALS / "verify_sppl_skill_pack.py")],
        ),
        (
            "blocking-regressions",
            [sys.executable, str(EVALS / "test_sppl_blocking_regressions.py")],
        ),
        (
            "workflow-e2e",
            [sys.executable, str(EVALS / "test_sppl_workflows_e2e.py")],
        ),
    ]
    if mode == "full":
        commands.append(
            (
                "p1-enforcement",
                [sys.executable, str(EVALS / "test_sppl_state_p1.py")],
            )
        )
    return commands


def run_check(name: str, command: list[str]) -> dict[str, Any]:
    started = time.monotonic()
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return {
        "name": name,
        "command": command,
        "status": "pass" if result.returncode == 0 else "fail",
        "exit_code": result.returncode,
        "duration_seconds": round(time.monotonic() - started, 3),
        "stdout": result.stdout[-12000:],
        "stderr": result.stderr[-12000:],
    }


def round_score(checks: list[dict[str, Any]]) -> int:
    if not checks:
        return 0
    return round(100 * sum(item["status"] == "pass" for item in checks) / len(checks))


def write_round_report(output_dir: Path, payload: dict[str, Any]) -> Path:
    number = int(payload["round"])
    json_path = output_dir / f"round-{number:02d}.json"
    md_path = output_dir / f"round-{number:02d}.md"
    json_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    lines = [
        f"# SPPL Flywheel Round {number}",
        "",
        f"- 时间：{payload['started_at']}",
        f"- 模式：`{payload['mode']}`",
        f"- Behavior digest：`{payload['skill_digest']}`",
        f"- Evaluation digest：`{payload['evaluation_digest']}`",
        f"- 结果：**{payload['decision'].upper()}**",
        f"- 得分：**{payload['score']}/100**",
        f"- 耗时：{payload['duration_seconds']} 秒",
        "- LLM token：0",
        "",
        "| 检查 | 状态 | 耗时（秒） |",
        "|---|---:|---:|",
    ]
    for item in payload["checks"]:
        lines.append(
            f"| `{item['name']}` | {item['status']} | {item['duration_seconds']} |"
        )
    failures = [item for item in payload["checks"] if item["status"] == "fail"]
    if failures:
        lines.extend(["", "## Failures", ""])
        for item in failures:
            detail = (item["stderr"] or item["stdout"]).strip()
            lines.extend(
                [
                    f"### {item['name']}",
                    "",
                    "```text",
                    detail[-4000:],
                    "```",
                    "",
                ]
            )
    md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return json_path


def write_summary(output_dir: Path, rounds: list[dict[str, Any]]) -> None:
    summary = {
        "generated_at": utc_now(),
        "result": "pass" if all(item["decision"] == "promote" for item in rounds) else "fail",
        "rounds": [
            {
                "round": item["round"],
                "decision": item["decision"],
                "score": item["score"],
                "duration_seconds": item["duration_seconds"],
                "skill_digest": item["skill_digest"],
                "evaluation_digest": item["evaluation_digest"],
            }
            for item in rounds
        ],
    }
    (output_dir / "latest.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    lines = [
        "# SPPL Flywheel Summary",
        "",
        f"- 生成时间：{summary['generated_at']}",
        f"- 总体结果：**{summary['result'].upper()}**",
        "- 总 LLM token：0",
        "",
        "| 轮次 | 决策 | 得分 | 耗时（秒） | Behavior | Evaluation |",
        "|---:|---:|---:|---:|---|---|",
    ]
    for item in summary["rounds"]:
        lines.append(
            f"| {item['round']} | {item['decision']} | {item['score']} | "
            f"{item['duration_seconds']} | `{item['skill_digest'][:12]}` | "
            f"`{item['evaluation_digest'][:12]}` |"
        )
    (output_dir / "summary.md").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def run_repair(command: str, report_path: Path, round_number: int) -> int:
    env = os.environ.copy()
    env["SPPL_FLYWHEEL_REPORT"] = str(report_path)
    env["SPPL_FLYWHEEL_ROUND"] = str(round_number)
    env["SPPL_FLYWHEEL_ROOT"] = str(ROOT)
    result = subprocess.run(command, cwd=ROOT, env=env, shell=True)
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic SPPL evaluation rounds")
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--mode", choices=["quick", "full"], default="quick")
    parser.add_argument(
        "--output-dir",
        default="docs/reports/sppl-flywheel",
        help="Workspace-relative or absolute report directory",
    )
    parser.add_argument(
        "--repair-command",
        help=(
            "Optional command run after a failed non-final round. "
            "Receives SPPL_FLYWHEEL_REPORT, SPPL_FLYWHEEL_ROUND, and SPPL_FLYWHEEL_ROOT."
        ),
    )
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be at least 1")

    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    rounds: list[dict[str, Any]] = []
    for number in range(1, args.rounds + 1):
        started_at = utc_now()
        started = time.monotonic()
        checks = [run_check(name, command) for name, command in commands_for(args.mode)]
        passed = all(item["status"] == "pass" for item in checks)
        payload = {
            "schema_version": 1,
            "round": number,
            "started_at": started_at,
            "mode": args.mode,
            "skill_digest": skill_digest(SPPL_ROOT),
            "evaluation_digest": evaluation_digest(SPPL_ROOT),
            "decision": "promote" if passed else "reject",
            "score": round_score(checks),
            "duration_seconds": round(time.monotonic() - started, 3),
            "token_cost": 0,
            "checks": checks,
        }
        report_path = write_round_report(output_dir, payload)
        rounds.append(payload)
        print(
            f"round {number}/{args.rounds}: {payload['decision']} "
            f"score={payload['score']} duration={payload['duration_seconds']}s"
        )
        if (
            not passed
            and args.repair_command
            and number < args.rounds
        ):
            repair_exit = run_repair(args.repair_command, report_path, number)
            print(f"repair command exit_code={repair_exit}")

    write_summary(output_dir, rounds)
    print(f"reports: {output_dir}")
    return 0 if all(item["decision"] == "promote" for item in rounds) else 1


if __name__ == "__main__":
    raise SystemExit(main())
