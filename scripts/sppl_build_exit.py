#!/usr/bin/env python3
"""Atomic build-phase exit: validate, guard, and advance to verify."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _preconditions import (  # noqa: E402
    tasks_md_status,
    transition_precondition_errors,
)
from _yaml_io import dotted_get, read_yaml  # noqa: E402

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"
SCRIPT_DIR = Path(__file__).resolve().parent


def _run(script: str, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run SPPL build exit ritual (task-gates validate, openspec validate, guard, set-phase verify)",
    )
    parser.add_argument("--state", required=True, help="Path to openspec/changes/<name>/.sppl/state.yaml")
    args = parser.parse_args()

    state_path = Path(args.state)
    state = read_yaml(state_path)
    phase = state.get("phase")
    if phase != "build":
        print(f"build-exit requires phase=build, got {phase!r}", file=sys.stderr)
        return 1

    cwd = project_root_for_state(state_path)

    task_gates = dotted_get(state, "artifacts.task_gates")
    if not task_gates:
        print("artifacts.task_gates is not configured", file=sys.stderr)
        return 1

    for warning in tasks_md_status(state):
        print(f"blocked: {warning}", file=sys.stderr)
        return 1

    missing = transition_precondition_errors(state_path, state, "build", "verify")
    if missing:
        print("build-exit blocked:", file=sys.stderr)
        for item in missing:
            print(f"- {item}", file=sys.stderr)
        print("Fix blockers above, then rerun build-exit.", file=sys.stderr)
        return 1

    schema = SCHEMA_DIR / "task-gates-yaml.schema.json"
    steps: list[tuple[str, list[str]]] = [
        (
            "sppl_state.py",
            ["validate", "--file", str(task_gates), "--schema", str(schema)],
        ),
        (
            "sppl_openspec.py",
            ["validate", "--state", str(state_path), "--phase", "build", "--json"],
        ),
        (
            "sppl_guard.py",
            ["--state", str(state_path), "--allow-pending-exit"],
        ),
        (
            "sppl_state.py",
            ["set-phase", "--state", str(state_path), "--to", "verify"],
        ),
    ]

    for script, step_args in steps:
        label = f"{script} {' '.join(step_args)}"
        print(f"build-exit: {label}")
        result = _run(script, step_args, cwd)
        if result.returncode != 0:
            print(f"build-exit failed at: {label}", file=sys.stderr)
            return result.returncode

    print("build-exit: OK (phase is now verify)")
    print("REQUIRED_NEXT_SKILL: sppl-verify")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
