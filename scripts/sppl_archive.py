#!/usr/bin/env python3
"""Run the SPPL archive closeout as one ordered operation."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _yaml_io import append_trace, change_dir_for_state, dotted_get, read_yaml, trace_path_for, write_yaml  # noqa: E402


STATE_SCRIPT = Path(__file__).with_name("sppl_state.py")
AUDIT_SCRIPT = Path(__file__).with_name("sppl_audit.py")
SUMMARY_SCRIPT = Path(__file__).with_name("sppl_summary.py")
SCORE_SCRIPT = Path(__file__).with_name("sppl_score.py")
SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"


def _repo_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _run_state(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(STATE_SCRIPT), *args],
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        if result.stdout:
            sys.stdout.write(result.stdout)
        if result.stderr:
            sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    return result


def _validate_artifact(path_value: Any, schema: str) -> None:
    if not path_value:
        raise SystemExit(f"missing artifact for schema {schema}")
    path = Path(str(path_value))
    if not path.exists():
        raise SystemExit(f"artifact not found: {path}")
    _run_state(["validate", "--file", str(path), "--schema", schema], check=True)


def _locate_archived_state(active_dir: Path, change_name: str) -> Path:
    archive_root = active_dir.parent / "archive"
    if not archive_root.exists():
        raise SystemExit(f"archive directory not found: {archive_root}")

    candidates = sorted(
        list(archive_root.glob(f"*-{change_name}/.sppl/state.yaml"))
        + list(archive_root.glob(f"*-{change_name}/.sppl.yaml")),
        key=lambda path: path.stat().st_mtime,
    )
    if not candidates:
        raise SystemExit(f"archived state not found under {archive_root} for {change_name}")
    return candidates[-1]


def _trace_events(state_path: Path, state: dict[str, Any]) -> list[dict[str, Any]]:
    path = trace_path_for(state_path, state)
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _has_evidence(events: list[dict[str, Any]], evidence_type: str) -> bool:
    return any(event.get("event") == "evidence_added" and event.get("type") == evidence_type for event in events)


def _has_successful_archive_command(events: list[dict[str, Any]]) -> bool:
    for event in reversed(events):
        if event.get("event") != "command_run" or event.get("phase") != "archive":
            continue
        command = str(event.get("command", ""))
        if "openspec archive" not in command:
            continue
        try:
            return int(str(event.get("exit_code"))) == 0
        except (TypeError, ValueError):
            return False
    return False


def _is_archived_state_path(state_path: Path) -> bool:
    normalized = state_path.as_posix().replace("\\", "/")
    return "/openspec/changes/archive/" in f"/{normalized}"


def _record_archive_wrapper(state_path: Path, state: dict[str, Any]) -> None:
    events = _trace_events(state_path, state)
    if _has_evidence(events, "sppl-archive-wrapper"):
        return
    append_trace(
        trace_path_for(state_path, state),
        "evidence_added",
        phase="archive",
        actor="sppl_archive",
        type="sppl-archive-wrapper",
        artifact="<sppl> archive",
    )


def _locate_archived_state_for_missing(active_state_path: Path) -> Path:
    if active_state_path.name == "state.yaml" and active_state_path.parent.name == ".sppl":
        active_dir = active_state_path.parent.parent
    elif active_state_path.name == ".sppl.yaml":
        active_dir = active_state_path.parent
    else:
        raise SystemExit(f"state file not found: {active_state_path}")
    return _locate_archived_state(active_dir, active_dir.name)


def _active_dir_for_archived_state(state_path: Path, state: dict[str, Any]) -> Path | None:
    change_name = dotted_get(state, "change.name")
    if not change_name:
        return None
    archive_dir = change_dir_for_state(state_path)
    archive_root = archive_dir.parent
    if archive_root.name != "archive":
        return None
    return archive_root.parent / str(change_name)


def _closeout_archived_state(state_path: Path) -> int:
    state = read_yaml(state_path)
    phase = state.get("phase")
    archive_prefix = _repo_path(change_dir_for_state(state_path))

    if phase == "done":
        if _run_strict_audit(state_path) != 0:
            print("archive already complete but strict audit failed", file=sys.stderr)
            return 1
        print(f"archive already complete: {archive_prefix}")
        return 0

    if phase != "archive":
        raise SystemExit(f"phase must be archive or done for archived state, got {phase!r}")

    events = _trace_events(state_path, state)
    if not _has_evidence(events, "sppl-archive-wrapper"):
        raise SystemExit(
            "archived state lacks sppl-archive-wrapper evidence; "
            "cannot treat a manually moved change as SPPL archive"
        )

    if not _has_successful_archive_command(events):
        active_dir = _active_dir_for_archived_state(state_path, state)
        if active_dir is None or active_dir.exists():
            raise SystemExit(
                "archived state is missing successful openspec archive command evidence; "
                "rerun <sppl> archive from the active state"
            )
        append_trace(
            trace_path_for(state_path, state),
            "command_run",
            phase="archive",
            actor="sppl_archive",
            command=f"openspec archive {dotted_get(state, 'change.name')} -y",
            exit_code=0,
            recovered="true",
        )

    _regenerate_closeout_artifacts(state_path)
    if _run_strict_audit(state_path) != 0:
        print("archive pre-completion strict audit failed", file=sys.stderr)
        return 1
    _run_state(["set-phase", "--state", str(state_path), "--to", "done"], check=True)
    if _run_strict_audit(state_path) != 0:
        print("archive terminal strict audit failed", file=sys.stderr)
        return 1
    print(f"archive complete: {archive_prefix}")
    return 0


def _run_strict_audit(state_path: Path) -> int:
    audit = subprocess.run(
        [sys.executable, str(AUDIT_SCRIPT), "--state", str(state_path), "--strict"],
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    if audit.stdout:
        sys.stdout.write(audit.stdout)
    if audit.stderr:
        sys.stderr.write(audit.stderr)
    return audit.returncode


def _resolve_artifact_path(state_path: Path, state: dict[str, Any], key: str, default_name: str) -> Path:
    value = dotted_get(state, f"artifacts.{key}")
    path = Path(str(value)) if value else state_path.parent / default_name
    return path if path.is_absolute() else Path.cwd() / path


def _run_closeout_generator(script: Path, args: list[str]) -> None:
    result = subprocess.run(
        [sys.executable, str(script), *args],
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def _regenerate_closeout_artifacts(state_path: Path) -> None:
    state = read_yaml(state_path)
    summary_path = _resolve_artifact_path(state_path, state, "run_summary", "run-summary.yaml")
    _run_closeout_generator(
        SUMMARY_SCRIPT,
        ["--state", str(state_path), "--out", str(summary_path), "--update-state"],
    )
    state = read_yaml(state_path)
    scorecard_path = _resolve_artifact_path(state_path, state, "scorecard", "scorecard.yaml")
    _run_closeout_generator(
        SCORE_SCRIPT,
        ["--state", str(state_path), "--out", str(scorecard_path), "--update-state"],
    )


def _rewrite_pattern_map_path(state_path: Path, old_prefix: str, new_prefix: str) -> None:
    state = read_yaml(state_path)
    task_gates_value = dotted_get(state, "artifacts.task_gates")
    if not task_gates_value:
        return
    task_gates_path = Path(str(task_gates_value))
    if not task_gates_path.is_file():
        return
    task_gates = read_yaml(task_gates_path)
    pattern_map = task_gates.get("pattern_map")
    if not isinstance(pattern_map, dict):
        return
    value = pattern_map.get("path")
    if not isinstance(value, str):
        return
    normalized = value.replace("\\", "/")
    old = old_prefix.replace("\\", "/").rstrip("/")
    new = new_prefix.replace("\\", "/").rstrip("/")
    if normalized == old or normalized.startswith(old + "/"):
        pattern_map["path"] = new + normalized[len(old):]
        write_yaml(task_gates_path, task_gates)


def archive(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    if not state_path.exists():
        archived_state = _locate_archived_state_for_missing(state_path)
        print(f"active state already archived; using {archived_state.as_posix()}")
        return _closeout_archived_state(archived_state)

    state = read_yaml(state_path)
    if _is_archived_state_path(state_path):
        return _closeout_archived_state(state_path)

    if state.get("phase") != "archive":
        raise SystemExit(f"phase must be archive, got {state.get('phase')!r}")

    change_name = dotted_get(state, "change.name")
    if not change_name:
        raise SystemExit("change.name is required")

    _validate_artifact(dotted_get(state, "artifacts.run_summary"), str(SCHEMA_DIR / "run-summary-yaml.schema.json"))
    _validate_artifact(dotted_get(state, "artifacts.scorecard"), str(SCHEMA_DIR / "scorecard-yaml.schema.json"))
    if dotted_get(state, "execution.isolation") in {"branch", "worktree"}:
        if not _has_evidence(_trace_events(state_path, state), "implementation-branch-handled"):
            raise SystemExit("trace.jsonl missing evidence_added with type=implementation-branch-handled")

    active_dir = change_dir_for_state(state_path)
    old_prefix = _repo_path(active_dir)
    command_display = f"openspec archive {change_name} -y"
    openspec_cmd = shutil.which("openspec")
    if not openspec_cmd:
        raise SystemExit("openspec command not found")
    _record_archive_wrapper(state_path, state)
    result = subprocess.run(
        [openspec_cmd, "archive", str(change_name), "-y"],
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    if result.returncode != 0:
        _run_state(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "archive",
                "--event", "command_run",
                "--data", f"command={command_display}",
                "--data", f"exit_code={result.returncode}",
            ],
            check=False,
        )
        return result.returncode

    archived_state = _locate_archived_state(active_dir, str(change_name))
    archive_prefix = _repo_path(change_dir_for_state(archived_state))

    # Rewrite first. trace_path_for() reads artifacts.trace, so tracing before
    # this step can recreate the old active change directory.
    _run_state(
        [
            "rewrite-paths",
            "--state", str(archived_state),
            "--from", old_prefix,
            "--to", archive_prefix,
        ],
        check=True,
    )
    _rewrite_pattern_map_path(archived_state, old_prefix, archive_prefix)
    archived = read_yaml(archived_state)
    _record_archive_wrapper(archived_state, archived)
    _run_state(
        [
            "trace",
            "--state", str(archived_state),
            "--phase", "archive",
            "--event", "command_run",
            "--data", f"command={command_display}",
            "--data", "exit_code=0",
        ],
        check=True,
    )
    _regenerate_closeout_artifacts(archived_state)
    if _run_strict_audit(archived_state) != 0:
        print("archive pre-completion strict audit failed", file=sys.stderr)
        return 1
    _run_state(["set-phase", "--state", str(archived_state), "--to", "done"], check=True)
    if _run_strict_audit(archived_state) != 0:
        print("archive terminal strict audit failed", file=sys.stderr)
        return 1
    print(f"archive complete: {archive_prefix}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SPPL archive closeout")
    parser.add_argument("--state", required=True, help="Path to active openspec/changes/<name>/.sppl/state.yaml in phase=archive")
    return parser


def main() -> int:
    return archive(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
