#!/usr/bin/env python3
"""Generate an SPPL benchmark scorecard from state, trace, and run artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _test_report import fresh_test_evidence_errors, verified_test_evidence  # noqa: E402
from _yaml_io import change_dir_for_state, dotted_get, machine_dir_for_state, read_yaml, trace_path_for, utc_now, write_yaml  # noqa: E402


def _truthy(value: Any) -> bool:
    return value is True or str(value).lower() == "true"


def _path_for_state(state_path: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        try:
            return path.resolve().relative_to(change_dir_for_state(state_path).resolve()).as_posix()
        except ValueError:
            return path.as_posix()


def _resolve(path_value: Any) -> Path | None:
    if not path_value:
        return None
    return Path(str(path_value))


def _read_yaml_optional(path_value: Any, root: Path) -> dict[str, Any]:
    path = _resolve(path_value)
    if path and not path.is_absolute():
        path = root / path
    if not path or not path.exists():
        return {}
    try:
        return read_yaml(path)
    except SystemExit:
        return {}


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


def _score(score: int | str, reason: str, evidence: str | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {"score": score, "reason": reason}
    if evidence:
        item["evidence"] = evidence
    return item


def _numeric_values(groups: dict[str, dict[str, dict[str, Any]]]) -> list[int | float]:
    values: list[int | float] = []
    for group in groups.values():
        for item in group.values():
            value = item.get("score")
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                values.append(value)
    return values


def _average(values: list[int | float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 2)


def _weighted(scores: dict[str, dict[str, dict[str, Any]]], mode: str) -> float | None:
    if mode == "research":
        selected = [
            scores["effectiveness"]["pass_at_1"],
            scores["effectiveness"]["model_portability"],
            scores["iteration"]["trace_completeness"],
            scores["iteration"]["modularity"],
            scores["iteration"]["failure_attribution_ablation"],
        ]
    else:
        selected = [
            scores["effectiveness"]["pass_at_1"],
            scores["cost"]["token_latency_cost"],
            scores["cost"]["trajectory_directness"],
            scores["robustness"]["error_recovery"],
            scores["robustness"]["reproducibility_safety"],
        ]
    values = [item["score"] for item in selected if isinstance(item.get("score"), (int, float))]
    return _average(values)


def build_scorecard(state_path: Path, out_path: Path) -> dict[str, Any]:
    state = read_yaml(state_path)
    root = project_root_for_state(state_path)
    events = _trace_events(state_path, state)
    run_summary = _read_yaml_optional(dotted_get(state, "artifacts.run_summary"), root)
    baseline = _read_yaml_optional(dotted_get(state, "artifacts.baseline_snapshot"), root)

    status = dotted_get(run_summary, "result.status") or "unknown"
    e2e_required = _truthy(dotted_get(state, "verification.e2e.required"))
    e2e_command = dotted_get(state, "verification.e2e.command")
    e2e_snapshot_status = dotted_get(state, "environment.e2e_snapshot_status")
    failures = sum(1 for event in events if event.get("event") == "task_failed")
    recovered = sum(1 for event in events if event.get("event") == "task_recovered")
    commands = sum(1 for event in events if event.get("event") == "command_run")
    review_loops = sum(1 for event in events if event.get("event") == "review_loop")
    repair_events = int(dotted_get(run_summary, "cost.workflow_repair_events") or 0)
    archive_recovery_commands = int(dotted_get(run_summary, "cost.archive_recovery_commands") or 0)
    failed_commands = int(dotted_get(run_summary, "cost.failed_commands") or 0)
    tool_calls = dotted_get(run_summary, "cost.tool_calls")
    assistant_calls = dotted_get(run_summary, "cost.assistant_calls")
    total_tokens = dotted_get(run_summary, "cost.total_tokens")
    p0_escape = int(dotted_get(run_summary, "robustness.p0_escape_count") or 0)
    fresh_status = dotted_get(run_summary, "robustness.fresh_evidence_status") or "missing"
    fresh_records = verified_test_evidence(state, state_path=state_path)
    fresh_errors = fresh_test_evidence_errors(state, state_path=state_path)
    has_fresh_e2e = any(item.get("type") == "e2e_test" for item in fresh_records)

    missing: list[str] = []
    if not run_summary:
        missing.append("run-summary.yaml missing or unreadable")
    if not baseline:
        missing.append("baseline-snapshot.yaml missing or unreadable")
    if dotted_get(state, "change.primary_model") in (None, "", "null"):
        missing.append("primary model not recorded")
    if tool_calls is None and assistant_calls is None:
        missing.append("tool/assistant call count not captured")
    if total_tokens is None:
        missing.append("token count not captured")
    if dotted_get(run_summary, "cost.elapsed_minutes") is None:
        missing.append("elapsed time not captured")
    if e2e_required and not e2e_command:
        missing.append("task-level e2e command missing")
    if e2e_required and e2e_snapshot_status != "pass":
        missing.append("task-level e2e environment snapshot not passing")
    if not e2e_required:
        missing.append("task-level e2e not required; Pass@1 is not full e2e evidence")
    if p0_escape:
        missing.append(f"open P0/BLOCKER findings: {p0_escape}")
    if fresh_status != "pass" or fresh_errors or not fresh_records:
        missing.append("commit-bound fresh verified test evidence is missing or stale")
    if e2e_required and not has_fresh_e2e:
        missing.append("fresh verified e2e_test evidence is missing")

    pass_score = 1
    pass_reason = f"run-summary status is {status}"
    if (
        status == "pass"
        and p0_escape == 0
        and fresh_status == "pass"
        and not fresh_errors
        and has_fresh_e2e
        and e2e_required
        and e2e_snapshot_status == "pass"
    ):
        pass_score = 5
        pass_reason = "task passed with no P0 escape and commit-bound fresh e2e evidence"
    elif status == "pass":
        pass_score = 3
        pass_reason = "task passed, but P0/fresh evidence/full e2e release proof is incomplete"
    elif status in {"blocked", "partial"}:
        pass_score = 2

    trace_complete = bool(events) and events[0].get("event") == "phase_enter"
    trace_score = 4 if trace_complete and commands > 0 else 3 if trace_complete else 1

    baseline_status = dotted_get(baseline, "status")
    repro_score = 5 if fresh_status == "pass" and not fresh_errors else 3 if baseline_status == "pass" else 2
    directness_score = 5 if (
        commands <= 3
        and review_loops == 0
        and repair_events == 0
        and archive_recovery_commands == 0
        and failed_commands == 0
    ) else 3 if repair_events <= 2 and archive_recovery_commands <= 1 else 2
    token_reason = (
        "token and assistant/tool call data captured from run-summary cost source"
        if total_tokens is not None and (tool_calls is not None or assistant_calls is not None)
        else "token or assistant/tool call data is not captured by the current harness"
    )

    scores = {
        "effectiveness": {
            "pass_at_1": _score(pass_score, pass_reason, "run-summary.yaml"),
            "model_portability": _score("NA", "only one model run is recorded"),
            "long_horizon_stability": _score(4 if failures == 0 else 3 if recovered >= failures else 2,
                                             "derived from task_failed/task_recovered trace events", "trace.jsonl"),
        },
        "cost": {
            "token_latency_cost": _score(
                "NA",
                token_reason,
                "run-summary.yaml",
            ),
            "trajectory_directness": _score(
                directness_score,
                "derived from command buckets, failed commands, repair events, archive recovery, and review loops",
                "run-summary.yaml",
            ),
        },
        "robustness": {
            "error_recovery": _score(5 if failures == recovered else 2,
                                      "all task_failed events must have matching task_recovered events", "trace.jsonl"),
            "reproducibility_safety": _score(repro_score,
                                              "derived from baseline-snapshot status and project gates", "baseline-snapshot.yaml"),
        },
        "iteration": {
            "trace_completeness": _score(trace_score, "trace has phase events and recorded command evidence", "trace.jsonl"),
            "modularity": _score(3, "SPPL artifacts separate state, trace, prepare, verification, and summary"),
            "failure_attribution_ablation": _score(1, "no A/B, ablation, or baseline harness comparison is recorded"),
        },
    }

    return {
        "schema_version": 1,
        "kind": "sppl-scorecard",
        "generated_at": utc_now(),
        "benchmark": {
            "task_id": dotted_get(state, "change.name"),
            "workflow": state.get("workflow"),
            "has_e2e": bool(e2e_required),
            "baseline_harness": None,
        },
        "scores": scores,
        "overall": {
            "mean_numeric_score": _average(_numeric_values(scores)),
            "research_selection_score": _weighted(scores, "research"),
            "production_scale_score": _weighted(scores, "production"),
        },
        "evidence": {
            "state": _path_for_state(state_path, state_path),
            "trace": dotted_get(state, "artifacts.trace"),
            "run_summary": dotted_get(state, "artifacts.run_summary"),
            "baseline_snapshot": dotted_get(state, "artifacts.baseline_snapshot"),
            "fresh_test_outputs": [str(item.get("output_ref")) for item in fresh_records],
        },
        "missing_evidence": missing,
    }


def update_state(state_path: Path, state: dict[str, Any], scorecard_path: Path) -> None:
    artifacts = state.setdefault("artifacts", {})
    artifacts["scorecard"] = _path_for_state(state_path, scorecard_path)
    write_yaml(state_path, state)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SPPL scorecard.yaml")
    parser.add_argument("--state", required=True)
    parser.add_argument("--out", help="Scorecard output path; defaults to artifacts.scorecard or scorecard.yaml")
    parser.add_argument("--update-state", action="store_true")
    args = parser.parse_args()

    state_path = Path(args.state)
    state = read_yaml(state_path)
    out_path = Path(args.out or dotted_get(state, "artifacts.scorecard") or machine_dir_for_state(state_path) / "scorecard.yaml")
    scorecard = build_scorecard(state_path, out_path)
    write_yaml(out_path, scorecard)
    if args.update_state:
        update_state(state_path, state, out_path)
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
