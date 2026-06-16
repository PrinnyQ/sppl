"""Shared SPPL phase-exit precondition checks."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from _architecture import architecture_snapshot_errors
from _assembly import application_assembly_errors
from _handoff import (
    compute_handoff_hash,
    context_hash,
    display_path,
    fingerprints_by_path,
    locked_tasks_scope_ids,
    resolve_artifact_path,
    source_identity,
    stale_tasks_scope_metadata_error,
    summarize_source,
    task_item_id,
)
from _schema_validate import validate_document_against_schema_file
from _hardening import (
    e2e_build_errors,
    events_since_latest_phase_enter,
    evidence_type_present,
    openspec_validation_errors,
    project_root_for_state,
    task_gates_hardening_errors,
    tasks_scope_change_errors,
)
from _review import non_waivable_review_finding_errors, review_finding_errors
from _request_contract import request_contract_errors
from _patterns import pattern_map_errors
from _test_report import (
    fresh_test_evidence_errors,
    required_verified_test_evidence_errors,
    test_report_evidence_errors,
)
from _yaml_io import change_dir_for_state, dotted_get, missing_requirements, read_yaml, trace_path_for

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"

WORKFLOW_PHASE_ORDER = {
    "full": ["open", "design", "prepare", "build", "verify", "archive", "done"],
    "hotfix": ["open", "build", "verify", "archive", "done"],
    "tweak": ["open", "build", "verify", "archive", "done"],
}

RETURN_PHASES = {
    "full": {"design", "prepare", "build"},
    "hotfix": {"build"},
    "tweak": {"build"},
}


def trace_events(trace_path: Path) -> list[dict[str, Any]]:
    if not trace_path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in trace_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def next_phase_for(state: dict[str, Any]) -> str | None:
    workflow = state.get("workflow", "full")
    phase = state.get("phase")
    phases = WORKFLOW_PHASE_ORDER.get(str(workflow), [])
    if phase not in phases:
        return None
    index = phases.index(str(phase))
    if index + 1 >= len(phases):
        return None
    return phases[index + 1]


def _delegation_evidence_errors(events: list[dict[str, Any]], required_types: list[str], phase: str | None = None) -> list[str]:
    errors: list[str] = []
    for evidence_type in required_types:
        if not evidence_type_present(events, evidence_type, phase=phase):
            suffix = f" in phase={phase}" if phase else ""
            errors.append(f"trace.jsonl missing evidence_added with type={evidence_type}{suffix}")
    return errors


def _user_confirmation_errors(events: list[dict[str, Any]]) -> list[str]:
    if evidence_type_present(events, "user-confirmation", phase="design"):
        return []
    return ["trace.jsonl missing evidence_added with type=user-confirmation for design.md"]


def _truthy(value: Any) -> bool:
    return value is True or str(value).lower() == "true"


def _falsey(value: Any) -> bool:
    return value is False or str(value).lower() == "false"


def _design_contract_errors(state: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    configuration_status = dotted_get(state, "configuration.status")
    if configuration_status not in {"confirmed", "not-applicable"}:
        errors.append("configuration.status: must be confirmed or not-applicable before exiting design")

    e2e_required = dotted_get(state, "verification.e2e.required")
    if not (_truthy(e2e_required) or _falsey(e2e_required)):
        errors.append("verification.e2e.required: must be true or false before exiting design")
    elif _truthy(e2e_required) and not dotted_get(state, "verification.e2e.command"):
        errors.append("verification.e2e.command: required when verification.e2e.required is true")
    elif _falsey(e2e_required) and not dotted_get(state, "verification.e2e.reason"):
        errors.append("verification.e2e.reason: required when verification.e2e.required is false")
    return errors


def _design_review_errors(state: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    expected = {
        "review.design.coverage": "passed",
        "review.design.adversarial": "passed",
        "review.design.blockers": "none",
    }
    for key, wanted in expected.items():
        value = dotted_get(state, key)
        if value != wanted:
            errors.append(f"{key}: must be {wanted} before exiting design")
    if dotted_get(state, "review.design.reviewer") not in {"main", "subagent"}:
        errors.append("review.design.reviewer: must be main or subagent before exiting design")
    return errors


_CLARIFICATION_ITEM_RE = re.compile(
    r"^\s*[-*]\s*\[(?P<status>[A-Za-z][A-Za-z0-9_-]*)\]\s*(?P<id>[A-Za-z0-9][A-Za-z0-9_.\-]*)?"
)
_CLOSED_CLARIFICATION_STATUSES = {"resolved", "assumption", "non-goal"}
_OPEN_CLARIFICATION_STATUSES = {"open", "pending"}
_INQUIRY_LEVEL_ORDER = ("L0", "L1", "L2", "L3", "L4", "L5")
_INQUIRY_LEVEL_INDEX = {level: index for index, level in enumerate(_INQUIRY_LEVEL_ORDER)}
_INQUIRY_LEVEL_METADATA_RE = re.compile(r"\blevel\s*[:=]\s*(L[0-9])\b", re.IGNORECASE)
_INQUIRY_LEVEL_ID_RE = re.compile(r"^(L[0-9])(?:[._:-]|$)", re.IGNORECASE)
_E2E_CONTRACT_ID_RE = re.compile(r"^L4[._:-]E2E$", re.IGNORECASE)
_NON_GOALS_HEADING_RE = re.compile(
    r"^\s{0,3}(?P<marks>#{1,6})\s+"
    r"(?:non[- ]?goals?|out of scope|非目标)\s*#*\s*$",
    re.IGNORECASE,
)


def _is_closed_e2e_contract_item(item_id: str | None) -> bool:
    if not item_id:
        return False
    return bool(_E2E_CONTRACT_ID_RE.match(item_id))


def _clarification_inquiry_level(line: str, item_id: str | None) -> tuple[str | None, str | None]:
    metadata_match = _INQUIRY_LEVEL_METADATA_RE.search(line)
    raw_level = metadata_match.group(1) if metadata_match else None
    if raw_level is None and item_id:
        id_match = _INQUIRY_LEVEL_ID_RE.match(item_id)
        if id_match:
            raw_level = id_match.group(1)
    if raw_level is None:
        return None, None

    level = raw_level.upper()
    if level not in _INQUIRY_LEVEL_INDEX:
        return None, f"invalid layered inquiry level {level}; allowed={list(_INQUIRY_LEVEL_ORDER)}"
    return level, None


def _layered_clarification_errors(layered_items: list[tuple[str, str]], *, require_all: bool) -> list[str]:
    if not layered_items:
        if require_all:
            return [
                "artifacts.clarifications missing layered inquiry levels: "
                "L0, L1, L2, L3, L4, L5 "
                "(expected list items like '- [resolved] L0.Q1: ...')"
            ]
        return []

    errors: list[str] = []
    seen: set[str] = set()
    highest_index = -1
    previous_level: str | None = None
    previous_index = -1
    for level, item_id in layered_items:
        index = _INQUIRY_LEVEL_INDEX[level]
        if index < previous_index:
            errors.append(
                "artifacts.clarifications layered inquiry order violation: "
                f"{level} ({item_id}) appears after {previous_level}"
            )
        previous_level = level
        previous_index = max(previous_index, index)
        highest_index = max(highest_index, index)
        seen.add(level)

    highest_level = _INQUIRY_LEVEL_ORDER[highest_index]
    required_levels = _INQUIRY_LEVEL_ORDER if require_all else _INQUIRY_LEVEL_ORDER[: highest_index + 1]
    for expected in required_levels:
        if expected not in seen:
            if require_all:
                errors.append(f"artifacts.clarifications missing layered inquiry level {expected} for full workflow")
            else:
                errors.append(
                    "artifacts.clarifications missing layered inquiry level "
                    f"{expected} before {highest_level}"
                )
    return errors


def _markdown_non_goals_section(markdown: str) -> str | None:
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        match = _NON_GOALS_HEADING_RE.match(line)
        if not match:
            continue
        level = len(match.group("marks"))
        section: list[str] = []
        for candidate in lines[index + 1:]:
            heading = re.match(r"^\s{0,3}(#{1,6})\s+", candidate)
            if heading and len(heading.group(1)) <= level:
                break
            section.append(candidate)
        return "\n".join(section)
    return None


def _contains_stable_id(text: str, item_id: str) -> bool:
    pattern = re.compile(
        rf"(?<![A-Za-z0-9_.\-])(?:\[{re.escape(item_id)}\]|{re.escape(item_id)})(?![A-Za-z0-9_.\-])",
        re.IGNORECASE,
    )
    return bool(pattern.search(text))


def _non_goal_sync_errors(state: dict[str, Any], non_goal_ids: list[str]) -> list[str]:
    if not non_goal_ids:
        return []
    errors: list[str] = []
    proposal_value = dotted_get(state, "artifacts.proposal")
    proposal_path = Path(str(proposal_value)) if proposal_value else None
    if not proposal_path or not proposal_path.is_file():
        return ["artifacts.proposal is required to persist clarification non-goals"]

    section = _markdown_non_goals_section(proposal_path.read_text(encoding="utf-8", errors="replace"))
    if section is None:
        errors.append("proposal.md missing a ## Non-Goals section for clarification non-goals")
    else:
        for item_id in non_goal_ids:
            if not _contains_stable_id(section, item_id):
                errors.append(f"proposal.md Non-Goals missing stable id [{item_id}]")

    snapshot_value = dotted_get(state, "artifacts.design_snapshot")
    snapshot_path = Path(str(snapshot_value)) if snapshot_value else None
    if snapshot_path and snapshot_path.is_file():
        try:
            snapshot = read_yaml(snapshot_path)
        except SystemExit:
            snapshot = {}
        boundaries = snapshot.get("boundaries")
        values = boundaries.get("non_goals") if isinstance(boundaries, dict) else None
        snapshot_text = "\n".join(str(value) for value in values) if isinstance(values, list) else ""
        for item_id in non_goal_ids:
            if not _contains_stable_id(snapshot_text, item_id):
                errors.append(f"design-snapshot.yaml boundaries.non_goals missing stable id [{item_id}]")
    return errors


def _clarification_errors(state: dict[str, Any]) -> list[str]:
    path_value = dotted_get(state, "artifacts.clarifications")
    if not path_value:
        return []
    path = Path(str(path_value))
    if not path.exists():
        return []

    items = 0
    errors: list[str] = []
    layered_items: list[tuple[str, str]] = []
    non_goal_ids: list[str] = []
    has_closed_e2e_contract = False
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _CLARIFICATION_ITEM_RE.match(line)
        if not match:
            continue
        items += 1
        status = match.group("status").lower()
        item_id = match.group("id") or line.strip()
        if status in _OPEN_CLARIFICATION_STATUSES:
            errors.append(f"artifacts.clarifications has open clarification {item_id}: status={status}")
        elif status not in _CLOSED_CLARIFICATION_STATUSES:
            allowed = sorted(_CLOSED_CLARIFICATION_STATUSES | _OPEN_CLARIFICATION_STATUSES)
            errors.append(f"artifacts.clarifications has invalid status for {item_id}: {status!r}; allowed={allowed}")
        elif status == "non-goal":
            stable_id = match.group("id")
            if not stable_id:
                errors.append("artifacts.clarifications non-goal item must have a stable id such as L3.NG1")
            else:
                non_goal_ids.append(stable_id)
        elif _is_closed_e2e_contract_item(match.group("id")):
            has_closed_e2e_contract = True

        level, level_error = _clarification_inquiry_level(line, match.group("id"))
        if level_error:
            errors.append(f"artifacts.clarifications {item_id}: {level_error}")
        elif level:
            layered_items.append((level, item_id))

    if items == 0:
        errors.append(
            "artifacts.clarifications must contain at least one clarification item "
            "(expected list items like '- [resolved] L0.Q1: ...')"
        )
    errors.extend(_layered_clarification_errors(layered_items, require_all=state.get("workflow") == "full"))
    if state.get("workflow") == "full" and items > 0 and not has_closed_e2e_contract:
        errors.append(
            "artifacts.clarifications missing closed E2E Verification Contract item "
            "(expected e.g. '- [resolved] L4.E2E: e2e=<level>; env=<requirements>; standard=<criteria>')"
        )
    errors.extend(_non_goal_sync_errors(state, non_goal_ids))
    return errors


def return_to_design_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    events = trace_events(trace_path_for(state_path, state))
    if not events or events[-1].get("event") != "clarification_needed":
        return ["trace.jsonl latest event must be clarification_needed before returning to design"]
    return []


_TASKS_MD_ITEM_RE = re.compile(r"^\s*[-*]\s*\[(?P<mark>[ xX])\]\s*(?P<text>.+)")
_COMPLETION_BYPASS_KEYWORDS = re.compile(
    r"延期补充|延后补充|deferred|后续|暂不实现|TODO|待实现|推迟|"
    r"跳过|未实现|未验证|无法验证|无法完成|"
    r"\bskip(?:ped)?\b|\bblocked\b|not implemented|not verified|"
    r"cannot verify|unable to verify",
    re.IGNORECASE,
)


def _has_non_goal_ref(text: str) -> bool:
    normalized = text.lower()
    return "non-goal" in normalized or "non_goal" in normalized


def _completion_bypass_text(text: str) -> bool:
    return bool(_COMPLETION_BYPASS_KEYWORDS.search(text)) and not _has_non_goal_ref(text)


def _tasks_md_ids(tasks_md_path: Path) -> list[str]:
    if not tasks_md_path.exists():
        return []
    ids: list[str] = []
    for line in tasks_md_path.read_text(encoding="utf-8").splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if match and (task_id := task_item_id(match.group("text"))):
            ids.append(task_id)
    return ids


def tasks_md_status(state: dict[str, Any]) -> list[str]:
    tasks_md_path_value = dotted_get(state, "artifacts.tasks")
    if not tasks_md_path_value:
        return ["tasks.md: path not configured in artifacts.tasks"]
    tasks_md_path = Path(str(tasks_md_path_value))
    if not tasks_md_path.exists():
        return [f"tasks.md: file not found ({tasks_md_path_value})"]

    warnings: list[str] = []
    total = 0
    incomplete = 0
    deferred_count = 0

    for line in tasks_md_path.read_text(encoding="utf-8").splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if not match:
            continue
        total += 1
        mark = match.group("mark")
        text = match.group("text").strip()
        if mark == " ":
            incomplete += 1
        elif mark.lower() == "x" and _completion_bypass_text(text):
            deferred_count += 1

    if total == 0:
        warnings.append("tasks.md: no task items found")
    if incomplete > 0:
        warnings.append(f"tasks.md: {incomplete}/{total} tasks incomplete")
    if deferred_count > 0:
        warnings.append(f"tasks.md: {deferred_count} deferred items marked [x] without non-goal")
    return warnings


def _tasks_md_completion_errors(state: dict[str, Any]) -> list[str]:
    tasks_md_path_value = dotted_get(state, "artifacts.tasks")
    if not tasks_md_path_value:
        return ["artifacts.tasks: not set; tasks.md is required as primary fact source"]
    tasks_md_path = Path(str(tasks_md_path_value))
    if not tasks_md_path.exists():
        return [f"artifacts.tasks: file not found ({tasks_md_path_value})"]

    errors: list[str] = []
    total = 0
    incomplete = 0
    deferred_as_done: list[str] = []

    for line in tasks_md_path.read_text(encoding="utf-8").splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if not match:
            continue
        total += 1
        mark = match.group("mark")
        text = match.group("text").strip()
        if mark == " ":
            incomplete += 1
        elif mark.lower() == "x" and _completion_bypass_text(text):
            deferred_as_done.append(text[:80])

    if total == 0:
        errors.append("tasks.md contains no task items (expected - [ ] or - [x] entries)")
    if incomplete > 0:
        errors.append(f"tasks.md: {incomplete}/{total} tasks incomplete; all must be [x] before phase exit")
    for item in deferred_as_done[:3]:
        errors.append(f"tasks.md: skipped/deferred item marked [x] without non-goal declaration: '{item}'")
    if len(deferred_as_done) > 3:
        errors.append(f"tasks.md: ...and {len(deferred_as_done) - 3} more skipped/deferred items")
    return errors


def _tasks_coverage_errors(state: dict[str, Any]) -> list[str]:
    tasks_md_path_value = dotted_get(state, "artifacts.tasks")
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    if not tasks_md_path_value or not task_gates_path_value:
        return []
    tasks_md_path = Path(str(tasks_md_path_value))
    task_gates_path = Path(str(task_gates_path_value))
    if not tasks_md_path.exists() or not task_gates_path.exists():
        return []
    expected = _tasks_md_ids(tasks_md_path)
    if not expected:
        return []
    data = read_yaml(task_gates_path)
    gate_ids = {item.get("id") for item in data.get("tasks", []) if isinstance(item, dict)}
    missing = [task_id for task_id in expected if task_id not in gate_ids]
    if missing:
        return [f"task-gates.yaml missing tasks from tasks.md: {', '.join(missing)}"]
    return []


def task_gates_evidence_quality(state: dict[str, Any]) -> list[str]:
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    if not task_gates_path_value:
        return []
    path = Path(str(task_gates_path_value))
    if not path.exists():
        return []
    try:
        data = read_yaml(path)
    except SystemExit:
        return [f"task-gates.yaml: cannot read {path}"]

    warnings: list[str] = []
    results = data.get("task_results")
    if not isinstance(results, list):
        return []

    empty_evidence = 0
    claimed_only = 0
    for result in results:
        if not isinstance(result, dict) or result.get("status") != "pass":
            continue
        evidence = result.get("evidence")
        if not evidence or not isinstance(evidence, list) or len(evidence) == 0:
            empty_evidence += 1
        elif all(isinstance(e, dict) and e.get("level") == "claimed" for e in evidence):
            claimed_only += 1

    if empty_evidence > 0:
        warnings.append(f"task-gates.yaml: {empty_evidence} task(s) have status=pass with empty evidence")
    if claimed_only > 0:
        warnings.append(f"task-gates.yaml: {claimed_only} task(s) have only claimed-level evidence")
    return warnings


def tasks_md_vs_task_gates_conflict(state: dict[str, Any]) -> list[str]:
    tasks_md_path_value = dotted_get(state, "artifacts.tasks")
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    if not tasks_md_path_value or not task_gates_path_value:
        return []
    tasks_md_path = Path(str(tasks_md_path_value))
    task_gates_path = Path(str(task_gates_path_value))
    if not tasks_md_path.exists() or not task_gates_path.exists():
        return []

    total = 0
    complete = 0
    for line in tasks_md_path.read_text(encoding="utf-8").splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if not match:
            continue
        total += 1
        if match.group("mark").lower() == "x":
            complete += 1

    try:
        data = read_yaml(task_gates_path)
    except SystemExit:
        return []
    results = data.get("task_results")
    if not isinstance(results, list):
        return []
    gate_pass = sum(1 for result in results if isinstance(result, dict) and result.get("status") == "pass")
    gate_total = len(results)

    if total > 0 and complete < total and gate_pass == gate_total and gate_total > 0:
        return [f"CONFLICT: tasks.md {complete}/{total} complete but task-gates.yaml {gate_pass}/{gate_total} pass"]
    return []


def _task_gates_errors(state: dict[str, Any], events: list[dict[str, Any]] | None = None, state_path: Path | None = None) -> list[str]:
    task_gates = dotted_get(state, "artifacts.task_gates")
    if not task_gates:
        return ["artifacts.task_gates"]
    path = Path(str(task_gates))
    if not path.exists():
        return [f"artifacts.task_gates ({task_gates})"]
    data = read_yaml(path)
    tasks = data.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        return [f"{task_gates}: tasks must be a non-empty list"]
    results = data.get("task_results")
    if not isinstance(results, list):
        return [f"{task_gates}: task_results must be present before phase exit"]
    result_by_id = {item.get("id"): item for item in results if isinstance(item, dict)}
    errors: list[str] = []
    for task in tasks:
        if not isinstance(task, dict):
            errors.append(f"{task_gates}: task entry must be a mapping")
            continue
        task_id = task.get("id")
        if not task_id:
            errors.append(f"{task_gates}: task missing id")
            continue
        result = result_by_id.get(task_id)
        if not result:
            errors.append(f"{task_gates}: task_results missing {task_id}")
            continue
        if result.get("status") != "pass":
            errors.append(f"{task_gates}: task_results {task_id} status is {result.get('status')!r}, expected 'pass'")
            continue
        evidence = result.get("evidence")
        if not evidence or not isinstance(evidence, list) or len(evidence) == 0:
            errors.append(f"{task_gates}: task_results {task_id} has status=pass but empty evidence")
            continue
        has_non_claimed = any(
            isinstance(e, dict) and e.get("level") in ("observed", "verified")
            for e in evidence
        )
        if not has_non_claimed:
            errors.append(f"{task_gates}: task_results {task_id} has only claimed-level evidence; hard gate requires observed or verified")
        bypass_notes: list[str] = []
        for item in evidence:
            if not isinstance(item, dict):
                continue
            for key in ("result", "reason", "note", "summary", "description"):
                value = item.get(key)
                if isinstance(value, str) and _completion_bypass_text(value):
                    bypass_notes.append(f"{key}={value[:80]!r}")
        if bypass_notes:
            errors.append(
                f"{task_gates}: task_results {task_id} status=pass contains "
                "skipped/deferred/blocked evidence without non-goal declaration: "
                + "; ".join(bypass_notes[:3])
            )
    if events is not None:
        errors.extend(task_gates_hardening_errors(state, events, state_path=state_path))
    return errors


def _light_workflow_open_errors(state: dict[str, Any], events: list[dict[str, Any]]) -> list[str]:
    workflow = state.get("workflow")
    if workflow not in {"hotfix", "tweak"}:
        return []

    errors: list[str] = []
    if not dotted_get(state, "change.base_ref"):
        errors.append(f"change.base_ref: required before exiting open for workflow={workflow}")
    for key in ("artifacts.tasks", "artifacts.task_gates"):
        value = dotted_get(state, key)
        if not value:
            errors.append(f"{key}: required before exiting open for workflow={workflow}")
            continue
        if not Path(str(value)).exists():
            errors.append(f"{key}: file not found ({value})")

    if workflow == "hotfix":
        has_repro = any(
            evidence_type_present(events, evidence_type, phase="open")
            for evidence_type in ("bug-reproduction", "reproduction-impossible")
        )
        if not has_repro:
            errors.append(
                "trace.jsonl missing evidence_added type=bug-reproduction "
                "or type=reproduction-impossible in phase=open"
            )
    if workflow == "tweak":
        errors.extend(_delegation_evidence_errors(events, ["no-behavior-change-intent"], phase="open"))
    return errors


def _execution_field_errors(state: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("execution.isolation", "execution.build_mode", "execution.tdd_policy", "change.base_ref"):
        value = dotted_get(state, key)
        if value in (None, "", "null"):
            errors.append(f"{key}: must be set before exiting prepare")
    return errors


def _baseline_errors(state: dict[str, Any]) -> list[str]:
    status = dotted_get(state, "environment.baseline_status")
    if status not in {"pass", "blocked"}:
        return ["environment.baseline_status: must be pass or blocked before exiting prepare"]
    return []


def _e2e_snapshot_errors(state: dict[str, Any]) -> list[str]:
    if not _truthy(dotted_get(state, "verification.e2e.required")):
        return []
    errors: list[str] = []
    if not dotted_get(state, "verification.e2e.command"):
        errors.append("verification.e2e.command: required when verification.e2e.required is true")
    status = dotted_get(state, "environment.e2e_snapshot_status")
    if status not in {"pass", "blocked"}:
        errors.append("environment.e2e_snapshot_status: must be pass or blocked before exiting prepare when e2e is required")
    return errors


def _successful_command_run_errors(events: list[dict[str, Any]]) -> list[str]:
    for event in events_since_latest_phase_enter(events, "build"):
        if event.get("event") != "command_run" or event.get("phase") != "build":
            continue
        try:
            exit_code = int(str(event.get("exit_code")))
        except (TypeError, ValueError):
            continue
        if exit_code == 0:
            return []
    return ["trace.jsonl missing successful command_run in phase=build before exiting build"]


def _workspace_isolation_errors(state: dict[str, Any], events: list[dict[str, Any]]) -> list[str]:
    if state.get("workflow") != "full":
        return []
    isolation = dotted_get(state, "execution.isolation")
    if isolation not in {"branch", "worktree"}:
        return ["execution.isolation: must be branch or worktree before exiting build"]
    if not evidence_type_present(events, "workspace-isolation-confirmed", phase="build"):
        return ["trace.jsonl missing evidence_added with type=workspace-isolation-confirmed in phase=build"]
    return []


def _task_failure_balance_errors(events: list[dict[str, Any]]) -> list[str]:
    open_failures: dict[str, int] = {}
    for event in events:
        task_id = event.get("task_id")
        if not task_id:
            continue
        if event.get("event") == "task_failed":
            open_failures[str(task_id)] = open_failures.get(str(task_id), 0) + 1
        elif event.get("event") == "task_recovered":
            count = open_failures.get(str(task_id), 0)
            if count > 0:
                open_failures[str(task_id)] = count - 1
    unmatched = [task_id for task_id, count in open_failures.items() if count > 0]
    if unmatched:
        return [f"trace.jsonl has unmatched task_failed events: {', '.join(sorted(unmatched))}"]
    return []


VERIFY_SUBAGENT_ACTORS: dict[str, str] = {
    "spec-conformance": "subagent:openspec-conformance-checker",
    "test-audit": "subagent:test-auditor",
    "correctness-review": "subagent:correctness-reviewer",
    "maintainability-review": "subagent:maintainability-reviewer",
}

VERIFY_SUBAGENT_ARTIFACTS: dict[str, str] = {
    "spec-conformance": ".sppl/subagents/openspec-conformance-checker.md",
    "test-audit": ".sppl/subagents/test-auditor.md",
    "correctness-review": ".sppl/subagents/correctness-reviewer.md",
    "maintainability-review": ".sppl/subagents/maintainability-reviewer.md",
}

VERIFY_REVIEW_LOOP_KINDS: dict[str, str] = {
    "correctness-review": "correctness",
    "maintainability-review": "maintainability",
}

SUBAGENT_REVIEW_TABLE_HEADER = "| priority | severity | area | finding | evidence | required_action |"

VERIFICATION_REPORT_SECTIONS = ("## Testing Summary", "## Verify Decision")


def _verify_subagent_actor_errors(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for evidence_type, expected_actor in VERIFY_SUBAGENT_ACTORS.items():
        for event in events:
            if event.get("event") != "evidence_added":
                continue
            if event.get("phase") != "verify" or event.get("type") != evidence_type:
                continue
            actor = str(event.get("actor", "main"))
            if actor != expected_actor:
                errors.append(
                    f"trace.jsonl evidence_added type={evidence_type} requires actor={expected_actor}, "
                    f"got {actor!r}; dispatch read-only subagent — main agent must not self-review"
                )
    return errors


def _verify_subagent_artifact_errors(
    state_path: Path,
    events: list[dict[str, Any]],
) -> list[str]:
    errors: list[str] = []
    root = project_root_for_state(state_path)
    change_dir = change_dir_for_state(state_path)
    try:
        change_rel = change_dir.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        change_rel = change_dir.as_posix()

    for evidence_type, expected in VERIFY_SUBAGENT_ARTIFACTS.items():
        expected_values = {expected, f"{change_rel}/{expected}"}
        for event in events:
            if event.get("event") != "evidence_added":
                continue
            if event.get("phase") != "verify" or event.get("type") != evidence_type:
                continue
            artifact = str(event.get("artifact", ""))
            normalized = artifact.replace("\\", "/")
            while normalized.startswith("./"):
                normalized = normalized[2:]
            if normalized not in expected_values:
                errors.append(
                    f"trace.jsonl evidence_added type={evidence_type} must artifact "
                    f"{expected} (raw subagent output), got {artifact!r}"
                )
                continue

            artifact_path = change_dir / expected if normalized == expected else root / normalized
            if not artifact_path.exists():
                errors.append(f"subagent artifact missing for type={evidence_type}: {artifact}")
                continue
            text = artifact_path.read_text(encoding="utf-8")
            if not text.strip():
                errors.append(f"subagent artifact is empty for type={evidence_type}: {artifact}")
            if SUBAGENT_REVIEW_TABLE_HEADER not in text:
                errors.append(
                    f"subagent artifact for type={evidence_type} lacks review table: {artifact}"
                )
    return errors


def _verify_review_loop_errors(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for evidence_type, kind in VERIFY_REVIEW_LOOP_KINDS.items():
        evidence_indexes = [
            index for index, event in enumerate(events)
            if event.get("event") == "evidence_added"
            and event.get("phase") == "verify"
            and event.get("type") == evidence_type
        ]
        if not evidence_indexes:
            continue
        loop_indexes = [
            index for index, event in enumerate(events)
            if event.get("event") == "review_loop"
            and event.get("phase") == "verify"
            and event.get("kind") == kind
        ]
        if not loop_indexes:
            errors.append(
                f"trace.jsonl missing review_loop kind={kind} before evidence_added type={evidence_type}"
            )
            continue
        if min(loop_indexes) > min(evidence_indexes):
            errors.append(
                f"trace.jsonl review_loop kind={kind} must precede evidence_added type={evidence_type}"
            )
    return errors


def _verify_report_format_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    root = project_root_for_state(state_path)
    change_dir = change_dir_for_state(state_path)

    def _read_report(artifact_key: str, default_name: str) -> tuple[Path | None, str]:
        value = dotted_get(state, f"artifacts.{artifact_key}")
        path = resolve_artifact_path(str(value), root) if value else change_dir / default_name
        if path is None or not path.exists():
            return None, ""
        return path, path.read_text(encoding="utf-8")

    for artifact_key, default_name in (
        ("review_report", "review-report.md"),
        ("maintainability_report", "maintainability-report.md"),
    ):
        path, text = _read_report(artifact_key, default_name)
        if path is None:
            continue
        if SUBAGENT_REVIEW_TABLE_HEADER not in text:
            errors.append(
                f"{path.name} missing subagent review table; "
                "dispatch subagent reviewer — main agent must not hand-write pass reports"
            )

    ver_path, ver_text = _read_report("verification_report", "verification-report.md")
    if ver_path is not None:
        for section in VERIFICATION_REPORT_SECTIONS:
            if section not in ver_text:
                errors.append(f"{ver_path.name} missing {section}; verify report must include subagent audit tables")

    return errors


def _verify_evidence_errors(
    state_path: Path,
    state: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    require_verification_pass: bool = True,
) -> list[str]:
    verify_events = events_since_latest_phase_enter(events, "verify")
    required = [
        "openspec-validate-pass",
        "test-audit",
        "spec-conformance",
        "correctness-review",
        "maintainability-review",
    ]
    if require_verification_pass:
        required.append("verification-pass")
    errors = _delegation_evidence_errors(verify_events, required, phase="verify")
    errors.extend(_verify_subagent_actor_errors(verify_events))
    errors.extend(_verify_subagent_artifact_errors(state_path, verify_events))
    errors.extend(_verify_review_loop_errors(verify_events))
    if _truthy(dotted_get(state, "review.cross_model.enabled")):
        if not dotted_get(state, "review.cross_model.reviewer_model"):
            errors.append("review.cross_model.reviewer_model: required when cross_model.enabled is true")
        errors.extend(_delegation_evidence_errors(verify_events, ["cross-model-review"], phase="verify"))
    if state.get("workflow") == "hotfix":
        build_events = events_since_latest_phase_enter(events, "build")
        errors.extend(_delegation_evidence_errors(build_events, ["root-cause-eliminated"], phase="build"))
    if state.get("workflow") == "tweak":
        errors.extend(
            _delegation_evidence_errors(
                verify_events,
                ["no-behavior-change-confirmed"],
                phase="verify",
            )
        )
    return errors


def _archive_command_errors(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    if not evidence_type_present(events, "sppl-archive-wrapper", phase="archive"):
        errors.append(
            "trace.jsonl missing evidence_added type=sppl-archive-wrapper in phase=archive; "
            "run <sppl> archive instead of calling openspec archive directly"
        )
    command_runs = [
        event for event in events
        if event.get("event") == "command_run" and event.get("phase") == "archive"
    ]
    if not command_runs:
        errors.append("trace.jsonl missing command_run for 'openspec archive <name>'")
        return errors
    latest = command_runs[-1]
    command = str(latest.get("command", ""))
    if "openspec archive" not in command:
        errors.append(
            "trace.jsonl latest command_run is not 'openspec archive ...': "
            f"command={command!r}"
        )
        return errors
    if "--skip-specs" in command or "--no-validate" in command:
        errors.append("trace.jsonl latest 'openspec archive' command used forbidden --skip-specs/--no-validate")
    try:
        normalized = int(str(latest.get("exit_code")))
    except (TypeError, ValueError):
        errors.append(f"trace.jsonl latest 'openspec archive' command_run has non-numeric exit_code={latest.get('exit_code')!r}")
        return errors
    if normalized != 0:
        errors.append(f"trace.jsonl latest 'openspec archive' command_run failed with exit_code={normalized}")
    return errors


def _archive_location_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    normalized_state = state_path.as_posix().replace("\\", "/")
    if "/openspec/changes/archive/" not in f"/{normalized_state}":
        errors.append("state path must be under openspec/changes/archive/<date-name> before done")

    change_name = dotted_get(state, "change.name")
    if change_name:
        archive_dir = change_dir_for_state(state_path)
        archive_root = archive_dir.parent
        changes_dir = archive_root.parent
        if archive_root.name == "archive":
            active_dir = changes_dir / str(change_name)
            if active_dir.exists():
                errors.append(f"active change directory still exists: {active_dir.as_posix()}")

        old_prefix = f"openspec/changes/{change_name}/"
        stale_artifacts = []
        artifacts = state.get("artifacts")
        if isinstance(artifacts, dict):
            for key, value in artifacts.items():
                if not isinstance(value, str):
                    continue
                normalized_value = value.replace("\\", "/")
                if normalized_value.startswith(old_prefix) or f"/{old_prefix}" in normalized_value:
                    stale_artifacts.append(f"artifacts.{key}")
            for key in ("trace", "run_summary", "scorecard"):
                value = artifacts.get(key)
                if isinstance(value, str) and "openspec/changes/archive/" not in value.replace("\\", "/"):
                    errors.append(f"artifacts.{key} must point to archived path before done")
        if stale_artifacts:
            errors.append("stale pre-archive artifact paths: " + ", ".join(sorted(stale_artifacts)))
    return errors


def _implementation_branch_errors(state: dict[str, Any], events: list[dict[str, Any]]) -> list[str]:
    isolation = dotted_get(state, "execution.isolation")
    if isolation not in {"branch", "worktree"}:
        return []
    if not evidence_type_present(events, "implementation-branch-handled", phase="archive"):
        return ["trace.jsonl missing evidence_added with type=implementation-branch-handled in phase=archive"]
    return []


def _git_diff_name_only(root: Path, args: list[str]) -> list[str]:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        return []
    return [line.strip().replace("\\", "/") for line in result.stdout.splitlines() if line.strip()]


def _implementation_changed_files(state_path: Path, state: dict[str, Any]) -> list[str]:
    root = project_root_for_state(state_path)
    base_ref = dotted_get(state, "change.base_ref")
    if base_ref:
        paths = set(_git_diff_name_only(root, ["diff", "--name-only", str(base_ref)]))
    else:
        paths = set(_git_diff_name_only(root, ["diff", "--name-only", "HEAD"]))
        paths.update(_git_diff_name_only(root, ["diff", "--name-only", "--cached"]))
    change_name = dotted_get(state, "change.name")
    change_prefix = f"openspec/changes/{change_name}/" if change_name else "openspec/changes/"
    return sorted(path for path in paths if not path.startswith(change_prefix))


def verify_ritual_incomplete_warnings(state_path: Path, state: dict[str, Any]) -> list[str]:
    """Detect verify phase shortcuts: reports without ritual, bogus trace evidence."""
    if state.get("phase") != "verify":
        return []

    change_dir = change_dir_for_state(state_path)
    events = trace_events(trace_path_for(state_path, state))
    warnings: list[str] = []

    for event in events:
        if event.get("event") != "evidence_added":
            continue
        evidence_type = str(event.get("type", ""))
        if evidence_type.startswith(('"', "'")) or evidence_type.endswith(('"', "'")):
            warnings.append(
                f"verify_ritual: invalid evidence_added type={evidence_type!r}; "
                "use --data type=<name> --data artifact=<path> without quotes"
            )
        if "result" in event and not event.get("artifact"):
            warnings.append(
                "verify_ritual: evidence_added uses result= without artifact=; "
                "see skills/sppl/reference/trace-events.md"
            )

    report_checks = (
        ("verification_report", "verification-report.md", "verification-pass"),
        ("review_report", "review-report.md", "correctness-review"),
        ("maintainability_report", "maintainability-report.md", "maintainability-review"),
    )
    partial_reports = any((change_dir / name).exists() for _, name, _ in report_checks)
    if not partial_reports and not warnings:
        return []

    for artifact_key, default_name, evidence_type in report_checks:
        if not (change_dir / default_name).exists():
            continue
        if not dotted_get(state, f"artifacts.{artifact_key}"):
            warnings.append(
                f"verify_ritual: {default_name} on disk but artifacts.{artifact_key} unset; "
                "use `<sppl> state set`, never hand-edit .sppl.yaml"
            )
        if evidence_type == "verification-pass":
            continue
        if not evidence_type_present(events, evidence_type, phase="verify"):
            warnings.append(
                f"verify_ritual: {default_name} exists but trace missing "
                f"evidence_added type={evidence_type}"
            )

    if partial_reports and not evidence_type_present(events, "openspec-validate-pass", phase="verify"):
        warnings.append(
            "verify_ritual: run `<sppl> openspec validate --state ... --phase verify --json`; "
            "do not hand-write openspec-validate-pass trace with result="
        )
    for required in ("test-audit", "spec-conformance"):
        if partial_reports and not evidence_type_present(events, required, phase="verify"):
            warnings.append(f"verify_ritual: missing evidence_added type={required} in phase=verify")

    for evidence_type, expected_actor in VERIFY_SUBAGENT_ACTORS.items():
        for event in events:
            if event.get("event") != "evidence_added" or event.get("phase") != "verify":
                continue
            if event.get("type") != evidence_type:
                continue
            actor = str(event.get("actor", "main"))
            if actor != expected_actor:
                warnings.append(
                    f"verify_ritual: type={evidence_type} has actor={actor!r}, expected {expected_actor}; "
                    "re-dispatch subagent, do not self-review"
                )

    for default_name in ("review-report.md", "maintainability-report.md"):
        path = change_dir / default_name
        if path.exists():
            text = path.read_text(encoding="utf-8")
            if SUBAGENT_REVIEW_TABLE_HEADER not in text:
                warnings.append(
                    f"verify_ritual: {default_name} lacks subagent review table; "
                    "main-agent-written md is not accepted"
                )

    return warnings


def verify_exit_pending_assessment(state_path: Path, state: dict[str, Any]) -> dict[str, Any]:
    """Detect illegal pause: verify ritual complete but phase never advanced to archive."""
    if state.get("phase") != "verify":
        return {"pending": False}

    if tasks_md_status(state):
        return {"pending": False}

    missing = transition_precondition_errors(
        state_path,
        state,
        "verify",
        "archive",
        for_verify_exit=True,
    )
    if missing:
        return {"pending": False}

    return {
        "pending": True,
        "reason": "verify->archive preconditions pass but phase is still verify",
        "action": "run <sppl> verify-exit --state <path> immediately (do not summarize and wait)",
    }


def build_exit_pending_assessment(state_path: Path, state: dict[str, Any]) -> dict[str, Any]:
    """Detect illegal pause: build work looks done but phase never advanced to verify."""
    if state.get("phase") != "build":
        return {"pending": False}

    if tasks_md_status(state):
        return {"pending": False}

    missing = transition_precondition_errors(state_path, state, "build", "verify")
    if missing:
        return {"pending": False}

    return {
        "pending": True,
        "reason": "tasks.md complete and build->verify preconditions pass, but phase is still build",
        "action": "run <sppl> build-exit --state <path> immediately (do not summarize and wait)",
    }


def premature_main_spec_warnings(state_path: Path, state: dict[str, Any]) -> list[str]:
    """Warn when delta specs landed in openspec/specs/ before archive."""
    phase = str(state.get("phase", ""))
    if phase not in ("design", "prepare", "build", "verify"):
        return []
    if state.get("workflow") != "full":
        return []

    change_name = dotted_get(state, "change.name")
    if not change_name:
        return []

    change_specs_dir = change_dir_for_state(state_path) / "specs"
    if change_specs_dir.is_dir() and any(change_specs_dir.rglob("*.md")):
        return []

    root = project_root_for_state(state_path)
    base_ref = dotted_get(state, "change.base_ref")
    if base_ref:
        paths = _git_diff_name_only(root, ["diff", "--name-only", str(base_ref)])
    else:
        paths = _git_diff_name_only(root, ["diff", "--name-only", "HEAD"])
        paths.extend(_git_diff_name_only(root, ["diff", "--name-only", "--cached"]))

    main_spec_changes = sorted({
        path for path in paths
        if path.startswith("openspec/specs/") and path.endswith("/spec.md")
    })
    if not main_spec_changes:
        return []

    preview = ", ".join(main_spec_changes[:3])
    suffix = "..." if len(main_spec_changes) > 3 else ""
    return [
        "openspec_path: main specs modified at openspec/specs/ "
        f"({preview}{suffix}) but no delta specs under "
        f"openspec/changes/{change_name}/specs/; keep deltas in the change dir until "
        "`openspec archive` promotes them (copy/move into change dir or revert main specs)"
    ]


def _locked_handoff_sources(
    state_path: Path,
    state: dict[str, Any],
    *,
    tasks_scope_normalized: bool,
) -> tuple[list[dict[str, Any]] | None, set[str] | None]:
    root = project_root_for_state(state_path)
    locked_sources: list[dict[str, Any]] | None = None
    locked_task_ids: set[str] | None = None
    ctx_value = dotted_get(state, "handoff.design_context")
    ctx_path = resolve_artifact_path(ctx_value, root) if ctx_value else None
    if tasks_scope_normalized and ctx_path and ctx_path.exists():
        try:
            payload = json.loads(ctx_path.read_text(encoding="utf-8"))
            raw_locked = payload.get("sources", [])
            if isinstance(raw_locked, list):
                locked_sources = raw_locked
                locked_task_ids = locked_tasks_scope_ids(locked_sources)
        except json.JSONDecodeError:
            pass
    return locked_sources, locked_task_ids


def handoff_drift_details(
    state_path: Path,
    state: dict[str, Any],
    *,
    tasks_scope_normalized: bool = False,
) -> list[str]:
    """Per-path fingerprint diff when the design handoff lock no longer matches."""
    if state.get("workflow") != "full":
        return []
    if not dotted_get(state, "handoff.hash"):
        return []

    root = project_root_for_state(state_path)
    locked_sources, locked_task_ids = _locked_handoff_sources(
        state_path,
        state,
        tasks_scope_normalized=tasks_scope_normalized,
    )
    _, current_sources = compute_handoff_hash(
        state,
        state_path,
        root,
        "design",
        tasks_scope_normalized=tasks_scope_normalized,
        locked_sources=locked_sources,
    )
    if tasks_scope_normalized and not locked_sources:
        return []

    if locked_sources:
        locked_map = fingerprints_by_path(
            locked_sources,
            tasks_scope_normalized=tasks_scope_normalized,
            locked_task_ids=locked_task_ids,
        )
    else:
        locked_map = fingerprints_by_path(current_sources, tasks_scope_normalized=False)

    current_map = fingerprints_by_path(
        current_sources,
        tasks_scope_normalized=tasks_scope_normalized,
        locked_task_ids=locked_task_ids,
    )
    if locked_map == current_map:
        return []

    details: list[str] = []
    for path in sorted(set(locked_map) | set(current_map)):
        locked = locked_map.get(path)
        current = current_map.get(path)
        if locked is None:
            details.append(f"{path}: added since design handoff lock")
        elif current is None:
            details.append(f"{path}: removed since design handoff lock")
        elif locked != current:
            details.append(f"{path}: locked={locked[:16]} current={current[:16]}")
    return details


def handoff_lock_errors(
    state_path: Path,
    state: dict[str, Any],
    *,
    tasks_scope_normalized: bool = False,
) -> list[str]:
    if state.get("workflow") != "full":
        return []

    recorded = dotted_get(state, "handoff.hash")
    if not recorded:
        return ["handoff.hash: required before advancing past design lock"]

    root = project_root_for_state(state_path)
    locked_sources, locked_task_ids = _locked_handoff_sources(
        state_path,
        state,
        tasks_scope_normalized=tasks_scope_normalized,
    )
    ctx_value = dotted_get(state, "handoff.design_context")
    ctx_path = resolve_artifact_path(ctx_value, root) if ctx_value else None

    current_hash, sources = compute_handoff_hash(
        state,
        state_path,
        root,
        "design",
        tasks_scope_normalized=tasks_scope_normalized,
        locked_sources=locked_sources,
    )
    errors: list[str] = []
    if tasks_scope_normalized and ctx_path and ctx_path.exists() and locked_sources is None:
        errors.append("handoff.design_context: invalid JSON or missing locked sources")
    elif tasks_scope_normalized and locked_sources is not None:
        if not locked_sources:
            errors.append("handoff.design_context: locked sources list is empty")
        else:
            stale_error = stale_tasks_scope_metadata_error(locked_sources)
            if stale_error:
                errors.append(stale_error)
    if not sources:
        errors.append("handoff sources: no locked design artifacts found to verify")
    else:
        expected_hash = recorded
        if tasks_scope_normalized and locked_sources:
            expected_hash = context_hash(
                locked_sources,
                tasks_scope_normalized=True,
                locked_task_ids=locked_task_ids,
            )
        if current_hash != expected_hash:
            scope = (
                "proposal/design/tasks(spec-only)/spec"
                if tasks_scope_normalized
                else "proposal/design/tasks/spec"
            )
            errors.append(
                f"handoff hash drift detected: {scope} artifacts changed "
                "since design handoff was recorded; rerun handoff --mode design --update-state "
                "from design or return to design"
            )

    ctx_value = dotted_get(state, "handoff.design_context")
    if ctx_value:
        ctx_path = resolve_artifact_path(ctx_value, root)
        if not ctx_path or not ctx_path.exists():
            errors.append(f"handoff.design_context: file not found ({ctx_value})")
        else:
            try:
                payload = json.loads(ctx_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                errors.append("handoff.design_context: invalid JSON")
            else:
                if payload.get("context_hash") != recorded:
                    errors.append("handoff.design_context: context_hash does not match handoff.hash")

    events = trace_events(trace_path_for(state_path, state))
    if not evidence_type_present(events, "sppl-handoff", phase="design"):
        errors.append("trace.jsonl missing evidence_added type=sppl-handoff in phase=design")
    return errors


def _design_snapshot_schema_errors(snapshot: dict[str, Any]) -> list[str]:
    schema_path = SCHEMA_DIR / "design-snapshot-yaml.schema.json"
    return validate_document_against_schema_file(snapshot, schema_path)


def _placeholder_paths(value: Any, path: str = "$") -> list[str]:
    if isinstance(value, str):
        return [path] if "SPPL_TODO" in value else []
    if isinstance(value, dict):
        found: list[str] = []
        for key, child in value.items():
            found.extend(_placeholder_paths(child, f"{path}.{key}"))
        return found
    if isinstance(value, list):
        found = []
        for index, child in enumerate(value):
            found.extend(_placeholder_paths(child, f"{path}[{index}]"))
        return found
    return []


def design_snapshot_contract_drift_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    """Detect .sppl.yaml drift from locked design-snapshot contract after design."""
    phase = str(state.get("phase", ""))
    if phase in ("open", "design", "done") or state.get("workflow") != "full":
        return []
    errors = [
        error
        for error in _design_snapshot_errors(state_path, state)
        if "does not match" in error
    ]
    if phase in {"build", "verify"}:
        errors.extend(design_snapshot_lock_errors(state_path, state))
    return errors


def design_snapshot_lock_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    """Keep the design snapshot immutable after its design handoff is recorded."""
    if state.get("workflow") != "full":
        return []

    root = project_root_for_state(state_path)
    snapshot_value = dotted_get(state, "artifacts.design_snapshot")
    snapshot_path = resolve_artifact_path(snapshot_value, root) if snapshot_value else None
    if not snapshot_path or not snapshot_path.exists() or not snapshot_path.is_file():
        return [f"design-snapshot lock: file not found ({snapshot_value})"]

    locked_sources, _ = _locked_handoff_sources(
        state_path,
        state,
        tasks_scope_normalized=True,
    )
    if locked_sources is None:
        return ["design-snapshot lock: handoff.design_context has no readable locked sources"]

    snapshot_display_path = display_path(snapshot_path, root)
    snapshot_logical_path = display_path(snapshot_path, change_dir_for_state(state_path))
    locked_snapshot = next(
        (
            item
            for item in locked_sources
            if isinstance(item, dict)
            and source_identity(item) in {snapshot_display_path, snapshot_logical_path}
        ),
        None,
    )
    if locked_snapshot is None:
        return [
            "design-snapshot lock: snapshot is missing from handoff.design_context locked sources"
        ]

    try:
        current_sha = summarize_source(snapshot_path, root)["sha256"]
    except OSError as exc:
        return [f"design-snapshot lock: cannot read snapshot ({exc})"]
    locked_sha = locked_snapshot.get("sha256")
    if current_sha != locked_sha:
        return [
            "design-snapshot lock drift detected: design-snapshot.yaml changed after "
            "the design handoff; return to design and record a new handoff"
        ]
    return []


def _design_snapshot_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    if state.get("workflow") != "full":
        return []

    snapshot_value = dotted_get(state, "artifacts.design_snapshot")
    if not snapshot_value:
        return ["artifacts.design_snapshot: required before exiting design for workflow=full"]

    root = project_root_for_state(state_path)
    snapshot_path = resolve_artifact_path(snapshot_value, root)
    if not snapshot_path or not snapshot_path.exists():
        return [f"artifacts.design_snapshot: file not found ({snapshot_value})"]

    try:
        snapshot = read_yaml(snapshot_path)
    except SystemExit:
        return [f"artifacts.design_snapshot: cannot read {snapshot_value}"]

    errors = _design_snapshot_schema_errors(snapshot)
    for placeholder in _placeholder_paths(snapshot):
        errors.append(f"design-snapshot.yaml contains SPPL_TODO placeholder at {placeholder}")
    change_name = dotted_get(state, "change.name")
    if snapshot.get("change") != change_name:
        errors.append("design-snapshot.yaml change does not match .sppl.yaml change.name")
    if snapshot.get("configuration", {}).get("status") != dotted_get(state, "configuration.status"):
        errors.append("design-snapshot.yaml configuration.status does not match .sppl.yaml")

    snap_e2e = snapshot.get("e2e", {}) if isinstance(snapshot.get("e2e"), dict) else {}
    state_required = dotted_get(state, "verification.e2e.required")
    if _truthy(snap_e2e.get("required")) != _truthy(state_required):
        errors.append("design-snapshot.yaml e2e.required does not match .sppl.yaml verification.e2e.required")
    elif _truthy(state_required):
        if snap_e2e.get("command") != dotted_get(state, "verification.e2e.command"):
            errors.append("design-snapshot.yaml e2e.command does not match .sppl.yaml")
    elif snap_e2e.get("reason") != dotted_get(state, "verification.e2e.reason"):
        errors.append("design-snapshot.yaml e2e.reason does not match .sppl.yaml")

    snap_level = snap_e2e.get("level")
    if snap_level == "none" and _truthy(state_required):
        errors.append("design-snapshot.yaml e2e.level=none requires verification.e2e.required=false")
    elif snap_level not in (None, "none") and _falsey(state_required):
        errors.append(f"design-snapshot.yaml e2e.level={snap_level!r} requires verification.e2e.required=true")

    levels = snapshot.get("layered_inquiry", {}).get("levels") if isinstance(snapshot.get("layered_inquiry"), dict) else None
    if levels != ["L0", "L1", "L2", "L3", "L4", "L5"]:
        errors.append("design-snapshot.yaml layered_inquiry.levels must list L0-L5")
    errors.extend(architecture_snapshot_errors(snapshot))
    return errors


def light_workflow_upgrade_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    workflow = state.get("workflow")
    thresholds = {"hotfix": 3, "tweak": 5}
    threshold = thresholds.get(str(workflow))
    if threshold is None:
        return []
    if not dotted_get(state, "change.base_ref"):
        return [f"change.base_ref: required before exiting build for workflow={workflow}"]
    files = _implementation_changed_files(state_path, state)
    if len(files) < threshold:
        return []
    return [
        f"workflow={workflow} touched {len(files)} implementation files; "
        "upgrade to full workflow before exiting build"
    ]


def non_waivable_transition_errors(
    state_path: Path,
    state: dict[str, Any],
    old_phase: str,
    to_phase: str,
) -> list[str]:
    errors: list[str] = []
    if old_phase == "verify" and to_phase == "archive":
        events = trace_events(trace_path_for(state_path, state))
        verify_events = events_since_latest_phase_enter(events, "verify")
        if not evidence_type_present(verify_events, "verification-pass", phase="verify"):
            errors.append(
                "verification-pass is reserved for <sppl> verify-exit and cannot be bypassed"
            )
        errors.extend(non_waivable_review_finding_errors(state_path, state))
    return errors


def transition_precondition_errors(
    state_path: Path,
    state: dict[str, Any],
    old_phase: str,
    to_phase: str,
    *,
    for_verify_exit: bool = False,
) -> list[str]:
    errors = missing_requirements(state, old_phase)
    errors.extend(
        request_contract_errors(
            state_path,
            state,
            check_artifacts=old_phase in {"design", "prepare", "build", "verify", "archive"},
        )
    )
    events = trace_events(trace_path_for(state_path, state))
    if old_phase == "open":
        errors.extend(_delegation_evidence_errors(events, ["openspec-delegation"], phase="open"))
        if to_phase == "build":
            errors.extend(_light_workflow_open_errors(state, events))
    if old_phase == "design" and to_phase == "prepare":
        errors.extend(_delegation_evidence_errors(events, [
            "openspec-delegation",
            "superpowers-brainstorming",
            "design-coverage-review",
            "design-adversarial-review",
        ], phase="design"))
        errors.extend(_user_confirmation_errors(events))
        errors.extend(_design_contract_errors(state))
        errors.extend(_design_review_errors(state))
        if state.get("workflow") == "full":
            errors.extend(_clarification_errors(state))
            errors.extend(_design_snapshot_errors(state_path, state))
            errors.extend(handoff_lock_errors(state_path, state))
    if old_phase == "prepare" and to_phase == "build":
        if state.get("workflow") == "full":
            errors.extend(handoff_lock_errors(state_path, state, tasks_scope_normalized=True))
            errors.extend(pattern_map_errors(state_path, state))
        errors.extend(_delegation_evidence_errors(events, ["superpowers-writing-plans", "build-mode-confirmation"], phase="prepare"))
        errors.extend(_tasks_coverage_errors(state))
        errors.extend(_execution_field_errors(state))
        errors.extend(_baseline_errors(state))
        errors.extend(_e2e_snapshot_errors(state))

    if old_phase in {"build", "verify"} and to_phase in {"verify", "archive"}:
        errors.extend(_task_gates_errors(state, events, state_path))
        errors.extend(_tasks_md_completion_errors(state))
        errors.extend(tasks_md_vs_task_gates_conflict(state))
        errors.extend(fresh_test_evidence_errors(state, state_path=state_path))
        errors.extend(application_assembly_errors(state_path, state))
    if old_phase == "build" and to_phase == "verify":
        errors.extend(design_snapshot_lock_errors(state_path, state))
        errors.extend(pattern_map_errors(state_path, state))
        errors.extend(_workspace_isolation_errors(state, events))
        errors.extend(_successful_command_run_errors(events))
        errors.extend(e2e_build_errors(state, events))
        errors.extend(tasks_scope_change_errors(state_path, state, events))
        errors.extend(openspec_validation_errors(state_path, state, events))
        errors.extend(light_workflow_upgrade_errors(state_path, state))
        errors.extend(test_report_evidence_errors(state, state_path=state_path))
    if old_phase == "verify" and to_phase == "archive":
        errors.extend(required_verified_test_evidence_errors(state, state_path=state_path))
        errors.extend(design_snapshot_lock_errors(state_path, state))
        errors.extend(pattern_map_errors(state_path, state))
        if events and events[-1].get("event") == "return_to_build":
            errors.append("trace.jsonl latest event is return_to_build")
        errors.extend(
            _verify_evidence_errors(
                state_path,
                state,
                events,
                require_verification_pass=not for_verify_exit,
            )
        )
        errors.extend(_verify_report_format_errors(state_path, state))
        errors.extend(_task_failure_balance_errors(events))
        if not for_verify_exit:
            errors.extend(review_finding_errors(state_path, state))
    if old_phase == "archive" and to_phase == "done":
        errors.extend(_archive_command_errors(events))
        errors.extend(_archive_location_errors(state_path, state))
        errors.extend(_implementation_branch_errors(state, events))
        errors.extend(_tasks_md_completion_errors(state))
    return errors


OPEN_SUBSTANTIVE_FILES = (
    "proposal.md",
    "exploration.md",
    "design.md",
    "tasks.md",
    "clarifications.md",
    "design-review.md",
)


def _non_empty_file(path: Path) -> bool:
    return path.is_file() and path.stat().st_size > 0


def substantive_openspec_artifacts(change_dir: Path) -> list[str]:
    found: list[str] = []
    for name in OPEN_SUBSTANTIVE_FILES:
        path = change_dir / name
        if _non_empty_file(path):
            found.append(name)
    specs = change_dir / "specs"
    if specs.is_dir():
        for spec in sorted(specs.rglob("*.md")):
            if _non_empty_file(spec):
                found.append(spec.relative_to(change_dir).as_posix())
    return found


def empty_shell_assessment(state_path: Path, state: dict[str, Any]) -> dict[str, Any]:
    """Detect open-phase residue: state exists but no substantive OpenSpec work."""
    if str(state.get("phase", "")) != "open":
        return {"is_empty_shell": False}

    change_dir = change_dir_for_state(state_path)
    substantive = substantive_openspec_artifacts(change_dir)
    if substantive:
        return {"is_empty_shell": False, "substantive_artifacts": substantive}

    events = trace_events(trace_path_for(state_path, state))
    if evidence_type_present(events, "openspec-delegation", phase="open"):
        return {"is_empty_shell": False, "reason": "openspec-delegation evidence present"}

    proposal = dotted_get(state, "artifacts.proposal")
    if proposal and _non_empty_file(Path(str(proposal))):
        return {"is_empty_shell": False}

    return {
        "is_empty_shell": True,
        "reason": (
            "phase=open with no substantive OpenSpec artifacts and no "
            "openspec-delegation evidence (likely interrupted init)"
        ),
        "user_choice": "recover or abandon",
    }
