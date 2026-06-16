"""Pattern-map parsing and phase gate checks."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path, PurePosixPath
from typing import Any

from _hardening import project_root_for_state
from _yaml_io import change_dir_for_state, dotted_get, read_yaml, require_yaml

ASSIGNMENT_STATUSES = {"reuse", "adapt", "no-analog"}
ASSIGNMENT_ID_RE = re.compile(r"^PM-[0-9]{3,}$")


def _resolve(root: Path, value: Any) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        return None
    path = Path(value)
    return path if path.is_absolute() else root / path


def _safe_repo_path(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or re.match(r"^[A-Za-z]:", normalized):
        return False
    return not any(part in {"", ".", ".."} for part in path.parts)


def parse_pattern_frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("patterns.md must start with YAML frontmatter")
    try:
        end = next(index for index, line in enumerate(lines[1:], 1) if line.strip() == "---")
    except StopIteration as exc:
        raise ValueError("patterns.md frontmatter is not closed") from exc
    parser = require_yaml()
    data = parser.safe_load("\n".join(lines[1:end]))
    if not isinstance(data, dict):
        raise ValueError("patterns.md frontmatter must be a mapping")
    return data


def pattern_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _placeholder_paths(value: Any, path: str = "$") -> list[str]:
    if isinstance(value, str):
        return [path] if "SPPL_TODO" in value else []
    if isinstance(value, dict):
        found: list[str] = []
        for key, child in value.items():
            found.extend(_placeholder_paths(child, f"{path}.{key}"))
        return found
    if isinstance(value, list):
        found = []
        for index, child in enumerate(value):
            found.extend(_placeholder_paths(child, f"{path}[{index}]"))
        return found
    return []


def _expected_required(root: Path, state: dict[str, Any]) -> tuple[bool | None, list[str]]:
    snapshot_path = _resolve(root, dotted_get(state, "artifacts.design_snapshot"))
    if snapshot_path is None or not snapshot_path.is_file():
        return None, ["design snapshot is required to determine pattern-map policy"]
    snapshot = read_yaml(snapshot_path)
    architecture = snapshot.get("architecture")
    if not isinstance(architecture, dict):
        return None, ["design-snapshot.yaml architecture block is missing"]
    status = architecture.get("review_status")
    if status == "reviewed":
        return True, []
    if status == "not-applicable":
        return False, []
    return None, [f"design-snapshot architecture.review_status is invalid: {status!r}"]


def _assignment_errors(assignments: Any) -> tuple[dict[str, dict[str, Any]], list[str]]:
    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    if not isinstance(assignments, list):
        return by_id, ["patterns.md assignments must be a list"]
    for index, item in enumerate(assignments):
        label = f"patterns.md assignments[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be a mapping")
            continue
        assignment_id = item.get("id")
        if not isinstance(assignment_id, str) or not ASSIGNMENT_ID_RE.fullmatch(assignment_id):
            errors.append(f"{label}.id must match PM-001 format")
            continue
        if assignment_id in by_id:
            errors.append(f"{label}.id is duplicated: {assignment_id}")
            continue
        by_id[assignment_id] = item
        task_ids = item.get("task_ids")
        if not isinstance(task_ids, list) or not task_ids or not all(isinstance(task, str) and task for task in task_ids):
            errors.append(f"{label}.task_ids must be a non-empty string list")
        for key in ("target", "role", "data_flow", "status"):
            if not isinstance(item.get(key), str) or not item.get(key):
                errors.append(f"{label}.{key} is required")
        if item.get("target") and not _safe_repo_path(item.get("target")):
            errors.append(f"{label}.target must be a safe repository-relative path")
        status = item.get("status")
        if status not in ASSIGNMENT_STATUSES:
            errors.append(f"{label}.status must be one of {sorted(ASSIGNMENT_STATUSES)}")
        if status in {"reuse", "adapt"}:
            if not _safe_repo_path(item.get("analog")):
                errors.append(f"{label}.analog is required for status={status}")
        if status == "no-analog":
            if not isinstance(item.get("reason"), str) or not item.get("reason"):
                errors.append(f"{label}.reason is required for status=no-analog")
            scope = item.get("search_scope")
            if not isinstance(scope, list) or not scope:
                errors.append(f"{label}.search_scope is required for status=no-analog")
    return by_id, errors


def pattern_map_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    if state.get("workflow") != "full":
        return []
    root = project_root_for_state(state_path)
    task_gates_path = _resolve(root, dotted_get(state, "artifacts.task_gates"))
    if task_gates_path is None or not task_gates_path.is_file():
        return ["task-gates.yaml is required for pattern-map validation"]
    task_gates = read_yaml(task_gates_path)
    contract = task_gates.get("pattern_map")
    if not isinstance(contract, dict):
        return ["task-gates.yaml pattern_map is required for full workflow"]

    errors: list[str] = []
    pattern_path_value = contract.get("path")
    pattern_path = _resolve(root, pattern_path_value)
    if pattern_path is None or not _safe_repo_path(pattern_path_value):
        return ["task-gates.yaml pattern_map.path must be a safe repository-relative path"]
    resolved_state = (state_path if state_path.is_absolute() else root / state_path).resolve()
    expected_path = change_dir_for_state(resolved_state) / ".sppl" / "patterns.md"
    if pattern_path.resolve() != expected_path.resolve():
        errors.append("task-gates.yaml pattern_map.path must point to the change .sppl/patterns.md")
    if not pattern_path.is_file():
        errors.append(f"pattern map file not found: {pattern_path_value}")
        return errors

    try:
        frontmatter = parse_pattern_frontmatter(pattern_path)
    except (OSError, ValueError, SystemExit) as exc:
        return errors + [str(exc)]

    if frontmatter.get("schema_version") != 1:
        errors.append("patterns.md schema_version must be 1")
    for placeholder in _placeholder_paths(frontmatter):
        errors.append(f"patterns.md contains SPPL_TODO placeholder at {placeholder}")
    expected_required, expected_errors = _expected_required(root, state)
    errors.extend(expected_errors)
    required = frontmatter.get("required")
    if not isinstance(required, bool):
        errors.append("patterns.md required must be boolean")
    if expected_required is not None and required is not expected_required:
        errors.append(
            "patterns.md required does not match design architecture review status "
            f"(expected {str(expected_required).lower()})"
        )
    if contract.get("required") is not required:
        errors.append("task-gates.yaml pattern_map.required must match patterns.md")

    expected_sha = contract.get("sha256")
    actual_sha = pattern_sha256(pattern_path)
    if not isinstance(expected_sha, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha):
        errors.append("task-gates.yaml pattern_map.sha256 must be a SHA-256 hex digest")
    elif expected_sha.lower() != actual_sha:
        errors.append("patterns.md SHA drift detected; return to prepare")

    assignments, assignment_errors = _assignment_errors(frontmatter.get("assignments"))
    errors.extend(assignment_errors)
    if required is True and not assignments:
        errors.append("patterns.md requires at least one assignment")
    if required is False:
        if not isinstance(frontmatter.get("reason"), str) or not frontmatter.get("reason"):
            errors.append("patterns.md reason is required when required=false")
        if assignments:
            errors.append("patterns.md assignments must be empty when required=false")

    tasks = task_gates.get("tasks")
    if not isinstance(tasks, list):
        return errors + ["task-gates.yaml tasks must be a list"]
    if required is True:
        for index, task in enumerate(tasks):
            if not isinstance(task, dict):
                continue
            task_id = task.get("id")
            refs = task.get("pattern_refs")
            reason = task.get("pattern_not_applicable_reason")
            has_refs = isinstance(refs, list) and bool(refs)
            has_reason = isinstance(reason, str) and bool(reason.strip())
            if has_refs == has_reason:
                errors.append(
                    f"task-gates.yaml tasks[{index}] must contain exactly one of "
                    "pattern_refs or pattern_not_applicable_reason"
                )
                continue
            if has_refs:
                for ref in refs:
                    assignment = assignments.get(str(ref))
                    if assignment is None:
                        errors.append(f"task {task_id} references unknown pattern assignment {ref}")
                    elif task_id not in assignment.get("task_ids", []):
                        errors.append(f"pattern assignment {ref} does not include task {task_id}")
    return errors
