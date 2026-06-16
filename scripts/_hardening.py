"""Shared SPPL hardening checks.

These checks are deliberately small and mechanical. They verify evidence chains
and artifact ownership boundaries that should not depend on agent judgment.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from _yaml_io import dotted_get, read_yaml

_TASKS_MD_ITEM_RE = re.compile(r"^\s*[-*]\s*\[[ xX]\]\s*(?P<text>.+)")


def events_since_latest_phase_enter(events: list[dict[str, Any]], phase: str) -> list[dict[str, Any]]:
    start = 0
    for index, event in enumerate(events):
        if event.get("event") == "phase_enter" and event.get("phase") == phase:
            start = index
    return events[start:]


def evidence_type_present(events: list[dict[str, Any]], evidence_type: str, phase: str | None = None) -> bool:
    return any(
        event.get("event") == "evidence_added"
        and event.get("type") == evidence_type
        and (phase is None or event.get("phase") == phase)
        for event in events
    )


def project_root_for_state(state_path: Path) -> Path:
    resolved = state_path.resolve()
    for parent in [resolved.parent, *resolved.parents]:
        if (parent / ".git").exists():
            return parent
    for parent in [resolved.parent, *resolved.parents]:
        if (parent / "openspec" / "changes").is_dir():
            return parent
    return Path.cwd()


def _successful_build_commands(events: list[dict[str, Any]]) -> set[str]:
    commands: set[str] = set()
    for event in events_since_latest_phase_enter(events, "build"):
        if event.get("event") != "command_run" or event.get("phase") != "build":
            continue
        try:
            exit_code = int(str(event.get("exit_code")))
        except (TypeError, ValueError):
            continue
        if exit_code == 0:
            commands.add(str(event.get("command", "")))
    return commands


def task_gates_hardening_errors(
    state: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    state_path: Path | None = None,
) -> list[str]:
    task_gates = dotted_get(state, "artifacts.task_gates")
    if not task_gates:
        return []
    path = Path(str(task_gates))
    if not path.exists():
        return []

    data = read_yaml(path)
    results = data.get("task_results")
    if not isinstance(results, list):
        return []

    errors: list[str] = []
    successful_commands = _successful_build_commands(events)
    project_root = project_root_for_state(state_path) if state_path else Path.cwd()

    for result in results:
        if not isinstance(result, dict):
            continue
        task_id = result.get("id")
        evidence = result.get("evidence")
        if not isinstance(evidence, list):
            continue
        for item in evidence:
            if not isinstance(item, dict):
                continue
            level = item.get("level")
            if level == "observed":
                command = item.get("command")
                if not command:
                    errors.append(f"{task_gates}: task_results {task_id} observed evidence missing command")
                elif str(command) not in successful_commands:
                    errors.append(
                        f"{task_gates}: task_results {task_id} observed command {command!r} "
                        "has no matching successful build command_run"
                    )
            if level == "verified":
                output_ref = item.get("output_ref")
                if output_ref:
                    output_path = Path(str(output_ref))
                    if not output_path.is_absolute():
                        output_path = project_root / output_path
                    if not output_path.exists() or output_path.stat().st_size == 0:
                        errors.append(
                            f"{task_gates}: task_results {task_id} verified output_ref "
                            f"is missing or empty: {output_ref}"
                        )
    return errors


def e2e_build_errors(state: dict[str, Any], events: list[dict[str, Any]]) -> list[str]:
    if str(dotted_get(state, "verification.e2e.required")).lower() != "true":
        return []

    errors: list[str] = []
    e2e_command = dotted_get(state, "verification.e2e.command")
    successful_commands = _successful_build_commands(events)
    if not e2e_command:
        errors.append("verification.e2e.command: required when verification.e2e.required is true")
    elif str(e2e_command) not in successful_commands:
        errors.append(f"trace.jsonl missing successful e2e command_run in phase=build: {e2e_command}")

    task_gates = dotted_get(state, "artifacts.task_gates")
    if task_gates and Path(str(task_gates)).exists():
        data = read_yaml(Path(str(task_gates)))
        results = data.get("task_results")
        has_e2e = False
        if isinstance(results, list):
            for result in results:
                if not isinstance(result, dict):
                    continue
                evidence = result.get("evidence")
                if isinstance(evidence, list):
                    has_e2e = has_e2e or any(isinstance(item, dict) and item.get("type") == "e2e_test" for item in evidence)
        if not has_e2e:
            errors.append("task-gates.yaml task_results missing evidence type=e2e_test while e2e is required")
    return errors


def _git_show(root: Path, ref: str, rel_path: str) -> str | None:
    result = subprocess.run(
        ["git", "show", f"{ref}:{rel_path}"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout


def _git_changed_paths(root: Path, ref: str, paths: list[str]) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", ref, "--", *paths],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _task_texts(markdown: str) -> list[str]:
    texts: list[str] = []
    for line in markdown.splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if match:
            texts.append(match.group("text").strip())
    return texts


def tasks_scope_change_errors(state_path: Path, state: dict[str, Any], events: list[dict[str, Any]]) -> list[str]:
    base_ref = dotted_get(state, "change.base_ref")
    tasks_path_value = dotted_get(state, "artifacts.tasks")
    if not base_ref or not tasks_path_value:
        return []

    root = project_root_for_state(state_path)
    tasks_path = Path(str(tasks_path_value))
    if not tasks_path.exists():
        return []
    try:
        rel_tasks = tasks_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return []

    before = _git_show(root, str(base_ref), rel_tasks)
    if before is None:
        return []

    current = tasks_path.read_text(encoding="utf-8")
    if _task_texts(before) == _task_texts(current):
        return []
    if evidence_type_present(events, "tasks-scope-change-approved", phase="build"):
        return []
    return [
        "tasks.md scope changed since change.base_ref; build may only change checkboxes. "
        "Return to prepare/design or record evidence_added type=tasks-scope-change-approved."
    ]


def openspec_validation_errors(state_path: Path, state: dict[str, Any], events: list[dict[str, Any]]) -> list[str]:
    base_ref = dotted_get(state, "change.base_ref")
    change_name = dotted_get(state, "change.name")
    if not base_ref or not change_name:
        return []

    root = project_root_for_state(state_path)
    change_prefix = f"openspec/changes/{change_name}/"
    changed = _git_changed_paths(
        root,
        str(base_ref),
        [
            f"{change_prefix}proposal.md",
            f"{change_prefix}design.md",
            f"{change_prefix}tasks.md",
            f"{change_prefix}specs",
        ],
    )
    if not changed:
        return []
    if evidence_type_present(events, "openspec-validate-pass", phase="build"):
        return []
    return [
        "OpenSpec-owned artifacts changed since change.base_ref but no build-phase "
        "evidence_added type=openspec-validate-pass was recorded"
    ]
