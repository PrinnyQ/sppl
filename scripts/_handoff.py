"""Shared deterministic handoff source collection and hashing."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from _yaml_io import change_dir_for_state, dotted_get

_TASKS_MD_ITEM_RE = re.compile(r"^\s*[-*]\s*\[[ xX]\]\s*(?P<text>.+)")


def display_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def logical_source_path(path: Path, root: Path, change_dir: Path) -> str:
    try:
        return path.resolve().relative_to(change_dir.resolve()).as_posix()
    except ValueError:
        return display_path(path, root)


def resolve_artifact_path(value: Any, root: Path) -> Path | None:
    if value in (None, "", "null"):
        return None
    path = Path(str(value))
    return path if path.is_absolute() else root / path


def task_item_id(text: str) -> str:
    token = text.strip().split(None, 1)[0] if text.strip() else ""
    token = token.rstrip(":.-")
    if not token or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", token):
        return ""
    return token


def normalize_tasks_md_scope(markdown: str, *, task_ids: set[str] | None = None) -> str:
    lines: list[str] = []
    for line in markdown.splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if match:
            text = match.group("text").strip()
            if task_ids is not None and task_item_id(text) not in task_ids:
                continue
            lines.append(f"- [ ] {text}")
        elif task_ids is None:
            lines.append(line)
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


def tasks_md_scope_task_ids(markdown: str) -> list[str]:
    keys: list[str] = []
    for line in markdown.splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if match:
            key = task_item_id(match.group("text").strip())
            if key:
                keys.append(key)
    return keys


def summarize_source(path: Path, root: Path, change_dir: Path | None = None) -> dict[str, Any]:
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
    entry: dict[str, Any] = {
        "path": display_path(path, root),
        "logical_path": logical_source_path(path, root, change_dir) if change_dir else display_path(path, root),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "lines": len(text.splitlines()),
    }
    if path.name == "tasks.md":
        scope_text = normalize_tasks_md_scope(text)
        entry["scope_sha256"] = hashlib.sha256(scope_text.encode("utf-8")).hexdigest()
        scope_task_ids = tasks_md_scope_task_ids(text)
        entry["scope_task_ids"] = scope_task_ids
        subset_text = normalize_tasks_md_scope(text, task_ids=set(scope_task_ids))
        entry["subset_scope_sha256"] = hashlib.sha256(
            subset_text.encode("utf-8")
        ).hexdigest()
    return entry


def collect_handoff_sources(
    state: dict[str, Any],
    state_path: Path,
    root: Path,
    mode: str,
) -> list[dict[str, Any]]:
    artifacts = state.get("artifacts", {}) if isinstance(state.get("artifacts"), dict) else {}
    candidates: list[Path] = []
    if mode == "pre-design":
        keys = ("proposal",)
    else:
        keys = (
            "proposal",
            "design",
            "tasks",
            "clarifications",
            "design_doc",
            "design_snapshot",
        )
    for key in keys:
        path = resolve_artifact_path(artifacts.get(key), root)
        if path and path.exists() and path.is_file():
            candidates.append(path)
    request = state.get("request") if isinstance(state.get("request"), dict) else {}
    for key in ("artifact", "contract"):
        path = resolve_artifact_path(request.get(key), root)
        if path and path.exists() and path.is_file():
            candidates.append(path)

    change_dir = change_dir_for_state(state_path)
    exploration_path = change_dir / "exploration.md"
    if exploration_path.exists() and exploration_path.is_file():
        candidates.append(exploration_path)

    if mode == "design":
        specs_dir = change_dir / "specs"
        if specs_dir.exists():
            candidates.extend(path for path in specs_dir.rglob("*.md") if path.is_file())

    seen: set[Path] = set()
    sources: list[dict[str, Any]] = []
    for path in sorted(candidates, key=lambda item: display_path(item, root)):
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        sources.append(summarize_source(path, root, change_dir))
    return sources


def source_identity(item: dict[str, Any]) -> str:
    return str(item.get("logical_path") or item["path"])


def _is_tasks_source(item: dict[str, Any]) -> bool:
    identity = source_identity(item)
    return identity == "tasks.md" or identity.endswith("/tasks.md")


def _fingerprint_digest(
    item: dict[str, Any],
    *,
    tasks_scope_normalized: bool = False,
    locked_task_ids: set[str] | None = None,
) -> str:
    path = source_identity(item)
    if tasks_scope_normalized and _is_tasks_source(item):
        if locked_task_ids:
            subset = item.get("subset_scope_sha256")
            if subset:
                return str(subset)
        return str(item.get("scope_sha256") or item["sha256"])
    return str(item["sha256"])


def context_hash(
    sources: list[dict[str, Any]],
    *,
    tasks_scope_normalized: bool = False,
    locked_task_ids: set[str] | None = None,
) -> str:
    fingerprints: list[dict[str, str]] = []
    for item in sources:
        path = source_identity(item)
        digest = _fingerprint_digest(
            item,
            tasks_scope_normalized=tasks_scope_normalized,
            locked_task_ids=locked_task_ids,
        )
        fingerprints.append({"path": path, "sha256": digest})
    payload = json.dumps(fingerprints, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _attach_tasks_subset_scope(
    sources: list[dict[str, Any]],
    root: Path,
    locked_task_ids: set[str],
) -> None:
    for item in sources:
        if not _is_tasks_source(item):
            continue
        path = root / str(item["path"])
        if not path.exists():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        subset = normalize_tasks_md_scope(text, task_ids=locked_task_ids)
        item["subset_scope_sha256"] = hashlib.sha256(subset.encode("utf-8")).hexdigest()


def locked_tasks_scope_ids(locked_sources: list[dict[str, Any]]) -> set[str]:
    for item in locked_sources:
        if _is_tasks_source(item):
            if not item.get("subset_scope_sha256"):
                return set()
            ids = item.get("scope_task_ids")
            if isinstance(ids, list):
                return {str(value) for value in ids if value}
    return set()


def stale_tasks_scope_metadata_error(locked_sources: list[dict[str, Any]]) -> str | None:
    for item in locked_sources:
        if _is_tasks_source(item):
            if "scope_task_ids" not in item:
                return (
                    "handoff.design_context: missing tasks scope metadata from pre-0.1.24 handoff; "
                    "rerun handoff --mode design --update-state from design"
                )
    return None


def fingerprints_by_path(
    sources: list[dict[str, Any]],
    *,
    tasks_scope_normalized: bool = False,
    locked_task_ids: set[str] | None = None,
) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in sources:
        path = source_identity(item)
        result[path] = _fingerprint_digest(
            item,
            tasks_scope_normalized=tasks_scope_normalized,
            locked_task_ids=locked_task_ids,
        )
    return result


def compute_handoff_hash(
    state: dict[str, Any],
    state_path: Path,
    root: Path,
    mode: str = "design",
    *,
    tasks_scope_normalized: bool = False,
    locked_sources: list[dict[str, Any]] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    sources = collect_handoff_sources(state, state_path, root, mode)
    if not sources:
        return "", sources
    locked_task_ids = locked_tasks_scope_ids(locked_sources or []) if tasks_scope_normalized else set()
    if locked_task_ids:
        _attach_tasks_subset_scope(sources, root, locked_task_ids)
    return (
        context_hash(
            sources,
            tasks_scope_normalized=tasks_scope_normalized,
            locked_task_ids=locked_task_ids or None,
        ),
        sources,
    )
