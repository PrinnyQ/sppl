#!/usr/bin/env python3
"""Import and resolve structured review findings in task-gates.yaml."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _review import (  # noqa: E402
    REVIEW_TABLE_HEADER,
    VERIFY_SUBAGENT_ARTIFACTS,
    collect_review_findings,
    review_finding_item_errors,
    review_finding_errors,
    write_review_findings,
)
from _yaml_io import (  # noqa: E402
    append_trace,
    change_dir_for_state,
    dotted_get,
    dotted_set,
    read_yaml,
    trace_path_for,
    write_yaml,
)


VERIFY_ACTORS = {
    "spec-conformance": "subagent:openspec-conformance-checker",
    "test-audit": "subagent:test-auditor",
    "correctness-review": "subagent:correctness-reviewer",
    "maintainability-review": "subagent:maintainability-reviewer",
}


def _escape_markdown(value: Any) -> str:
    return str(value if value not in (None, "") else "-").replace("|", r"\|").replace("\n", " ")


def _artifact_value(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _required_evidence_summary(task: dict[str, Any]) -> str:
    values: list[str] = []
    requirements = task.get("required_evidence")
    for item in requirements if isinstance(requirements, list) else []:
        if not isinstance(item, dict):
            continue
        evidence_type = str(item.get("type", "evidence"))
        detail = item.get("command") or item.get("path") or item.get("scope")
        values.append(f"{evidence_type}: {detail}" if detail else evidence_type)
    return "; ".join(values) or "-"


def _actual_evidence_summary(result: dict[str, Any] | None) -> str:
    if not result:
        return "none"
    values: list[str] = []
    evidence = result.get("evidence")
    for item in evidence if isinstance(evidence, list) else []:
        if not isinstance(item, dict):
            continue
        evidence_type = str(item.get("type", "evidence"))
        level = str(item.get("level", "unknown"))
        detail = item.get("output_ref") or item.get("path") or item.get("command")
        values.append(f"{level} {evidence_type}: {detail}" if detail else f"{level} {evidence_type}")
    return "; ".join(values) or "none"


def _testing_summary(task_gates: dict[str, Any]) -> str:
    results = {
        str(item.get("id")): item
        for item in task_gates.get("task_results", [])
        if isinstance(item, dict) and item.get("id")
    }
    lines = [
        "| task_id | expected verification | trace evidence | status |",
        "|---|---|---|---|",
    ]
    for task in task_gates.get("tasks", []):
        if not isinstance(task, dict):
            continue
        task_id = str(task.get("id", "-"))
        result = results.get(task_id)
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_markdown(task_id),
                    _escape_markdown(_required_evidence_summary(task)),
                    _escape_markdown(_actual_evidence_summary(result)),
                    _escape_markdown(result.get("status") if result else "missing"),
                ]
            )
            + " |"
        )
    if len(lines) == 2:
        lines.append("| - | - | none | missing |")
    return "\n".join(lines)


def _verify_decision(findings: list[dict[str, Any]]) -> str:
    lines = [
        "| item | priority | severity | decision | reason |",
        "|---|---|---|---|---|",
    ]
    if not findings:
        lines.append("| reviewer findings | P3 | NIT | pass | no blocking finding |")
        return "\n".join(lines)
    for item in findings:
        priority = str(item.get("priority", ""))
        severity = str(item.get("severity", ""))
        status = str(item.get("status", "open"))
        blocking = status == "open" and (
            priority in {"P0", "P1"} or severity in {"BLOCKER", "GAP"}
        )
        decision = "blocked" if blocking else ("resolved" if status != "open" else "recorded")
        reason = item.get("finding") or item.get("justification") or item.get("required_action")
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_markdown(item.get("id")),
                    _escape_markdown(priority),
                    _escape_markdown(severity),
                    _escape_markdown(decision),
                    _escape_markdown(reason),
                ]
            )
            + " |"
        )
    return "\n".join(lines)


def _read_trace(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events


def _current_verify_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    start = 0
    for index, event in enumerate(events):
        if event.get("event") == "phase_enter" and event.get("phase") == "verify":
            start = index + 1
    return events[start:]


def _matching_evidence_event(
    event: dict[str, Any],
    evidence_type: str,
    actor: str,
    artifact: str,
) -> bool:
    return (
        event.get("event") == "evidence_added"
        and event.get("phase") == "verify"
        and event.get("type") == evidence_type
        and event.get("actor") == actor
        and str(event.get("artifact", "")).replace("\\", "/") == artifact
    )


def _validate_existing_trace(events: list[dict[str, Any]]) -> None:
    for evidence_type, actor in VERIFY_ACTORS.items():
        expected_artifact = VERIFY_SUBAGENT_ARTIFACTS[evidence_type]
        role_events = [
            event
            for event in events
            if event.get("event") == "evidence_added"
            and event.get("phase") == "verify"
            and event.get("type") == evidence_type
        ]
        if role_events and not all(
            _matching_evidence_event(event, evidence_type, actor, expected_artifact)
            for event in role_events
        ):
            raise SystemExit(
                f"existing verify trace for type={evidence_type} has wrong actor or artifact; "
                "recover the invalid trace before assemble"
            )
    for evidence_type, kind in (
        ("correctness-review", "correctness"),
        ("maintainability-review", "maintainability"),
    ):
        evidence_indexes = [
            index
            for index, event in enumerate(events)
            if event.get("event") == "evidence_added"
            and event.get("phase") == "verify"
            and event.get("type") == evidence_type
        ]
        loop_indexes = [
            index
            for index, event in enumerate(events)
            if event.get("event") == "review_loop"
            and event.get("phase") == "verify"
            and event.get("kind") == kind
        ]
        if evidence_indexes and (not loop_indexes or min(loop_indexes) > min(evidence_indexes)):
            raise SystemExit(
                f"existing verify trace requires review_loop kind={kind} before "
                f"evidence_added type={evidence_type}; recover the trace before assemble"
            )


def _append_verify_trace(state_path: Path, state: dict[str, Any]) -> None:
    trace_path = trace_path_for(state_path, state)
    events = _current_verify_events(_read_trace(trace_path))
    _validate_existing_trace(events)

    for evidence_type in ("spec-conformance", "test-audit"):
        actor = VERIFY_ACTORS[evidence_type]
        artifact = VERIFY_SUBAGENT_ARTIFACTS[evidence_type]
        if not any(
            _matching_evidence_event(event, evidence_type, actor, artifact)
            for event in events
        ):
            append_trace(
                trace_path,
                "evidence_added",
                phase="verify",
                actor=actor,
                type=evidence_type,
                artifact=artifact,
            )
            events.append(
                {
                    "event": "evidence_added",
                    "phase": "verify",
                    "actor": actor,
                    "type": evidence_type,
                    "artifact": artifact,
                }
            )

    for evidence_type, kind in (
        ("correctness-review", "correctness"),
        ("maintainability-review", "maintainability"),
    ):
        actor = VERIFY_ACTORS[evidence_type]
        artifact = VERIFY_SUBAGENT_ARTIFACTS[evidence_type]
        has_evidence = any(
            _matching_evidence_event(event, evidence_type, actor, artifact)
            for event in events
        )
        has_loop = any(
            event.get("event") == "review_loop"
            and event.get("phase") == "verify"
            and event.get("kind") == kind
            for event in events
        )
        if not has_loop:
            append_trace(trace_path, "review_loop", phase="verify", kind=kind)
            events.append({"event": "review_loop", "phase": "verify", "kind": kind})
        if not has_evidence:
            append_trace(
                trace_path,
                "evidence_added",
                phase="verify",
                actor=actor,
                type=evidence_type,
                artifact=artifact,
            )
            events.append(
                {
                    "event": "evidence_added",
                    "phase": "verify",
                    "actor": actor,
                    "type": evidence_type,
                    "artifact": artifact,
                }
            )


def cmd_assemble(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    if state.get("phase") != "verify":
        raise SystemExit(f"review assemble requires phase=verify, got {state.get('phase')!r}")

    root = project_root_for_state(state_path)
    change_dir = change_dir_for_state(state_path)
    raw: dict[str, str] = {}
    for evidence_type, relative in VERIFY_SUBAGENT_ARTIFACTS.items():
        path = change_dir / relative
        if not path.is_file():
            raise SystemExit(f"raw reviewer output missing: {path}")
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            raise SystemExit(f"raw reviewer output empty: {path}")
        if REVIEW_TABLE_HEADER not in text:
            raise SystemExit(f"raw reviewer output lacks review table: {path}")
        raw[evidence_type] = text.rstrip()

    trace_path = trace_path_for(state_path, state)
    _validate_existing_trace(_current_verify_events(_read_trace(trace_path)))

    findings = collect_review_findings(state_path, state)
    task_gates_path = write_review_findings(state_path, state, findings)
    task_gates = read_yaml(task_gates_path)

    verification_report = change_dir / "verification-report.md"
    review_report = change_dir / "review-report.md"
    maintainability_report = change_dir / "maintainability-report.md"

    verification_report.write_text(
        "# Verification Report\n\n"
        "Generated by `<sppl> review assemble` from task gates and raw read-only reviewer outputs.\n\n"
        "## Testing Summary\n\n"
        f"{_testing_summary(task_gates)}\n\n"
        "## Spec Conformance Review\n\n"
        f"{raw['spec-conformance']}\n\n"
        "## Test Audit\n\n"
        f"{raw['test-audit']}\n\n"
        "## Verify Decision\n\n"
        f"{_verify_decision(findings)}\n",
        encoding="utf-8",
    )
    review_report.write_text(
        "# Review Report\n\n"
        "## Spec Conformance\n\n"
        f"{raw['spec-conformance']}\n\n"
        "## Correctness\n\n"
        f"{raw['correctness-review']}\n",
        encoding="utf-8",
    )
    maintainability_report.write_text(
        "# Maintainability Report\n\n"
        f"{raw['maintainability-review']}\n",
        encoding="utf-8",
    )

    dotted_set(state, "artifacts.verification_report", _artifact_value(verification_report, root))
    dotted_set(state, "artifacts.review_report", _artifact_value(review_report, root))
    dotted_set(
        state,
        "artifacts.maintainability_report",
        _artifact_value(maintainability_report, root),
    )
    write_yaml(state_path, state)
    _append_verify_trace(state_path, state)

    print(
        "review assemble: "
        f"reports=3 findings={len(findings)} task_gates={task_gates_path}"
    )
    return 0


def cmd_collect(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    findings = collect_review_findings(state_path, state)
    path = write_review_findings(state_path, state, findings)
    print(f"review collect: wrote {len(findings)} finding(s) to {path}")
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    if not task_gates_path_value:
        raise SystemExit("artifacts.task_gates is required")
    task_gates_path = Path(str(task_gates_path_value))
    if not task_gates_path.is_absolute():
        task_gates_path = project_root_for_state(state_path) / task_gates_path
    data = read_yaml(task_gates_path)
    findings = data.get("review_findings")
    if not isinstance(findings, list):
        raise SystemExit("review_findings missing; run review collect first")

    updated = False
    for index, item in enumerate(findings):
        if not isinstance(item, dict) or str(item.get("id")) != args.id:
            continue
        candidate = copy.deepcopy(item)
        candidate["status"] = args.status
        if args.resolution_task:
            candidate["resolution_task"] = args.resolution_task
        if args.fix_evidence:
            candidate["fix_evidence"] = args.fix_evidence
        if args.justification:
            candidate["justification"] = args.justification
        if args.user_confirmed:
            candidate["user_confirmed"] = True
        if args.non_goal_ref:
            candidate["non_goal_ref"] = args.non_goal_ref
        candidate.pop("source_changed_from_sha256", None)
        candidate_errors = review_finding_item_errors(state_path, [candidate])
        if candidate_errors:
            print("review resolve rejected:", file=sys.stderr)
            for error in candidate_errors:
                print(f"- {error}", file=sys.stderr)
            return 1
        findings[index] = candidate
        updated = True
        break
    if not updated:
        raise SystemExit(f"review finding not found: {args.id}")

    write_yaml(task_gates_path, data)
    errors = review_finding_errors(state_path, state)
    if errors:
        print("review resolve recorded, but gate still blocked:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"review resolve: {args.id} -> {args.status}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SPPL review finding management")
    sub = parser.add_subparsers(dest="command", required=True)

    collect = sub.add_parser("collect", help="Parse raw subagent tables into task-gates.yaml")
    collect.add_argument("--state", required=True)

    assemble = sub.add_parser(
        "assemble",
        help="Build verify reports, link artifacts, collect findings, and record trace",
    )
    assemble.add_argument("--state", required=True)

    resolve = sub.add_parser("resolve", help="Update a review finding status with evidence")
    resolve.add_argument("--state", required=True)
    resolve.add_argument("--id", required=True)
    resolve.add_argument("--status", required=True, choices=["fixed", "accepted", "non-goal"])
    resolve.add_argument("--resolution-task")
    resolve.add_argument("--fix-evidence")
    resolve.add_argument("--justification")
    resolve.add_argument("--user-confirmed", action="store_true")
    resolve.add_argument(
        "--non-goal-ref",
        help="Stable id from design-snapshot.yaml boundaries.non_goals, for example L3.NG1",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "collect":
        return cmd_collect(args)
    if args.command == "assemble":
        return cmd_assemble(args)
    if args.command == "resolve":
        return cmd_resolve(args)
    raise SystemExit(f"unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
