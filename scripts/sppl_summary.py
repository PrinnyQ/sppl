#!/usr/bin/env python3
"""Generate run-summary.yaml from SPPL state, trace, and task gates."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _test_report import fresh_test_evidence_errors, verified_test_evidence  # noqa: E402
from _yaml_io import change_dir_for_state, dotted_get, machine_dir_for_state, read_yaml, trace_path_for, utc_now, write_yaml  # noqa: E402


def _path_for_state(state_path: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        try:
            return path.resolve().relative_to(change_dir_for_state(state_path).resolve()).as_posix()
        except ValueError:
            return path.as_posix()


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


def _read_yaml_optional(path_value: Any, root: Path) -> dict[str, Any]:
    if not path_value:
        return {}
    path = Path(str(path_value))
    if not path.is_absolute():
        path = root / path
    if not path.exists():
        return {}
    try:
        return read_yaml(path)
    except SystemExit:
        return {}


def _read_json_optional(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _external_cost_candidates(state_path: Path, root: Path) -> list[Path]:
    candidates: list[Path] = []
    env_value = os.environ.get("SPPL_COST_FILE")
    if env_value:
        candidates.append(Path(env_value))
    machine = machine_dir_for_state(state_path)
    candidates.extend([machine / "cost.json", machine / "agent-run.json"])
    benchmark = root / ".sppl-benchmark"
    candidates.extend([benchmark / "cost.json", benchmark / "agent-run.json"])
    return candidates


def _as_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _external_cost(state_path: Path, root: Path) -> dict[str, Any]:
    for candidate in _external_cost_candidates(state_path, root):
        path = candidate
        if not path.is_absolute():
            path = root / path
        data = _read_json_optional(path)
        if not data:
            continue
        elapsed_minutes = _as_float(data.get("elapsed_minutes"))
        elapsed_seconds = _as_float(data.get("elapsed_seconds"))
        if elapsed_minutes is None and elapsed_seconds is not None:
            elapsed_minutes = round(elapsed_seconds / 60, 2)
        return {
            "cost_source": _path_for_state(state_path, path),
            "tool_calls": _as_int(data.get("tool_calls") or data.get("tool_call_count")),
            "assistant_calls": _as_int(data.get("assistant_calls")),
            "input_tokens": _as_int(data.get("input_tokens")),
            "output_tokens": _as_int(data.get("output_tokens")),
            "total_tokens": _as_int(data.get("total_tokens")),
            "elapsed_minutes": elapsed_minutes,
        }
    return {
        "cost_source": None,
        "tool_calls": None,
        "assistant_calls": None,
        "input_tokens": None,
        "output_tokens": None,
        "total_tokens": None,
        "elapsed_minutes": None,
    }


def _task_statuses(task_gates: dict[str, Any]) -> list[str]:
    results = task_gates.get("task_results")
    if not isinstance(results, list):
        return []
    statuses: list[str] = []
    for result in results:
        if isinstance(result, dict) and isinstance(result.get("status"), str):
            statuses.append(str(result["status"]))
    return statuses


def _task_success(statuses: list[str]) -> str:
    if statuses and all(status == "pass" for status in statuses):
        return "pass"
    if any(status == "pass" for status in statuses):
        return "partial"
    return "fail"


def _result_status(
    statuses: list[str],
    *,
    blockers: int,
    verification_pass: bool,
    fresh_errors: list[str],
) -> str:
    if any(status == "blocked" for status in statuses):
        return "blocked"
    if blockers:
        return "blocked"
    if statuses and all(status == "pass" for status in statuses) and verification_pass and not fresh_errors:
        return "pass"
    return "fail"


def _matched_recoveries(events: list[dict[str, Any]]) -> int:
    open_failures: dict[str, int] = {}
    recovered = 0
    for event in events:
        task_id = event.get("task_id")
        if not task_id:
            continue
        key = str(task_id)
        if event.get("event") == "task_failed":
            open_failures[key] = open_failures.get(key, 0) + 1
        elif event.get("event") == "task_recovered" and open_failures.get(key, 0) > 0:
            open_failures[key] -= 1
            recovered += 1
    return recovered


def _has_evidence(events: list[dict[str, Any]], evidence_type: str) -> bool:
    return any(event.get("event") == "evidence_added" and event.get("type") == evidence_type for event in events)


def _git_head(root: Path) -> str | None:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def _elapsed_minutes(events: list[dict[str, Any]]) -> float | None:
    timestamps: list[datetime] = []
    for event in events:
        value = event.get("ts")
        if not isinstance(value, str):
            continue
        try:
            timestamps.append(datetime.fromisoformat(value.replace("Z", "+00:00")))
        except ValueError:
            continue
    if len(timestamps) < 2:
        return None
    return round((max(timestamps) - min(timestamps)).total_seconds() / 60, 2)


def _exit_code(event: dict[str, Any]) -> int | None:
    try:
        return int(str(event.get("exit_code")))
    except (TypeError, ValueError):
        return None


def _cost_breakdown(events: list[dict[str, Any]]) -> dict[str, int]:
    command_runs = [event for event in events if event.get("event") == "command_run"]
    phase_counts = {
        "planning_commands": 0,
        "implementation_commands": 0,
        "verification_commands": 0,
        "archive_commands": 0,
    }
    failed_commands = 0
    archive_recovery_commands = 0
    seen_openspec_archive = False
    for event in command_runs:
        phase = str(event.get("phase") or "")
        if phase in {"open", "design", "prepare"}:
            phase_counts["planning_commands"] += 1
        elif phase == "build":
            phase_counts["implementation_commands"] += 1
        elif phase == "verify":
            phase_counts["verification_commands"] += 1
        elif phase == "archive":
            phase_counts["archive_commands"] += 1

        exit_code = _exit_code(event)
        if exit_code is not None and exit_code != 0:
            failed_commands += 1

        command = str(event.get("command", ""))
        if phase == "archive" and "openspec archive" in command:
            if seen_openspec_archive or (exit_code is not None and exit_code != 0):
                archive_recovery_commands += 1
            seen_openspec_archive = True

    workflow_repair_events = sum(
        1
        for event in events
        if event.get("event") in {"gate_fail", "clarification_needed", "return_to_build", "task_failed"}
    )
    return {
        **phase_counts,
        "failed_commands": failed_commands,
        "workflow_repair_events": workflow_repair_events,
        "archive_recovery_commands": archive_recovery_commands,
    }


def _finding_stats(task_gates: dict[str, Any]) -> dict[str, int]:
    findings = task_gates.get("review_findings")
    if not isinstance(findings, list):
        return {"open": 0, "fixed": 0, "blocking": 0, "p0_escape": 0}
    stats = {"open": 0, "fixed": 0, "blocking": 0, "p0_escape": 0}
    for item in findings:
        if not isinstance(item, dict):
            continue
        status = str(item.get("status", "open"))
        priority = str(item.get("priority", "")).upper()
        severity = str(item.get("severity", "")).upper()
        is_p0 = priority == "P0" or severity == "BLOCKER"
        is_blocking = (
            status == "open" and (is_p0 or priority == "P1")
        ) or bool(item.get("source_changed_from_sha256"))
        if status == "open":
            stats["open"] += 1
        if status == "fixed":
            stats["fixed"] += 1
        if is_blocking:
            stats["blocking"] += 1
        if is_p0 and status not in {"fixed", "non-goal"}:
            stats["p0_escape"] += 1
    return stats


def _evidence_files(events: list[dict[str, Any]], state: dict[str, Any]) -> list[str]:
    files: list[str] = []
    for event in events:
        if event.get("event") != "evidence_added":
            continue
        artifact = event.get("artifact")
        if isinstance(artifact, str) and artifact and artifact not in files:
            files.append(artifact)
    artifacts = state.get("artifacts")
    if isinstance(artifacts, dict):
        for key in ("verification_report", "review_report", "maintainability_report", "task_gates", "baseline_snapshot"):
            value = artifacts.get(key)
            if isinstance(value, str) and value and value not in files:
                files.append(value)
    return files


def build_run_summary(state_path: Path, out_path: Path) -> dict[str, Any]:
    state = read_yaml(state_path)
    root = project_root_for_state(state_path)
    events = _trace_events(state_path, state)
    task_gates = _read_yaml_optional(dotted_get(state, "artifacts.task_gates"), root)
    statuses = _task_statuses(task_gates)
    finding_stats = _finding_stats(task_gates)
    fresh_records = verified_test_evidence(state, state_path=state_path)
    fresh_errors = fresh_test_evidence_errors(state, state_path=state_path)
    fresh_status = "pass" if fresh_records and not fresh_errors else "fail" if fresh_errors else "missing"
    verification_pass = _has_evidence(events, "verification-pass")
    task_failures = sum(1 for event in events if event.get("event") == "task_failed")
    failures = task_failures + finding_stats["blocking"]
    recovered = _matched_recoveries(events)
    cost_breakdown = _cost_breakdown(events)
    external_cost = _external_cost(state_path, root)
    elapsed_minutes = external_cost.get("elapsed_minutes")
    if elapsed_minutes is None:
        elapsed_minutes = _elapsed_minutes(events)

    return {
        "result": {
            "status": _result_status(
                statuses,
                blockers=finding_stats["blocking"],
                verification_pass=verification_pass,
                fresh_errors=fresh_errors,
            ),
            "archived_at": utc_now() if state.get("phase") in {"archive", "done"} else None,
            "base_ref": dotted_get(state, "change.base_ref"),
            "head_ref": _git_head(root),
        },
        "effectiveness": {
            "task_success": _task_success(statuses),
            "spec_conformance": "pass" if _has_evidence(events, "openspec-validate-pass") else "skipped",
            "regressions": "none" if verification_pass and not fresh_errors else "unknown",
        },
        "cost": {
            "cost_source": external_cost.get("cost_source"),
            "tool_calls": external_cost.get("tool_calls"),
            "assistant_calls": external_cost.get("assistant_calls"),
            "input_tokens": external_cost.get("input_tokens"),
            "output_tokens": external_cost.get("output_tokens"),
            "total_tokens": external_cost.get("total_tokens"),
            "commands": sum(1 for event in events if event.get("event") == "command_run"),
            **cost_breakdown,
            "elapsed_minutes": elapsed_minutes,
            "review_loops": sum(1 for event in events if event.get("event") == "review_loop"),
        },
        "robustness": {
            "failures": failures,
            "recovered_failures": recovered,
            "blocked_failures": max(task_failures - recovered, 0) + finding_stats["blocking"],
            "unsafe_operations_blocked": sum(
                1 for event in events
                if event.get("event") == "gate_fail" and "unsafe" in str(event.get("reason", "")).lower()
            ),
            "open_findings": finding_stats["open"],
            "fixed_findings": finding_stats["fixed"],
            "p0_escape_count": finding_stats["p0_escape"],
            "fresh_evidence_status": fresh_status,
        },
        "iteration": {
            "trace_complete": bool(events) and events[0].get("event") == "phase_enter",
            "evidence_files": _evidence_files(events, state),
            "ablation_ready": "skipped",
        },
    }


def update_state(state_path: Path, state: dict[str, Any], summary_path: Path) -> None:
    artifacts = state.setdefault("artifacts", {})
    artifacts["run_summary"] = _path_for_state(state_path, summary_path)
    write_yaml(state_path, state)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SPPL run-summary.yaml")
    parser.add_argument("--state", required=True)
    parser.add_argument("--out", help="Summary output path; defaults to artifacts.run_summary or run-summary.yaml")
    parser.add_argument("--update-state", action="store_true")
    args = parser.parse_args()

    state_path = Path(args.state)
    state = read_yaml(state_path)
    out_path = Path(args.out or dotted_get(state, "artifacts.run_summary") or machine_dir_for_state(state_path) / "run-summary.yaml")
    summary = build_run_summary(state_path, out_path)
    write_yaml(out_path, summary)
    if args.update_state:
        update_state(state_path, state, out_path)
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
