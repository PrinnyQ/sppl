#!/usr/bin/env python3
"""SPPL environment doctor and generic prepare baseline snapshot writer.

Reads project defaults from openspec/project-gates.yaml and overlays them with
.sppl.yaml.environment overrides (non-null wins). Optional --check-forbidden
verifies that files listed in project-gates.verify.forbidden_files do not exist
in the working tree.
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import socket
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _yaml_io import change_dir_for_state, machine_dir_for_state, read_yaml, utc_now, write_yaml  # noqa: E402


def command_program(command: str | None) -> str | None:
    if not command:
        return None
    return command.split()[0]


def command_exists(command: str | None) -> bool:
    program = command_program(command)
    if not program:
        return False
    return shutil.which(program) is not None


def service_reachable(service: str) -> bool:
    host, _, port_text = service.partition(":")
    if not host or not port_text.isdigit():
        return False
    try:
        with socket.create_connection((host, int(port_text)), timeout=2):
            return True
    except OSError:
        return False


def merge_env(state_env: dict[str, Any], project_build: dict[str, Any], project_e2e: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    """Project defaults are the base; non-null state values override."""
    state_e2e = ((state.get("verification", {}) or {}).get("e2e", {}) or {})
    merged: dict[str, Any] = {
        "build_command": project_build.get("build_command"),
        "test_command": project_build.get("test_command"),
        "lint_command": project_build.get("lint_command"),
        "required_services": list(project_build.get("required_services") or []),
        "e2e_required": state_e2e.get("required", project_e2e.get("required")),
        "e2e_command": state_e2e.get("command") or project_e2e.get("command"),
        "e2e_required_services": list(project_e2e.get("required_services") or []),
        "e2e_fixtures": list(project_e2e.get("fixtures") or []),
    }
    for key in ("build_command", "test_command", "lint_command", "required_services"):
        if key in state_env and state_env[key] is not None:
            merged[key] = state_env[key]
    merged["required_services"] = list(merged.get("required_services") or [])
    merged["missing_dependencies"] = list(state_env.get("missing_dependencies") or [])
    return merged


def _path_for_state(state_path: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        try:
            return path.resolve().relative_to(change_dir_for_state(state_path).resolve()).as_posix()
        except ValueError:
            return path.as_posix()


def _snapshot_path(args: argparse.Namespace, state_path: Path, state: dict[str, Any]) -> Path:
    if args.out:
        return Path(args.out)
    artifact = (state.get("artifacts", {}) or {}).get("baseline_snapshot")
    if artifact:
        return Path(str(artifact))
    return machine_dir_for_state(state_path) / "baseline-snapshot.yaml"


def collect_checks(env: dict[str, Any], project_gates: dict[str, Any], check_forbidden: bool) -> tuple[list[dict[str, Any]], list[str]]:
    checks: list[dict[str, Any]] = []
    failures: list[str] = []

    for key in ("build_command", "test_command", "lint_command"):
        command = env.get(key)
        if not command:
            continue
        found = command_exists(str(command))
        check = {
            "id": f"command.{key}",
            "category": "command",
            "source": "sppl-doctor",
            "severity": "required",
            "status": "pass" if found else "fail",
            "summary": f"{key} program {'found' if found else 'not found'}",
            "evidence": {"command": str(command), "program": command_program(str(command))},
        }
        checks.append(check)
        if not found:
            failures.append(f"{key} program not found: {command}")

    for service in env["required_services"]:
        endpoint = str(service)
        reachable = service_reachable(endpoint)
        checks.append({
            "id": f"service.{endpoint}",
            "category": "infrastructure",
            "source": "sppl-doctor",
            "severity": "required",
            "status": "pass" if reachable else "fail",
            "summary": f"service {'reachable' if reachable else 'unreachable'}: {endpoint}",
            "evidence": {"endpoint": endpoint},
        })
        if not reachable:
            failures.append(f"service unreachable: {endpoint}")

    if str(env.get("e2e_required")).lower() == "true":
        command = env.get("e2e_command")
        found = command_exists(str(command)) if command else False
        checks.append({
            "id": "e2e.command",
            "category": "e2e",
            "source": "sppl-doctor",
            "severity": "required",
            "status": "pass" if found else "fail",
            "summary": f"e2e command program {'found' if found else 'not found'}",
            "evidence": {"command": command, "program": command_program(str(command)) if command else None},
        })
        if not found:
            failures.append(f"e2e command program not found: {command}")
        for service in env.get("e2e_required_services", []):
            endpoint = str(service)
            reachable = service_reachable(endpoint)
            checks.append({
                "id": f"e2e.service.{endpoint}",
                "category": "e2e",
                "source": "sppl-doctor",
                "severity": "required",
                "status": "pass" if reachable else "fail",
                "summary": f"e2e service {'reachable' if reachable else 'unreachable'}: {endpoint}",
                "evidence": {"endpoint": endpoint},
            })
            if not reachable:
                failures.append(f"e2e service unreachable: {endpoint}")
        for fixture in env.get("e2e_fixtures", []):
            path = Path(str(fixture))
            exists = path.exists()
            checks.append({
                "id": f"e2e.fixture.{path.as_posix()}",
                "category": "e2e",
                "source": "sppl-doctor",
                "severity": "required",
                "status": "pass" if exists else "fail",
                "summary": f"e2e fixture {'present' if exists else 'missing'}: {path.as_posix()}",
                "evidence": {"path": path.as_posix()},
            })
            if not exists:
                failures.append(f"e2e fixture missing: {fixture}")

    for dep in env["missing_dependencies"]:

        dep_text = str(dep)
        checks.append({
            "id": f"dependency.{dep_text}",
            "category": "dependency",
            "source": "sppl-doctor",
            "severity": "required",
            "status": "fail",
            "summary": f"missing dependency: {dep_text}",
        })
        failures.append(f"missing dependency: {dep_text}")

    if check_forbidden:
        forbidden = (project_gates.get("verify", {}) or {}).get("forbidden_files", []) or []
        for entry in forbidden:
            path = Path(str(entry))
            exists = path.exists()
            checks.append({
                "id": f"forbidden_file.{path.as_posix()}",
                "category": "workspace",
                "source": "sppl-doctor",
                "severity": "required",
                "status": "fail" if exists else "pass",
                "summary": f"forbidden file {'present' if exists else 'absent'}: {path.as_posix()}",
                "evidence": {"path": path.as_posix()},
            })
            if exists:
                failures.append(f"forbidden file present: {entry}")

    return checks, failures


def write_snapshot(snapshot_path: Path, state_path: Path, state: dict[str, Any], checks: list[dict[str, Any]], failures: list[str]) -> str:
    status = "pass" if not failures else "blocked"
    change = state.get("change", {}) or {}
    snapshot = {
        "schema_version": 1,
        "kind": "baseline-snapshot",
        "collected_at": utc_now(),
        "status": status,
        "context": {
            "cwd": Path.cwd().as_posix(),
            "state": _path_for_state(state_path, state_path),
            "workflow": state.get("workflow"),
            "phase": state.get("phase"),
            "change": change.get("name"),
            "e2e_required": (((state.get("verification", {}) or {}).get("e2e", {}) or {}).get("required")),
            "os": {

                "name": os.name,
                "platform": sys.platform,
                "release": platform.release(),
            },
        },
        "checks": checks,
        "failures": failures,
        "warnings": [],
        "redaction": {
            "policy": "allowlist-only",
            "secrets_redacted": True,
        },
    }
    write_yaml(snapshot_path, snapshot)
    return status


def update_state_with_snapshot(state_path: Path, state: dict[str, Any], snapshot_path: Path, status: str) -> None:
    artifacts = state.setdefault("artifacts", {})
    if not artifacts.get("baseline_snapshot"):
        artifacts["baseline_snapshot"] = _path_for_state(state_path, snapshot_path)
    environment = state.setdefault("environment", {})
    environment["baseline_status"] = status
    state_e2e = ((state.get("verification", {}) or {}).get("e2e", {}) or {})
    if str(state_e2e.get("required")).lower() == "true":
        environment["e2e_snapshot_status"] = status
    write_yaml(state_path, state)




def main() -> int:
    parser = argparse.ArgumentParser(description="SPPL doctor")
    parser.add_argument("--state", required=True)
    parser.add_argument("--project-gates", default="openspec/project-gates.yaml")
    parser.add_argument("--check-forbidden", action="store_true",
                        help="Also check project-gates.verify.forbidden_files do not exist")
    parser.add_argument("--snapshot", action="store_true", help="Write a generic prepare baseline snapshot artifact")
    parser.add_argument("--out", help="Snapshot output path; defaults to artifacts.baseline_snapshot or baseline-snapshot.yaml")
    parser.add_argument("--update-state", action="store_true",
                        help="Update artifacts.baseline_snapshot and environment.baseline_status")
    args = parser.parse_args()

    state_path = Path(args.state)
    state = read_yaml(state_path)
    state_env: dict[str, Any] = state.get("environment", {}) or {}

    project_gates_path = Path(args.project_gates)
    project_gates: dict[str, Any] = {}
    if project_gates_path.exists():
        project_gates = read_yaml(project_gates_path)
    project_build: dict[str, Any] = project_gates.get("build", {}) or {}
    project_e2e: dict[str, Any] = project_gates.get("e2e", {}) or {}

    env = merge_env(state_env, project_build, project_e2e, state)

    checks, failures = collect_checks(env, project_gates, args.check_forbidden)

    if args.snapshot:
        snapshot_path = _snapshot_path(args, state_path, state)
        status = write_snapshot(snapshot_path, state_path, state, checks, failures)
        if args.update_state:
            update_state_with_snapshot(state_path, state, snapshot_path, status)

    if failures:
        print("SPPL doctor FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print("SPPL doctor PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

