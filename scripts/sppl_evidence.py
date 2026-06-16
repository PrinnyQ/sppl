#!/usr/bin/env python3
"""Run a test command and atomically record verified task evidence."""

from __future__ import annotations

import argparse
import hashlib
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _test_report import validate_test_report_file  # noqa: E402
from _yaml_io import append_trace, dotted_get, read_yaml, trace_path_for, utc_now, write_yaml  # noqa: E402

TEST_TYPES = {"test", "integration_test", "e2e_test"}
OBSERVED_TYPES = {"file", "diff", "command"}
METADATA_PREFIXES = ("openspec/", "docs/superpowers/", ".sppl-canary/")


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _normalize_rel_path(value: str) -> str:
    return Path(value).as_posix().strip("/")


def _head(root: Path) -> str:
    result = _git(root, "rev-parse", "HEAD")
    if result.returncode != 0:
        raise SystemExit("verified evidence requires a git repository with a committed HEAD")
    return result.stdout.strip()


def _dirty_implementation_paths(root: Path, output_ref: str) -> list[str]:
    result = _git(root, "status", "--porcelain=v1", "--untracked-files=all")
    if result.returncode != 0:
        return []
    dirty: list[str] = []
    for line in result.stdout.splitlines():
        if len(line) < 4:
            continue
        value = line[3:].strip().strip('"').replace("\\", "/")
        if " -> " in value:
            value = value.split(" -> ", 1)[1].strip().strip('"')
        if value == output_ref or any(value.startswith(prefix) for prefix in METADATA_PREFIXES):
            continue
        dirty.append(value)
    return sorted(set(dirty))


def _submodule_for_path(root: Path, rel_path: str) -> tuple[str, str] | None:
    normalized = _normalize_rel_path(rel_path)
    parts = normalized.split("/")
    for index in range(len(parts), 0, -1):
        candidate = "/".join(parts[:index])
        result = _git(root, "ls-files", "--stage", "--", candidate)
        if result.returncode != 0:
            continue
        for line in result.stdout.splitlines():
            fields = line.split(None, 3)
            if len(fields) >= 4 and fields[0] == "160000" and fields[3].strip() == candidate:
                inner = "/".join(parts[index:])
                return candidate, inner or "."
    return None


def _gitlink_ref(root: Path, ref: str, submodule_path: str) -> str:
    result = _git(root, "rev-parse", f"{ref}:{submodule_path}")
    if result.returncode != 0:
        raise SystemExit(
            f"cannot resolve submodule gitlink {submodule_path!r} at {ref!r}: "
            f"{result.stderr.strip() or result.stdout.strip()}"
        )
    return result.stdout.strip()


def _observed_path_command(
    root: Path,
    *,
    evidence_type: str,
    evidence_path: str,
    base_ref: str | None,
) -> tuple[list[str], dict[str, Any]]:
    submodule = _submodule_for_path(root, evidence_path)
    if not submodule:
        if evidence_type == "file":
            return ["git", "show", f"HEAD:{evidence_path}"], {}
        if not base_ref:
            raise SystemExit("change.base_ref is required for diff evidence")
        return ["git", "diff", f"{base_ref}..HEAD", "--", evidence_path], {}

    submodule_path, inner_path = submodule
    if inner_path == ".":
        raise SystemExit(f"submodule evidence path must point inside the submodule: {evidence_path}")
    submodule_root = root / submodule_path
    if not (submodule_root / ".git").exists() and not (submodule_root / ".git").is_file():
        raise SystemExit(f"submodule checkout is not available: {submodule_path}")

    head_ref = _gitlink_ref(root, "HEAD", submodule_path)
    metadata: dict[str, Any] = {
        "submodule": submodule_path,
        "submodule_path": inner_path,
        "submodule_head_ref": head_ref,
    }
    if evidence_type == "file":
        return ["git", "-C", submodule_path, "show", f"{head_ref}:{inner_path}"], metadata

    if not base_ref:
        raise SystemExit("change.base_ref is required for diff evidence")
    base_gitlink = _gitlink_ref(root, base_ref, submodule_path)
    metadata["submodule_base_ref"] = base_gitlink
    return [
        "git",
        "-C",
        submodule_path,
        "diff",
        f"{base_gitlink}..{head_ref}",
        "--",
        inner_path,
    ], metadata


