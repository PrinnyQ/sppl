#!/usr/bin/env python3
"""Report active SPPL progress and the exact recovery action."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _yaml_io import machine_dir_for_state, read_yaml, trace_path_for  # noqa: E402

TASK_RE = re.compile(r"^\s*[-*]\s*\[(?P<mark>[ xX])\]\s*(?P<text>.+)")
TASK_ID_RE = re.compile(r"^(?P<id>[A-Za-z0-9][A-Za-z0-9_.\-]*)\s*[:.\-]\s*(?P<description>.+)")
TERMINAL_PHASES = {"done", "abandoned"}


def _git(root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def _repo_root(value: str) -> Path:
    start = Path(value).resolve()
    result = _git(start, ["rev-parse", "--show-toplevel"])
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "not inside a Git repository")
    return Path(result.stdout.strip()).resolve()


def _resolve(root: Path, value: Any) -> Path | None:
    if not isinstance(value, str) or not value:
        return None
    path = Path(value)
    return path if path.is_absolute() else root / path


def _candidate_states(root: Path) -> list[Path]:
    changes = root / "openspec" / "changes"
    if not changes.is_dir():
        return []
    candidates: list[Path] = []
    state_paths = set(changes.rglob(".sppl.yaml"))
    state_paths.update(changes.rglob(".sppl/state.yaml"))
    for path in sorted(state_paths):
        try:
            relative = path.relative_to(changes)
        except ValueError:
            continue
        if relative.parts and relative.parts[0] == "archive":
            continue
        try:
            state = read_yaml(path)
        except SystemExit:
            continue
        if state.get("phase") in TERMINAL_PHASES:
            continue
        if state.get("status") in {"abandoned", "completed", "merged"}:
            continue
        candidates.append(path)
    return candidates


def _task_progress(root: Path, state: dict[str, Any]) -> dict[str, Any]:
    artifacts = state.get("artifacts")
    tasks_value = artifacts.get("tasks") if isinstance(artifacts, dict) else None
    path = _resolve(root, tasks_value)
    tasks: list[dict[str, Any]] = []
    if path and path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            match = TASK_RE.match(line)
            if not match:
                continue
            text = match.group("text").strip()
            id_match = TASK_ID_RE.match(text)
            task_id = id_match.group("id") if id_match else text.split(None, 1)[0]
            description = id_match.group("description") if id_match else text
            tasks.append(
                {
                    "id": task_id,
                    "description": description,
                    "complete": match.group("mark").lower() == "x",
                }
            )
    completed = sum(1 for task in tasks if task["complete"])
    first_incomplete = next((task for task in tasks if not task["complete"]), None)
    return {
        "completed": completed,
        "total": len(tasks),
        "first_incomplete": first_incomplete,
    }


def _task_results(root: Path, state: dict[str, Any]) -> dict[str, str]:
    artifacts = state.get("artifacts")
    value = artifacts.get("task_gates") if isinstance(artifacts, dict) else None
    path = _resolve(root, value)
    if not path or not path.is_file():
        return {}
    try:
        payload = read_yaml(path)
    except SystemExit:
        return {}
    results = payload.get("task_results")
    if not isinstance(results, list):
        return {}
    return {
        str(item.get("id")): str(item.get("status"))
        for item in results
        if isinstance(item, dict) and item.get("id")
    }


def _trace_summary(root: Path, state_path: Path, state: dict[str, Any]) -> dict[str, Any]:
    configured = trace_path_for(state_path, state)
    path = configured if configured.is_absolute() else root / configured
    events: list[dict[str, Any]] = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                events.append(item)
    last_command = next(
        (
            {
                "command": event.get("command"),
                "exit_code": event.get("exit_code"),
                "ts": event.get("ts"),
                "actor": event.get("actor"),
            }
            for event in reversed(events)
            if event.get("event") == "command_run"
        ),
        None,
    )
    return {"last_event": events[-1] if events else None, "last_command": last_command}


def _checkpoint(state_path: Path) -> dict[str, Any] | None:
    path = machine_dir_for_state(state_path) / "build-checkpoint.yaml"
    if not path.is_file():
        return None
    try:
        payload = read_yaml(path)
    except SystemExit:
        return {"path": path.as_posix(), "status": "invalid"}
    payload["path"] = path.as_posix()
    return payload


def _guard(root: Path, state_path: Path) -> dict[str, Any]:
    script = Path(__file__).resolve().with_name("sppl_guard.py")
    result = subprocess.run(
        [sys.executable, str(script), "--state", str(state_path)],
        cwd=root,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    output = "\n".join(part.strip() for part in (result.stdout, result.stderr) if part.strip())
    blockers = [
        line[2:].strip()
        for line in output.splitlines()
        if line.startswith("- ")
    ]
    return {
        "exit_code": result.returncode,
        "blockers": blockers,
        "build_exit_pending": "build_exit_pending: true" in output,
        "verify_exit_pending": "verify_exit_pending: true" in output,
    }


def _worktree(root: Path) -> list[str]:
    result = _git(root, ["status", "--short"])
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def _next_action(
    state_path: Path,
    phase: str,
    progress: dict[str, Any],
    checkpoint: dict[str, Any] | None,
    guard: dict[str, Any],
) -> str:
    command_path = state_path.as_posix()
    first = progress.get("first_incomplete")
    if phase == "build":
        if first:
            verb = "resume" if checkpoint and checkpoint.get("task_id") == first["id"] else "continue"
            return f"{verb} task {first['id']}: {first['description']}"
        if guard["build_exit_pending"] or progress.get("total", 0) > 0:
            return f"<sppl> build-exit --state {command_path}"
    if phase == "verify" and guard["verify_exit_pending"]:
        return f"<sppl> verify-exit --state {command_path}"
    if phase == "archive":
        return f"<sppl> archive --state {command_path}"
    if guard["blockers"]:
        return f"stay in {phase}; fix guard blockers, then rerun <sppl> status --state {command_path}"
    return f"continue with sppl-{phase}"


def _report(root: Path, state_path: Path) -> dict[str, Any]:
    state = read_yaml(state_path)
    progress = _task_progress(root, state)
    checkpoint = _checkpoint(state_path)
    guard = _guard(root, state_path)
    phase = str(state.get("phase", "unknown"))
    results = _task_results(root, state)
    first = progress.get("first_incomplete")
    if first and first["id"] in results:
        first["gate_status"] = results[first["id"]]
    return {
        "status": "active" if phase not in TERMINAL_PHASES else "terminal",
        "change": (state.get("change") or {}).get("name"),
        "workflow": state.get("workflow"),
        "phase": phase,
        "state_path": state_path.relative_to(root).as_posix(),
        "progress": progress,
        "checkpoint": checkpoint,
        "trace": _trace_summary(root, state_path, state),
        "guard": guard,
        "worktree_changes": _worktree(root),
        "next_action": _next_action(state_path.relative_to(root), phase, progress, checkpoint, guard),
    }


def _print_text(payload: dict[str, Any]) -> None:
    if payload["status"] == "selection-required":
        print("status: selection-required")
        print("active changes:")
        for item in payload["changes"]:
            print(f"- {item['change']} phase={item['phase']} state={item['state_path']}")
        print("next_action: rerun with --state <state_path>")
        return
    if payload["status"] == "no-active-change":
        print("status: no-active-change")
        print("next_action: create or select an OpenSpec change")
        return
    progress = payload["progress"]
    print(f"change: {payload['change']}")
    print(f"workflow: {payload['workflow']}")
    print(f"phase: {payload['phase']}")
    print(f"progress: {progress['completed']}/{progress['total']}")
    first = progress.get("first_incomplete")
    if first:
        print(f"current_task: {first['id']} {first['description']}")
    checkpoint = payload.get("checkpoint")
    if checkpoint:
        print(
            "checkpoint: "
            f"{checkpoint.get('task_id', 'unknown')} status={checkpoint.get('status', 'unknown')} "
            f"updated_at={checkpoint.get('updated_at', 'unknown')}"
        )
    last_command = payload["trace"].get("last_command")
    if last_command:
        print(f"last_command: exit={last_command.get('exit_code')} {last_command.get('command')}")
    if payload["guard"]["blockers"]:
        print("blockers:")
        for blocker in payload["guard"]["blockers"]:
            print(f"- {blocker}")
    print(f"worktree_changes: {len(payload['worktree_changes'])}")
    print(f"next_action: {payload['next_action']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Report SPPL progress and recovery action")
    parser.add_argument("--root", default=".")
    parser.add_argument("--state")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        root = _repo_root(args.root)
        if args.state:
            state_path = Path(args.state)
            if not state_path.is_absolute():
                state_path = root / state_path
            candidates = [state_path.resolve()]
        else:
            candidates = _candidate_states(root)
        if not candidates:
            payload: dict[str, Any] = {"status": "no-active-change", "changes": []}
            exit_code = 1
        elif len(candidates) > 1:
            changes = []
            for path in candidates:
                state = read_yaml(path)
                changes.append(
                    {
                        "change": (state.get("change") or {}).get("name"),
                        "phase": state.get("phase"),
                        "state_path": path.relative_to(root).as_posix(),
                    }
                )
            payload = {"status": "selection-required", "changes": changes}
            exit_code = 1
        else:
            payload = _report(root, candidates[0])
            exit_code = 0
    except (OSError, RuntimeError, ValueError) as exc:
        payload = {"status": "error", "error": str(exc)}
        exit_code = 2

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        if payload.get("status") == "error":
            print(f"status: error\nerror: {payload.get('error')}", file=sys.stderr)
        else:
            _print_text(payload)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
