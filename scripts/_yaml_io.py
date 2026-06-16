"""Shared YAML, trace, and dotted-key utilities for the sppl CLIs.

This module is internal. It must not define any CLI. The three sibling scripts
(sppl_state.py, sppl_guard.py, sppl_doctor.py) import it after inserting their
own directory into sys.path so that they work whether they are invoked as
`python skills/sppl/scripts/sppl_state.py ...` from the repo root or via an
absolute path.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - exercised manually
    yaml = None


TRACE_EVENTS = {
    "phase_enter",
    "phase_exit",
    "gate_pass",
    "gate_fail",
    "command_run",
    "evidence_added",
    "review_loop",
    "return_to_build",
    "clarification_needed",
    "task_failed",
    "task_recovered",
}

PHASES = ("open", "design", "prepare", "build", "verify", "archive")

PHASE_REQUIREMENTS = {
    "open": ["artifacts.proposal", "artifacts.trace"],
    "design": ["artifacts.proposal", "artifacts.tasks", "artifacts.design_doc", "artifacts.clarifications", "artifacts.design_review"],

    "prepare": ["artifacts.prepare", "artifacts.verification_guide", "artifacts.task_gates", "artifacts.baseline_snapshot"],

    "build": ["artifacts.task_gates"],
    "verify": ["artifacts.verification_report", "artifacts.review_report", "artifacts.maintainability_report"],
    "archive": ["artifacts.run_summary", "artifacts.scorecard"],
}


def change_dir_for_state(state_path: Path) -> Path:
    """Return the OpenSpec change directory for legacy and compact layouts."""
    if state_path.name == "state.yaml" and state_path.parent.name == ".sppl":
        return state_path.parent.parent
    return state_path.parent


def machine_dir_for_state(state_path: Path) -> Path:
    return change_dir_for_state(state_path) / ".sppl"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def require_yaml() -> Any:
    if yaml is None:
        raise SystemExit(
            "PyYAML is required. Install with: python -m pip install -r skills/sppl/requirements.txt"
        )
    return yaml


def read_yaml(path: Path) -> dict[str, Any]:
    parser = require_yaml()
    if not path.exists():
        raise SystemExit(f"YAML file not found: {path}")
    data = parser.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"YAML must be a mapping: {path}")
    return data


def write_yaml(path: Path, data: dict[str, Any]) -> None:
    parser = require_yaml()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(parser.safe_dump(data, sort_keys=False, allow_unicode=False), encoding="utf-8")


def dotted_get(data: dict[str, Any], key: str) -> Any:
    value: Any = data
    for part in key.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def dotted_set(data: dict[str, Any], key: str, value: Any) -> None:
    target = data
    parts = key.split(".")
    for part in parts[:-1]:
        nxt = target.setdefault(part, {})
        if not isinstance(nxt, dict):
            raise SystemExit(f"Cannot set nested key through scalar: {key}")
        target = nxt
    target[parts[-1]] = value


def missing_requirements(state: dict[str, Any], phase: str) -> list[str]:
    missing: list[str] = []
    for key in PHASE_REQUIREMENTS.get(phase, []):
        value = dotted_get(state, key)
        if not value:
            missing.append(key)
            continue
        if key.startswith("artifacts.") and not Path(str(value)).exists():
            missing.append(f"{key} ({value})")
    return missing


def trace_path_for(state_path: Path, state: dict[str, Any]) -> Path:
    artifact = state.get("artifacts", {}).get("trace") if isinstance(state, dict) else None
    if artifact:
        return Path(artifact)
    return machine_dir_for_state(state_path) / "trace.jsonl"


def append_trace(trace_path: Path, event_name: str, phase: str, actor: str = "main", **extra: Any) -> None:
    if event_name not in TRACE_EVENTS:
        print(f"Unknown trace event: {event_name}. Allowed: {sorted(TRACE_EVENTS)}", file=sys.stderr)
        raise SystemExit(2)
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {"ts": utc_now(), "phase": phase, "event": event_name, "actor": actor}
    payload.update(extra)
    with trace_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True, sort_keys=True) + "\n")
