"""Architecture reuse contract checks for design-snapshot and build drift."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from _handoff import resolve_artifact_path
from _hardening import project_root_for_state
from _yaml_io import dotted_get, read_yaml

# Heuristic prefixes for audit warnings only (not a hard gate).
WATCH_PREFIXES = (
    "framework/",
    "pkg/",
    "libs/",
    "lib/",
)


def _normalize_path(value: str) -> str:
    return value.replace("\\", "/").strip().strip("/")


def _repository_relative_path_error(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return "must be a non-empty repository-relative path"

    normalized = value.strip().replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:/", normalized):
        return "must be repository-relative, not absolute"

    parts = normalized.split("/")
    if not parts or any(part in {"", ".", ".."} for part in parts):
        return "must not contain empty, '.' or '..' path segments"
    return None


def _architecture_block(snapshot: dict[str, Any]) -> dict[str, Any] | None:
    block = snapshot.get("architecture")
    return block if isinstance(block, dict) else None


def architecture_snapshot_errors(snapshot: dict[str, Any]) -> list[str]:
    block = _architecture_block(snapshot)
    if block is None:
        return ["design-snapshot.yaml architecture: required for workflow=full"]

    status = block.get("review_status")
    reviewed = block.get("existing_patterns_reviewed")
    if not isinstance(reviewed, list):
        reviewed = []
    reuse = block.get("reuse_decisions")
    if not isinstance(reuse, list):
        reuse = []
    new_abs = block.get("new_abstractions")
    if not isinstance(new_abs, list):
        new_abs = []

    errors: list[str] = []
    if status == "not-applicable":
        if not str(block.get("reason", "")).strip():
            errors.append(
                "design-snapshot.yaml architecture.reason: required when review_status=not-applicable"
            )
        return errors

    if status != "reviewed":
        errors.append("design-snapshot.yaml architecture.review_status must be reviewed or not-applicable")
        return errors

    if not reviewed:
        errors.append(
            "design-snapshot.yaml architecture.existing_patterns_reviewed: "
            "list at least one reviewed path, or set review_status=not-applicable with reason"
        )
    for index, path in enumerate(reviewed):
        path_error = _repository_relative_path_error(path)
        if path_error:
            errors.append(
                "design-snapshot.yaml "
                f"architecture.existing_patterns_reviewed[{index}] {path_error}"
            )

    for index, item in enumerate(reuse):
        if not isinstance(item, dict):
            errors.append(f"design-snapshot.yaml architecture.reuse_decisions[{index}] must be an object")
            continue
        if not str(item.get("capability", "")).strip():
            errors.append(f"design-snapshot.yaml architecture.reuse_decisions[{index}].capability is required")
        reuse_error = _repository_relative_path_error(item.get("reuse"))
        if reuse_error:
            errors.append(
                f"design-snapshot.yaml architecture.reuse_decisions[{index}].reuse {reuse_error}"
            )

    for index, item in enumerate(new_abs):
        if not isinstance(item, dict):
            errors.append(f"design-snapshot.yaml architecture.new_abstractions[{index}] must be an object")
            continue
        if not str(item.get("name", "")).strip():
            errors.append(f"design-snapshot.yaml architecture.new_abstractions[{index}].name is required")
        if not str(item.get("reason", "")).strip():
            errors.append(
                f"design-snapshot.yaml architecture.new_abstractions[{index}].reason is required"
            )
        if "path" in item:
            path_error = _repository_relative_path_error(item.get("path"))
            if path_error:
                errors.append(
                    f"design-snapshot.yaml architecture.new_abstractions[{index}].path {path_error}"
                )
    return errors


def _allowed_prefixes(block: dict[str, Any]) -> set[str]:
    prefixes: set[str] = set()
    for path in block.get("existing_patterns_reviewed") or []:
        if isinstance(path, str) and path.strip():
            prefixes.add(_normalize_path(path))
    for item in block.get("reuse_decisions") or []:
        if isinstance(item, dict):
            reuse = item.get("reuse")
            if isinstance(reuse, str) and reuse.strip():
                prefixes.add(_normalize_path(reuse))
    for item in block.get("new_abstractions") or []:
        if not isinstance(item, dict):
            continue
        for key in ("path", "reuse"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                prefixes.add(_normalize_path(value))
    return prefixes


def _git_paths(root: Path, args: list[str]) -> list[str]:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        return []
    return [line.strip().replace("\\", "/") for line in result.stdout.splitlines() if line.strip()]


def implementation_paths_for_architecture_audit(
    state_path: Path,
    state: dict[str, Any],
) -> list[str]:
    """Best-effort implementation diff for architecture audit warnings."""
    root = project_root_for_state(state_path)
    base_ref = dotted_get(state, "change.base_ref")
    if base_ref:
        paths = set(_git_paths(root, ["diff", "--name-only", str(base_ref)]))
        paths.update(_git_paths(root, ["diff", "--name-only", "--cached", str(base_ref)]))
    else:
        paths = set(_git_paths(root, ["diff", "--name-only", "HEAD"]))
        paths.update(_git_paths(root, ["diff", "--name-only", "--cached"]))
    paths.update(_git_paths(root, ["ls-files", "--others", "--exclude-standard"]))
    change_name = dotted_get(state, "change.name")
    change_prefix = f"openspec/changes/{change_name}/" if change_name else "openspec/changes/"
    return sorted(path for path in paths if not path.startswith(change_prefix))


def _watched_package_roots(changed_files: list[str]) -> set[str]:
    """Extract directory roots under WATCH_PREFIXES. Audit-only heuristic."""
    roots: set[str] = set()
    for raw in changed_files:
        path = _normalize_path(raw)
        if "/" not in path:
            continue
        if path.startswith("framework/"):
            parts = path.split("/")
            if len(parts) >= 3 and not parts[2].endswith((".go", ".py", ".ts", ".js", ".rs")):
                roots.add("/".join(parts[:3]))
            elif len(parts) >= 3:
                roots.add("/".join(parts[:2]))
            continue
        for prefix in WATCH_PREFIXES:
            if prefix == "framework/":
                continue
            if not path.startswith(prefix):
                continue
            remainder = path[len(prefix):]
            if "/" not in remainder:
                continue
            first = remainder.split("/", 1)[0]
            if first and not first.endswith((".go", ".py", ".ts", ".js", ".rs")):
                roots.add(f"{prefix}{first}")
            break
    return roots


def _path_covered(path: str, prefixes: set[str]) -> bool:
    normalized = _normalize_path(path)
    for prefix in prefixes:
        if normalized == prefix or normalized.startswith(prefix + "/") or prefix.startswith(normalized + "/"):
            return True
    return False


def architecture_build_warnings(
    state_path: Path,
    state: dict[str, Any],
    changed_files: list[str] | None = None,
) -> list[str]:
    """Non-blocking architecture drift hints for audit. Not a phase-transition gate."""
    if state.get("workflow") != "full":
        return []
    if str(state.get("phase", "")) not in {"build", "verify", "archive"}:
        return []

    snapshot_value = dotted_get(state, "artifacts.design_snapshot")
    if not snapshot_value:
        return []

    root = project_root_for_state(state_path)
    snapshot_path = resolve_artifact_path(str(snapshot_value), root)
    if not snapshot_path or not snapshot_path.exists():
        return []

    try:
        snapshot = read_yaml(snapshot_path)
    except SystemExit:
        return []

    block = _architecture_block(snapshot)
    if not block:
        return []

    paths = changed_files if changed_files is not None else implementation_paths_for_architecture_audit(
        state_path,
        state,
    )
    watched_roots = _watched_package_roots(paths)
    if not watched_roots:
        return []

    status = block.get("review_status")
    if status == "not-applicable":
        return [
            "architecture: review_status=not-applicable but implementation touches "
            f"{', '.join(sorted(watched_roots))}; reconcile reason or update snapshot"
        ]

    prefixes = _allowed_prefixes(block)
    warnings: list[str] = []
    for package_root in sorted(watched_roots):
        if _path_covered(package_root, prefixes):
            continue
        warnings.append(
            "architecture: implementation touches "
            f"{package_root}/ without matching design-snapshot architecture "
            "(add to existing_patterns_reviewed, reuse_decisions.reuse, or new_abstractions.path)"
        )
    return warnings
