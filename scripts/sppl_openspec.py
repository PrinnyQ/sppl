#!/usr/bin/env python3
"""SPPL wrapper around OpenSpec CLI.

This script turns OpenSpec interactions into auditable SPPL trace evidence.
Agents may still edit OpenSpec-owned files when following OpenSpec
instructions, but phase gates can now require native OpenSpec validation
evidence instead of trusting prose summaries.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _yaml_io import append_trace, change_dir_for_state, dotted_get, read_yaml, trace_path_for  # noqa: E402

DELTA_HEADER_RE = re.compile(r"^##\s+(ADDED|MODIFIED|REMOVED)\s+Requirements\s*$", re.MULTILINE)
REQ_RE = re.compile(
    r"^###\s+(?:Requirement:|REQ-[A-Za-z0-9_.-]+:)\s+.+$",
    re.MULTILINE,
)
SCENARIO_RE = re.compile(r"^####\s+Scenario:\s+.+$", re.MULTILINE)


def _change_dir(state_path: Path, state: dict[str, Any]) -> Path:
    tasks = dotted_get(state, "artifacts.tasks")
    if tasks:
        return Path(str(tasks)).parent
    return change_dir_for_state(state_path)


def _out_dir(state_path: Path, state: dict[str, Any]) -> Path:
    out = _change_dir(state_path, state) / ".sppl" / "openspec"
    out.mkdir(parents=True, exist_ok=True)
    return out


def _native_openspec_invocation(
    command: list[str],
    executable: str,
    *,
    os_name: str | None = None,
) -> list[str]:
    platform = os.name if os_name is None else os_name
    if platform == "nt" and Path(executable).suffix.lower() in {".cmd", ".bat"}:
        return [
            "cmd.exe",
            "/d",
            "/s",
            "/c",
            subprocess.list2cmdline([executable, *command[1:]]),
        ]
    return [executable, *command[1:]]


def _run_openspec(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    executable = shutil.which(command[0])
    if not executable:
        return subprocess.CompletedProcess(
            command,
            127,
            "",
            "openspec executable not found on PATH",
        )
    invocation = _native_openspec_invocation(command, executable)
    return subprocess.run(invocation, cwd=cwd, capture_output=True, text=True)


def _write_output(path: Path, result: subprocess.CompletedProcess[str]) -> None:
    text = ""
    if result.stdout:
        text += result.stdout
    if result.stderr:
        if text:
            text += "\n--- stderr ---\n"
        text += result.stderr
    path.write_text(text, encoding="utf-8")


def _failure_lines(result: subprocess.CompletedProcess[str]) -> list[str]:
    lines: list[str] = []
    if result.stdout:
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            for item in payload.get("items", []):
                if not isinstance(item, dict):
                    continue
                for issue in item.get("issues", []):
                    if not isinstance(issue, dict):
                        continue
                    level = str(issue.get("level") or "ERROR")
                    message = str(issue.get("message") or "").strip()
                    if message:
                        lines.append(f"{level}: {message}")
        if not lines:
            lines.extend(line for line in result.stdout.splitlines() if line.strip())
    if result.stderr:
        lines.extend(line for line in result.stderr.splitlines() if line.strip())
    return lines


def _raise_for_failure(
    result: subprocess.CompletedProcess[str],
    report_path: Path,
) -> None:
    if result.returncode == 0:
        return
    print(
        f"OpenSpec command failed with exit code {result.returncode}; "
        f"report: {report_path.as_posix()}",
        file=sys.stderr,
    )
    for line in _failure_lines(result):
        print(f"- {line}", file=sys.stderr)
    raise SystemExit(result.returncode)


def _trace_command(
    state_path: Path,
    state: dict[str, Any],
    phase: str,
    command: list[str],
    result: subprocess.CompletedProcess[str],
) -> None:
    append_trace(
        trace_path_for(state_path, state),
        "command_run",
        phase=phase,
        command=" ".join(command),
        exit_code=result.returncode,
    )


def cmd_instructions(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    root = project_root_for_state(state_path)
    change = args.change or dotted_get(state, "change.name")
    if not change:
        raise SystemExit("change.name is required")

    command = ["openspec", "instructions"]
    if args.artifact:
        command.append(args.artifact)
    command.extend(["--change", str(change)])
    if args.schema:
        command.extend(["--schema", args.schema])
    command.append("--json")

    result = _run_openspec(command, root)
    out = _out_dir(state_path, state) / f"instructions-{args.artifact or 'change'}.json"
    _write_output(out, result)
    _trace_command(state_path, state, args.phase, command, result)
    _raise_for_failure(result, out)
    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase=args.phase,
        type="openspec-instructions",
        artifact=out.as_posix(),
        change=str(change),
    )
    print(out.as_posix())


def cmd_status(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    root = project_root_for_state(state_path)
    change = args.change or dotted_get(state, "change.name")
    if not change:
        raise SystemExit("change.name is required")

    command = ["openspec", "status", "--change", str(change), "--json"]
    if args.schema:
        command.extend(["--schema", args.schema])
    result = _run_openspec(command, root)
    out = _out_dir(state_path, state) / "status.json"
    _write_output(out, result)
    _trace_command(state_path, state, args.phase, command, result)
    _raise_for_failure(result, out)
    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase=args.phase,
        type="openspec-status",
        artifact=out.as_posix(),
        change=str(change),
    )
    print(out.as_posix())


def cmd_validate(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    root = project_root_for_state(state_path)
    change = args.change or dotted_get(state, "change.name")
    if not change:
        raise SystemExit("change.name is required")

    command = ["openspec", "validate", str(change), "--type", "change", "--strict", "--no-interactive"]
    if args.json:
        command.append("--json")
    result = _run_openspec(command, root)
    out = _out_dir(state_path, state) / ("validate.json" if args.json else "validate.txt")
    _write_output(out, result)
    _trace_command(state_path, state, args.phase, command, result)
    _raise_for_failure(result, out)
    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase=args.phase,
        type="openspec-validate-pass",
        artifact=out.as_posix(),
        change=str(change),
    )
    print(out.as_posix())


def _lint_delta_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    if not DELTA_HEADER_RE.search(text):
        errors.append(f"{path.as_posix()}: missing ## ADDED/MODIFIED/REMOVED Requirements header")
    req_matches = list(REQ_RE.finditer(text))
    if not req_matches:
        errors.append(
            f"{path.as_posix()}: missing ### Requirement: [R#] <title> requirement"
        )
        return errors
    for index, match in enumerate(req_matches):
        start = match.end()
        end = req_matches[index + 1].start() if index + 1 < len(req_matches) else len(text)
        section = text[start:end]
        if not SCENARIO_RE.search(section):
            errors.append(f"{path.as_posix()}: {match.group(0)} missing #### Scenario")
        if "Given" not in section or "When" not in section or "Then" not in section:
            errors.append(f"{path.as_posix()}: {match.group(0)} scenario missing Given/When/Then")
    return errors


def cmd_lint_delta(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    change_dir = _change_dir(state_path, state)
    specs_dir = change_dir / "specs"
    errors: list[str] = []
    if specs_dir.exists():
        for spec in sorted(specs_dir.rglob("*.md")):
            errors.extend(_lint_delta_file(spec))

    out = _out_dir(state_path, state) / "delta-lint.txt"
    if errors:
        out.write_text("\n".join(errors) + "\n", encoding="utf-8")
        append_trace(
            trace_path_for(state_path, state),
            "command_run",
            phase=args.phase,
            command="sppl openspec lint-delta",
            exit_code=1,
        )
        for error in errors:
            print(error, file=sys.stderr)
        raise SystemExit(1)

    out.write_text("OK\n", encoding="utf-8")
    append_trace(
        trace_path_for(state_path, state),
        "command_run",
        phase=args.phase,
        command="sppl openspec lint-delta",
        exit_code=0,
    )
    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase=args.phase,
        type="openspec-delta-lint-pass",
        artifact=out.as_posix(),
    )
    print(out.as_posix())


def main() -> int:
    parser = argparse.ArgumentParser(description="SPPL OpenSpec wrapper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--state", required=True)
        p.add_argument("--phase", default="build")
        p.add_argument("--change")

    instructions = sub.add_parser("instructions", help="Capture native OpenSpec artifact instructions")
    add_common(instructions)
    instructions.add_argument("--artifact", default="change")
    instructions.add_argument("--schema")
    instructions.set_defaults(func=cmd_instructions)

    status = sub.add_parser("status", help="Capture native OpenSpec status")
    add_common(status)
    status.add_argument("--schema")
    status.set_defaults(func=cmd_status)

    validate = sub.add_parser("validate", help="Run native OpenSpec strict validation")
    add_common(validate)
    validate.add_argument("--json", action="store_true")
    validate.set_defaults(func=cmd_validate)

    lint_delta = sub.add_parser("lint-delta", help="Run SPPL local delta spec lint")
    add_common(lint_delta)
    lint_delta.set_defaults(func=cmd_lint_delta)

    args = parser.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
