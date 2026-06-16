#!/usr/bin/env python3
"""Scaffold SPPL artifacts with schema-correct drafts.

The generated files intentionally contain SPPL_TODO placeholders. Phase gates
reject those placeholders, so scaffolds reduce YAML/schema repair cost without
creating a shortcut to completion.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _yaml_io import (  # noqa: E402
    change_dir_for_state,
    dotted_get,
    machine_dir_for_state,
    read_yaml,
    require_yaml,
    utc_now,
    write_yaml,
)


def _repo_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _truthy(value: Any) -> bool:
    return value is True or str(value).lower() == "true"


def _change_name(state: dict[str, Any], state_path: Path) -> str:
    return str(dotted_get(state, "change.name") or change_dir_for_state(state_path).name)


def _safe_task_slug(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-").lower()
    return slug or "task"


def cmd_design_snapshot(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    root = project_root_for_state(state_path)
    change = _change_name(state, state_path)

    e2e_required = _truthy(dotted_get(state, "verification.e2e.required"))
    e2e_command = dotted_get(state, "verification.e2e.command")
    e2e_reason = dotted_get(state, "verification.e2e.reason")
    configuration_status = dotted_get(state, "configuration.status")
    if configuration_status not in {"confirmed", "not-applicable"}:
        configuration_status = "confirmed"

    snapshot = {
        "schema_version": 1,
        "kind": "sppl-design-snapshot",
        "change": change,
        "generated_at": utc_now(),
        "interface_contracts": [
            {
                "name": change,
                "summary": "SPPL_TODO: summarize externally visible interface contract",
                "inputs": ["SPPL_TODO: input contract"],
                "outputs": ["SPPL_TODO: output contract"],
            }
        ],
        "side_effects": [
            {
                "description": "SPPL_TODO: describe side effects and state changes",
                "scope": "SPPL_TODO: affected runtime scope",
            }
        ],
        "risk_tags": ["SPPL_TODO: risk tag"],
        "boundaries": {
            "in_scope": ["SPPL_TODO: in-scope behavior"],
            "out_of_scope": [],
            "non_goals": [],
        },
        "configuration": {
            "status": configuration_status,
            "notes": "SPPL_TODO: configuration assumptions or not-applicable rationale",
        },
        "e2e": {
            "required": e2e_required,
            "level": "smoke" if e2e_required else "none",
            "command": str(e2e_command) if e2e_required and e2e_command else ("SPPL_TODO: e2e command" if e2e_required else None),
            "reason": None if e2e_required else str(e2e_reason or "SPPL_TODO: explain why e2e is not required"),
            "coverage": {
                "scenario": "SPPL_TODO: e2e scenario or no-e2e justification",
                "user_paths": ["SPPL_TODO: user path or critical path"],
            },
            "environment": {
                "services": [],
                "fixtures": [],
                "data": [],
                "credentials": [],
            },
            "execution_standard": {
                "trigger": "SPPL_TODO: when this verification runs",
                "pass_criteria": ["SPPL_TODO: pass criteria"],
                "evidence": ["SPPL_TODO: evidence artifact"],
            },
        },
        "rollback": {
            "strategy": "SPPL_TODO: rollback strategy",
            "steps": ["SPPL_TODO: rollback step"],
        },
        "capabilities": [{"name": change, "spec_path": None}],
        "layered_inquiry": {"levels": ["L0", "L1", "L2", "L3", "L4", "L5"]},
        "architecture": {
            "review_status": "reviewed",
            "existing_patterns_reviewed": ["sppl-todo/existing-pattern"],
            "reuse_decisions": [
                {
                    "capability": change,
                    "reuse": "sppl-todo/existing-pattern",
                    "reason": "SPPL_TODO: why this pattern applies",
                }
            ],
            "new_abstractions": [],
        },
    }

    out_path = Path(args.out or dotted_get(state, "artifacts.design_snapshot") or machine_dir_for_state(state_path) / "design-snapshot.yaml")
    if not out_path.is_absolute():
        out_path = root / out_path
    write_yaml(out_path, snapshot)
    if args.update_state:
        state.setdefault("artifacts", {})["design_snapshot"] = _repo_path(root, out_path)
        write_yaml(state_path, state)
    print(f"scaffolded design snapshot: {_repo_path(root, out_path)}")
    print("replace all SPPL_TODO placeholders before phase exit")


def _task_items(task_gates: dict[str, Any]) -> list[dict[str, Any]]:
    tasks = task_gates.get("tasks")
    return [item for item in tasks if isinstance(item, dict) and item.get("id")] if isinstance(tasks, list) else []


def _pattern_frontmatter(required: bool, tasks: list[dict[str, Any]]) -> dict[str, Any]:
    assignments: list[dict[str, Any]] = []
    if required:
        for index, task in enumerate(tasks, 1):
            task_id = str(task["id"])
            slug = _safe_task_slug(task_id)
            assignments.append(
                {
                    "id": f"PM-{index:03d}",
                    "task_ids": [task_id],
                    "target": f"sppl-todo/{slug}-target",
                    "role": "SPPL_TODO: target role",
                    "data_flow": "SPPL_TODO: data flow",
                    "analog": f"sppl-todo/{slug}-analog",
                    "symbols": ["SPPL_TODO: symbol"],
                    "status": "reuse",
                }
            )
    return {
        "schema_version": 1,
        "required": required,
        "reason": "SPPL_TODO: architecture.review_status rationale",
        "assignments": assignments,
    }


def _write_patterns(path: Path, frontmatter: dict[str, Any]) -> None:
    parser = require_yaml()
    text = (
        "---\n"
        + parser.safe_dump(frontmatter, sort_keys=False, allow_unicode=False)
        + "---\n\n"
        "# Pattern Map\n\n"
        "Replace every SPPL_TODO entry with concrete codebase evidence before phase exit.\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def cmd_patterns(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    root = project_root_for_state(state_path)

    task_gates_value = dotted_get(state, "artifacts.task_gates")
    if not task_gates_value:
        raise SystemExit("artifacts.task_gates is required")
    task_gates_path = Path(str(task_gates_value))
    if not task_gates_path.is_absolute():
        task_gates_path = root / task_gates_path
    task_gates = read_yaml(task_gates_path)
    tasks = _task_items(task_gates)
    if not tasks:
        raise SystemExit("task-gates.yaml tasks must be present before scaffolding patterns")

    snapshot_value = dotted_get(state, "artifacts.design_snapshot")
    required = True
    if snapshot_value:
        snapshot_path = Path(str(snapshot_value))
        if not snapshot_path.is_absolute():
            snapshot_path = root / snapshot_path
        if snapshot_path.is_file():
            snapshot = read_yaml(snapshot_path)
            architecture = snapshot.get("architecture")
            if isinstance(architecture, dict) and architecture.get("review_status") == "not-applicable":
                required = False

    out_path = Path(args.out or machine_dir_for_state(state_path) / "patterns.md")
    if not out_path.is_absolute():
        out_path = root / out_path
    frontmatter = _pattern_frontmatter(required, tasks)
    _write_patterns(out_path, frontmatter)

    if not args.no_update_task_gates:
        rel_path = _repo_path(root, out_path)
        task_gates["pattern_map"] = {
            "path": rel_path,
            "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
            "required": required,
        }
        if required:
            for index, task in enumerate(tasks, 1):
                task["pattern_refs"] = [f"PM-{index:03d}"]
                task.pop("pattern_not_applicable_reason", None)
        else:
            for task in tasks:
                task["pattern_not_applicable_reason"] = "SPPL_TODO: explain why pattern map is not applicable"
                task.pop("pattern_refs", None)
        write_yaml(task_gates_path, task_gates)
    print(f"scaffolded pattern map: {_repo_path(root, out_path)}")
    print("replace all SPPL_TODO placeholders before phase exit")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Scaffold SPPL artifacts")
    sub = parser.add_subparsers(required=True)

    design = sub.add_parser("design-snapshot", help="Write a schema-correct design-snapshot draft")
    design.add_argument("--state", required=True)
    design.add_argument("--out")
    design.add_argument("--update-state", action="store_true")
    design.set_defaults(func=cmd_design_snapshot)

    patterns = sub.add_parser("patterns", help="Write patterns.md and optionally update task-gates.yaml")
    patterns.add_argument("--state", required=True)
    patterns.add_argument("--out")
    patterns.add_argument("--no-update-task-gates", action="store_true")
    patterns.set_defaults(func=cmd_patterns)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
