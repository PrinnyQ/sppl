"""Application assembly and critical-path verification gates."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from _hardening import project_root_for_state
from _yaml_io import dotted_get, read_yaml


def _resolve(root: Path, value: Any) -> Path:
    path = Path(str(value))
    return path if path.is_absolute() else root / path


def application_assembly_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    root = project_root_for_state(state_path)
    project_gates_value = dotted_get(state, "artifacts.project_gates")
    project_gates_path = (
        _resolve(root, project_gates_value)
        if project_gates_value
        else root / "openspec" / "project-gates.yaml"
    )
    if not project_gates_path.exists():
        if state.get("workflow") == "full":
            return [
                "full workflow requires project-gates.yaml with an explicit "
                "application_assembly.required decision"
            ]
        return []
    project_gates = read_yaml(project_gates_path)
    assembly = project_gates.get("application_assembly")
    if not isinstance(assembly, dict):
        if state.get("workflow") == "full":
            return [
                "full workflow project-gates.yaml requires "
                "application_assembly.required=true|false"
            ]
        return []
    if not bool(assembly.get("required")):
        return []

    critical_paths = assembly.get("critical_paths")
    if not isinstance(critical_paths, list) or not critical_paths:
        return ["project-gates application_assembly.required=true requires critical_paths"]

    task_gates_value = dotted_get(state, "artifacts.task_gates")
    if not task_gates_value:
        return ["application assembly gate requires artifacts.task_gates"]
    task_gates_path = _resolve(root, task_gates_value)
    if not task_gates_path.exists():
        return [f"application assembly task-gates file not found: {task_gates_value}"]
    task_gates = read_yaml(task_gates_path)

    tasks = task_gates.get("tasks")
    results = task_gates.get("task_results")
    declared = {
        str(item.get("id"))
        for item in tasks or []
        if isinstance(item, dict) and item.get("id")
    }
    passed = {
        str(item.get("id")): item
        for item in results or []
        if isinstance(item, dict) and item.get("id") and item.get("status") == "pass"
    }

    errors: list[str] = []
    for index, item in enumerate(critical_paths):
        if not isinstance(item, dict):
            errors.append(f"application_assembly.critical_paths[{index}] must be an object")
            continue
        path_id = str(item.get("id") or f"index-{index}")
        roots = item.get("composition_roots")
        components = item.get("components")
        verification_tasks = item.get("verification_tasks")
        if not isinstance(roots, list) or not roots:
            errors.append(f"application assembly {path_id}: composition_roots must be non-empty")
        else:
            for value in roots:
                candidate = _resolve(root, value)
                if not candidate.exists():
                    errors.append(
                        f"application assembly {path_id}: composition root not found: {value}"
                    )
        if not isinstance(components, list) or not components:
            errors.append(f"application assembly {path_id}: components must be non-empty")
        if not isinstance(verification_tasks, list) or not verification_tasks:
            errors.append(f"application assembly {path_id}: verification_tasks must be non-empty")
            continue
        for task_id_value in verification_tasks:
            task_id = str(task_id_value)
            if task_id not in declared:
                errors.append(
                    f"application assembly {path_id}: verification task {task_id!r} is not declared"
                )
                continue
            result = passed.get(task_id)
            if not result:
                errors.append(
                    f"application assembly {path_id}: verification task {task_id!r} is not passing"
                )
                continue
            evidence = result.get("evidence")
            has_critical_path_test = isinstance(evidence, list) and any(
                isinstance(evidence_item, dict)
                and evidence_item.get("level") == "verified"
                and evidence_item.get("type") in {"integration_test", "e2e_test"}
                for evidence_item in evidence
            )
            if not has_critical_path_test:
                errors.append(
                    f"application assembly {path_id}: verification task {task_id!r} "
                    "requires verified integration_test or e2e_test evidence"
                )
    return errors