def _task_gates_path(state: dict[str, Any], root: Path) -> Path:
    value = dotted_get(state, "artifacts.task_gates")
    if not value:
        raise SystemExit("artifacts.task_gates is required")
    path = Path(str(value))
    path = path if path.is_absolute() else root / path
    if not path.is_file():
        raise SystemExit(f"task-gates.yaml not found: {path}")
    return path


def _canonical_command(command: list[str]) -> str:
    return shlex.join(command)


def _command_format_error(command: list[str], report_format: str) -> str | None:
    if report_format == "go-test-json":
        is_go_test = len(command) >= 2 and command[0] == "go" and command[1] == "test"
        if not is_go_test or "-json" not in command[2:]:
            return "go-test-json requires a `go test -json ...` command"
    return None


def _task_result(data: dict[str, Any], task_id: str, *, mark_pass: bool) -> dict[str, Any]:
    results = data.setdefault("task_results", [])
    if not isinstance(results, list):
        raise SystemExit("task-gates.yaml task_results must be a list")
    task_result = next(
        (
            item
            for item in results
            if isinstance(item, dict) and str(item.get("id")) == task_id
        ),
        None,
    )
    if task_result is None:
        task_result = {
            "id": task_id,
            "status": "pass" if mark_pass else "blocked",
            "evidence": [],
        }
        results.append(task_result)
    if mark_pass:
        task_result["status"] = "pass"
    if not isinstance(task_result.setdefault("evidence", []), list):
        raise SystemExit(f"task_results {task_id} evidence must be a list")
    return task_result


def _expected_values(
    requirements: list[Any],
    evidence_type: str,
    field: str,
) -> list[str]:
    return sorted(
        {
            str(item.get(field))
            for item in requirements
            if isinstance(item, dict)
            and item.get("type") == evidence_type
            and item.get(field) not in (None, "")
        }
    )


def _mismatch_message(
    task_id: str,
    evidence_type: str,
    field: str,
    actual: str,
    requirements: list[Any],
) -> str:
    expected = _expected_values(requirements, evidence_type, field)
    suffix = f"; expected one of: {expected}" if expected else ""
    return (
        f"task {task_id} has no required_evidence matching "
        f"type={evidence_type} {field}={actual!r}{suffix}"
    )


def cmd_run(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    if state.get("phase") != "build":
        raise SystemExit(f"evidence run requires phase=build, got {state.get('phase')!r}")
    if args.type not in TEST_TYPES:
        raise SystemExit(f"--type must be one of {sorted(TEST_TYPES)}")

    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise SystemExit("test command is required after --")
    format_error = _command_format_error(command, args.format)
    if format_error:
        raise SystemExit(format_error)

    root = project_root_for_state(state_path)
    output = Path(args.output)
    if output.is_absolute():
        raise SystemExit("--output must be repository-relative")
    output_path = (root / output).resolve()
    try:
        output_ref = output_path.relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise SystemExit("--output must stay inside the repository") from exc
    if "/.sppl/evidence/" not in f"/{output_ref}":
        raise SystemExit("--output must be under the active change .sppl/evidence/ directory")

    dirty = _dirty_implementation_paths(root, output_ref)
    if dirty:
        raise SystemExit(
            "commit implementation changes before collecting verified evidence: "
            + ", ".join(dirty[:10])
        )

    task_gates_path = _task_gates_path(state, root)
    data = read_yaml(task_gates_path)
    tasks = {
        str(item.get("id")): item
        for item in data.get("tasks", [])
        if isinstance(item, dict) and item.get("id")
    }
    task = tasks.get(args.task_id)
    if not task:
        raise SystemExit(f"task not found in task-gates.yaml: {args.task_id}")
    command_text = _canonical_command(command)
    requirements = task.get("required_evidence")
    requirement_items = requirements if isinstance(requirements, list) else []
    matching_requirement = any(
        isinstance(item, dict)
        and item.get("type") == args.type
        and str(item.get("command") or "") == command_text
        for item in requirement_items
    )
    if not matching_requirement:
        raise SystemExit(
            _mismatch_message(
                args.task_id,
                args.type,
                "command",
                command_text,
                requirement_items,
            )
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output_path.write_text(result.stdout, encoding="utf-8")
    stderr_path = output_path.with_name(output_path.name + ".stderr.txt")
    stderr_path.write_text(result.stderr, encoding="utf-8")
    append_trace(
        trace_path_for(state_path, state),
        "command_run",
        phase="build",
        actor="sppl-evidence",
        command=command_text,
        exit_code=result.returncode,
        output_ref=output_ref,
    )
    if result.returncode != 0:
        raise SystemExit(result.returncode)

    report_errors = validate_test_report_file(output_path, args.format)
    if report_errors:
        for error in report_errors:
            print(error, file=sys.stderr)
        raise SystemExit(1)

    dirty_after = _dirty_implementation_paths(root, output_ref)
    if dirty_after:
        raise SystemExit(
            "test command changed implementation files; refuse verified evidence: "
            + ", ".join(dirty_after[:10])
        )

    head_ref = _head(root)
    evidence = {
        "type": args.type,
        "level": "verified",
        "command": command_text,
        "format": args.format,
        "result": "pass",
        "output_ref": output_ref,
        "sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "exit_code": 0,
        "head_ref": head_ref,
        "collected_at": utc_now(),
    }
    task_result = _task_result(data, args.task_id, mark_pass=args.mark_pass)
    items = task_result["evidence"]
    items[:] = [
        item
        for item in items
        if not (
            isinstance(item, dict)
            and item.get("type") == args.type
            and str(item.get("command") or "") == command_text
        )
    ]
    items.append(evidence)
    write_yaml(task_gates_path, data)
    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase="build",
        actor="sppl-evidence",
        type=args.type,
        artifact=output_ref,
        task_id=args.task_id,
        level="verified",
        sha256=evidence["sha256"],
        head_ref=head_ref,
    )
    print(f"verified evidence: task={args.task_id} report={output_ref} head={head_ref}")


def cmd_observe(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    if state.get("phase") != "build":
        raise SystemExit(f"evidence observe requires phase=build, got {state.get('phase')!r}")

    root = project_root_for_state(state_path)
    dirty = _dirty_implementation_paths(root, "")
    if dirty:
        raise SystemExit(
            "commit implementation changes before collecting observed evidence: "
            + ", ".join(dirty[:10])
        )

    task_gates_path = _task_gates_path(state, root)
    data = read_yaml(task_gates_path)
    tasks = {
        str(item.get("id")): item
        for item in data.get("tasks", [])
        if isinstance(item, dict) and item.get("id")
    }
    task = tasks.get(args.task_id)
    if not task:
        raise SystemExit(f"task not found in task-gates.yaml: {args.task_id}")
    requirements = task.get("required_evidence")
    requirement_items = requirements if isinstance(requirements, list) else []

    command: list[str]
    evidence_path: str | None = None
    evidence_metadata: dict[str, Any] = {}
    if args.type in {"file", "diff"}:
        if not args.path:
            raise SystemExit(f"--path is required for type={args.type}")
        evidence_path = _normalize_rel_path(args.path)
        matching = any(
            isinstance(item, dict)
            and item.get("type") == args.type
            and _normalize_rel_path(str(item.get("path") or "")) == evidence_path
            for item in requirement_items
        )
        if not matching:
            raise SystemExit(
                _mismatch_message(
                    args.task_id,
                    args.type,
                    "path",
                    evidence_path,
                    requirement_items,
                )
            )
        command, evidence_metadata = _observed_path_command(
            root,
            evidence_type=args.type,
            evidence_path=evidence_path,
            base_ref=str(dotted_get(state, "change.base_ref") or "") or None,
        )
    else:
        command = list(args.command)
        if command and command[0] == "--":
            command = command[1:]
        if not command:
            raise SystemExit("command evidence requires a command after --")
        command_text = _canonical_command(command)
        matching = any(
            isinstance(item, dict)
            and item.get("type") == "command"
            and str(item.get("command") or "") == command_text
            for item in requirement_items
        )
        if not matching:
            raise SystemExit(
                _mismatch_message(
                    args.task_id,
                    "command",
                    "command",
                    command_text,
                    requirement_items,
                )
            )

    command_text = _canonical_command(command)
    result = subprocess.run(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    append_trace(
        trace_path_for(state_path, state),
        "command_run",
        phase="build",
        actor="sppl-evidence",
        command=command_text,
        exit_code=result.returncode,
    )
    if result.returncode != 0:
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        raise SystemExit(result.returncode)
    if args.type == "diff" and not result.stdout.strip():
        raise SystemExit(f"diff evidence is empty for {evidence_path}")
    dirty_after = _dirty_implementation_paths(root, "")
    if dirty_after:
        raise SystemExit(
            "observed command changed implementation files; refuse evidence: "
            + ", ".join(dirty_after[:10])
        )

    head_ref = _head(root)
    evidence: dict[str, Any] = {
        "type": args.type,
        "level": "observed",
        "command": command_text,
        "result": "pass",
        "exit_code": 0,
        "head_ref": head_ref,
        "collected_at": utc_now(),
    }
    if evidence_path:
        evidence["path"] = evidence_path
        evidence["sha256"] = hashlib.sha256(result.stdout.encode("utf-8")).hexdigest()
        evidence.update(evidence_metadata)

    task_result = _task_result(data, args.task_id, mark_pass=args.mark_pass)
    items = task_result["evidence"]
    items[:] = [
        item
        for item in items
        if not (
            isinstance(item, dict)
            and item.get("type") == args.type
            and (
                args.type == "command"
                or Path(str(item.get("path") or "")).as_posix() == evidence_path
            )
        )
    ]
    items.append(evidence)
    write_yaml(task_gates_path, data)
    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase="build",
        actor="sppl-evidence",
        type=args.type,
        artifact=evidence_path or command_text,
        task_id=args.task_id,
        level="observed",
        sha256=evidence.get("sha256"),
        head_ref=head_ref,
    )
    print(f"observed evidence: task={args.task_id} type={args.type} head={head_ref}")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPPL verified evidence helper")
    sub = parser.add_subparsers(required=True)
    run_parser = sub.add_parser("run", help="Run a test command and update task-gates.yaml")
    run_parser.add_argument("--state", required=True)
    run_parser.add_argument("--task-id", required=True)
    run_parser.add_argument("--type", required=True, choices=sorted(TEST_TYPES))
    run_parser.add_argument("--format", required=True, choices=["pytest-json", "junit-xml", "go-test-json"])
    run_parser.add_argument("--output", required=True)
    run_parser.add_argument("--mark-pass", action="store_true")
    run_parser.add_argument("command", nargs=argparse.REMAINDER)
    run_parser.set_defaults(func=cmd_run)
    observe_parser = sub.add_parser(
        "observe",
        help="Atomically record observed file, diff, or command evidence",
    )
    observe_parser.add_argument("--state", required=True)
    observe_parser.add_argument("--task-id", required=True)
    observe_parser.add_argument("--type", required=True, choices=sorted(OBSERVED_TYPES))
    observe_parser.add_argument("--path")
    observe_parser.add_argument("--mark-pass", action="store_true")
    observe_parser.add_argument("command", nargs=argparse.REMAINDER)
    observe_parser.set_defaults(func=cmd_observe)
    args = parser.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
