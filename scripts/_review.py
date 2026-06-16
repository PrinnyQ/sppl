"""Shared review-finding parsing and validation for SPPL verify."""

from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path
from typing import Any

from _hardening import project_root_for_state
from _yaml_io import change_dir_for_state, dotted_get, read_yaml, write_yaml

VERIFY_SUBAGENT_ARTIFACTS: dict[str, str] = {
    "spec-conformance": ".sppl/subagents/openspec-conformance-checker.md",
    "test-audit": ".sppl/subagents/test-auditor.md",
    "correctness-review": ".sppl/subagents/correctness-reviewer.md",
    "maintainability-review": ".sppl/subagents/maintainability-reviewer.md",
}

REVIEW_TABLE_HEADER = "| priority | severity | area | finding | evidence | required_action |"

BLOCKING_PRIORITIES = frozenset({"P0"})
BLOCKING_SEVERITIES = frozenset({"BLOCKER"})
OPEN_STATUSES = frozenset({"open"})
RESOLVED_STATUSES = frozenset({"fixed", "accepted", "non-goal"})
_STABLE_ID_RE = re.compile(r"\[([A-Za-z0-9][A-Za-z0-9_.\-]*)\]")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _normalize_cell(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip())


def _is_non_finding_row(row: dict[str, str]) -> bool:
    action = row["required_action"].strip().casefold()
    exact_no_action = {
        "-",
        "accepted",
        "fixed",
        "n/a",
        "none",
        "pass",
        "不需要处理",
        "无需处理",
        "无须处理",
        "已修复",
        "通过",
    }
    return (
        action in exact_no_action
        or action.startswith("no action required")
        or action.startswith("no action needed")
    )


def parse_review_table(text: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    in_table = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower() == REVIEW_TABLE_HEADER.lower():
            in_table = True
            continue
        if not in_table:
            continue
        if not stripped.startswith("|"):
            if findings:
                break
            continue
        if re.match(r"^\|[\s\-:|]+\|$", stripped):
            continue
        parts = [_normalize_cell(part) for part in stripped.strip("|").split("|")]
        if len(parts) < 6:
            continue
        priority, severity, area, finding, evidence, required_action = parts[:6]
        if priority.lower() in {"priority", "---"}:
            continue
        if (
            priority.upper() in {"P3", "NIT"}
            and finding.lower() in {"no blocking finding", "none", "-", ""}
        ):
            continue
        findings.append(
            {
                "priority": priority.upper(),
                "severity": severity.upper(),
                "area": area,
                "finding": finding,
                "evidence": evidence,
                "required_action": required_action,
            }
        )
    return findings


def _finding_key(source: str, row: dict[str, str]) -> str:
    return f"{source}|{row['priority']}|{row['severity']}|{row['area']}|{row['finding']}"


def _existing_by_key(existing: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for item in existing:
        if not isinstance(item, dict):
            continue
        source = str(item.get("source", ""))
        row = {
            "priority": str(item.get("priority", "")),
            "severity": str(item.get("severity", "")),
            "area": str(item.get("area", "")),
            "finding": str(item.get("finding", "")),
        }
        indexed[_finding_key(source, row)] = item
    return indexed


def collect_review_findings(state_path: Path, state: dict[str, Any]) -> list[dict[str, Any]]:
    change_dir = change_dir_for_state(state_path)
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    existing: list[dict[str, Any]] = []
    if task_gates_path_value:
        task_gates_path = Path(str(task_gates_path_value))
        if not task_gates_path.is_absolute():
            task_gates_path = project_root_for_state(state_path) / task_gates_path
        if task_gates_path.exists():
            existing = read_yaml(task_gates_path).get("review_findings") or []
            if not isinstance(existing, list):
                existing = []
    preserved = _existing_by_key(existing)

    collected: list[dict[str, Any]] = []
    collected_keys: set[str] = set()
    source_hashes: dict[str, str] = {}
    counters: dict[str, int] = {}
    for evidence_type, relative in VERIFY_SUBAGENT_ARTIFACTS.items():
        artifact_path = change_dir / relative
        if not artifact_path.exists():
            continue
        source_sha256 = sha256_file(artifact_path)
        source_hashes[relative] = source_sha256
        rows = parse_review_table(artifact_path.read_text(encoding="utf-8"))
        prefix = evidence_type
        for row in rows:
            key = _finding_key(relative, row)
            collected_keys.add(key)
            if _is_non_finding_row(row):
                continue
            counters[prefix] = counters.get(prefix, 0) + 1
            finding_id = f"{prefix}-{counters[prefix]:03d}"
            prior = preserved.get(key, {})
            prior_sha256 = str(prior.get("source_sha256", ""))
            source_changed = bool(prior_sha256 and prior_sha256 != source_sha256)
            status = "open" if source_changed else str(prior.get("status", "open"))
            if status not in OPEN_STATUSES | RESOLVED_STATUSES:
                status = "open"
            entry: dict[str, Any] = {
                "id": str(prior.get("id", finding_id)),
                "source": relative,
                "source_sha256": source_sha256,
                "priority": row["priority"],
                "severity": row["severity"],
                "area": row["area"],
                "finding": row["finding"],
                "evidence": row["evidence"],
                "required_action": row["required_action"],
                "status": status,
                "resolution_task": None if source_changed else prior.get("resolution_task"),
                "fix_evidence": None if source_changed else prior.get("fix_evidence"),
                "justification": None if source_changed else prior.get("justification"),
                "user_confirmed": False if source_changed else bool(prior.get("user_confirmed", False)),
                "non_goal_ref": None if source_changed else prior.get("non_goal_ref"),
            }
            if source_changed:
                entry["source_changed_from_sha256"] = prior_sha256
            collected.append(entry)

    # A reviewer report is mutable input. Removing or rewriting an unresolved row
    # must not erase the previously collected finding from the machine gate.
    for key, prior in preserved.items():
        if key in collected_keys:
            continue
        source = str(prior.get("source", ""))
        current_sha = source_hashes.get(source)
        if not current_sha:
            collected.append(prior)
            continue
        previous_sha = str(prior.get("source_sha256", ""))
        if (
            str(prior.get("status", "open")) in RESOLVED_STATUSES
            and previous_sha == current_sha
            and not prior.get("source_changed_from_sha256")
        ):
            collected.append(prior)
            continue
        reopened = dict(prior)
        reopened["source_sha256"] = current_sha
        reopened["status"] = "open"
        reopened["resolution_task"] = None
        reopened["fix_evidence"] = None
        reopened["justification"] = None
        reopened["user_confirmed"] = False
        reopened["non_goal_ref"] = None
        reopened["source_changed_from_sha256"] = previous_sha or current_sha
        collected.append(reopened)
    return collected


def write_review_findings(state_path: Path, state: dict[str, Any], findings: list[dict[str, Any]]) -> Path:
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    if not task_gates_path_value:
        raise SystemExit("artifacts.task_gates is required before collecting review findings")
    task_gates_path = Path(str(task_gates_path_value))
    if not task_gates_path.is_absolute():
        root = project_root_for_state(state_path)
        task_gates_path = root / task_gates_path
    data = read_yaml(task_gates_path) if task_gates_path.exists() else {"tasks": []}
    data["review_findings"] = findings
    write_yaml(task_gates_path, data)
    return task_gates_path


def _task_gates_data(state_path: Path, state: dict[str, Any]) -> tuple[Path | None, dict[str, Any], list[str]]:
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    if not task_gates_path_value:
        return None, {}, ["artifacts.task_gates: required for review_findings gate"]
    task_gates_path = Path(str(task_gates_path_value))
    root = project_root_for_state(state_path)
    if not task_gates_path.is_absolute():
        task_gates_path = root / task_gates_path
    if not task_gates_path.exists():
        return None, {}, [f"task-gates.yaml not found: {task_gates_path}"]
    return task_gates_path, read_yaml(task_gates_path), []


def review_finding_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    _, data, path_errors = _task_gates_data(state_path, state)
    if path_errors:
        return path_errors
    if "review_findings" not in data:
        return ["task-gates.yaml missing review_findings; run <sppl> review collect --state <path>"]
    findings = data.get("review_findings")
    if not isinstance(findings, list):
        return ["task-gates.yaml review_findings must be a list"]
    return review_finding_item_errors(state_path, findings)


def non_waivable_review_finding_errors(state_path: Path, state: dict[str, Any]) -> list[str]:
    _, data, path_errors = _task_gates_data(state_path, state)
    if path_errors:
        return path_errors
    if "review_findings" not in data:
        return ["task-gates.yaml missing review_findings; run <sppl> review collect --state <path>"]
    findings = data.get("review_findings")
    if not isinstance(findings, list):
        return ["task-gates.yaml review_findings must be a list"]
    return review_finding_item_errors(state_path, findings, non_waivable_only=True)


def _design_non_goal_ids(state_path: Path, state: dict[str, Any]) -> set[str]:
    snapshot_value = dotted_get(state, "artifacts.design_snapshot")
    if not snapshot_value:
        return set()
    snapshot_path = Path(str(snapshot_value))
    if not snapshot_path.is_absolute():
        snapshot_path = project_root_for_state(state_path) / snapshot_path
    if not snapshot_path.exists():
        return set()
    snapshot = read_yaml(snapshot_path)
    boundaries = snapshot.get("boundaries")
    non_goals = boundaries.get("non_goals") if isinstance(boundaries, dict) else None
    if not isinstance(non_goals, list):
        return set()
    return {
        match.group(1)
        for value in non_goals
        for match in _STABLE_ID_RE.finditer(str(value))
    }


def review_finding_item_errors(
    state_path: Path,
    findings: list[Any],
    *,
    non_waivable_only: bool = False,
) -> list[str]:
    if not findings:
        return []

    change_dir = change_dir_for_state(state_path)
    task_gates_state = read_yaml(state_path)
    design_non_goal_ids = _design_non_goal_ids(state_path, task_gates_state)
    _, task_gates, _ = _task_gates_data(state_path, task_gates_state)
    tasks = task_gates.get("tasks") if isinstance(task_gates, dict) else []
    results = task_gates.get("task_results") if isinstance(task_gates, dict) else []
    declared_task_ids = {
        str(item.get("id"))
        for item in tasks or []
        if isinstance(item, dict) and item.get("id")
    }
    passed_results = {
        str(item.get("id")): item
        for item in results or []
        if isinstance(item, dict) and item.get("id") and item.get("status") == "pass"
    }

    def _verified_values(result: dict[str, Any]) -> set[str]:
        values: set[str] = set()
        evidence = result.get("evidence")
        if not isinstance(evidence, list):
            return values
        for evidence_item in evidence:
            if not isinstance(evidence_item, dict) or evidence_item.get("level") != "verified":
                continue
            for key in ("output_ref", "path", "sha", "sha256", "command", "result"):
                value = evidence_item.get(key)
                if value not in (None, ""):
                    values.add(str(value))
        return values

    verified_values = {
        value
        for result in passed_results.values()
        for value in _verified_values(result)
    }

    def _commit_exists(value: str) -> bool:
        root = project_root_for_state(state_path)
        result = subprocess.run(
            ["git", "cat-file", "-e", f"{value}^{{commit}}"],
            cwd=root,
            capture_output=True,
            text=True,
        )
        return result.returncode == 0

    errors: list[str] = []
    for item in findings:
        if not isinstance(item, dict):
            errors.append("review_findings contains non-object entry")
            continue
        finding_id = str(item.get("id", "<unknown>"))
        priority = str(item.get("priority", "")).upper()
        severity = str(item.get("severity", "")).upper()
        status = str(item.get("status", "open"))
        source = str(item.get("source", ""))
        source_sha = str(item.get("source_sha256", ""))
        is_blocker = priority in BLOCKING_PRIORITIES or severity in BLOCKING_SEVERITIES
        is_non_waivable = is_blocker or severity == "GAP"
        if not source or not source_sha:
            errors.append(f"review_findings[{finding_id}]: source and source_sha256 are required")
            continue
        if status not in OPEN_STATUSES | RESOLVED_STATUSES:
            errors.append(f"review_findings[{finding_id}]: invalid status {status!r}")
            continue
        if item.get("source_changed_from_sha256"):
            errors.append(
                f"review_findings[{finding_id}]: source changed after resolution; "
                "review and resolve the finding again"
            )
            continue
        if source:
            source_path = change_dir / source
            if source_path.exists():
                current_sha = sha256_file(source_path)
                if source_sha and current_sha != source_sha:
                    errors.append(
                        f"review_findings[{finding_id}]: source SHA drift for {source}; "
                        "re-run review collect"
                    )
            else:
                errors.append(f"review_findings[{finding_id}]: source missing: {source}")

        if non_waivable_only and not is_non_waivable:
            continue
        if status == "open" and is_blocker:
            errors.append(f"review_findings[{finding_id}]: open {priority}/{severity} blocker")
            continue
        if status == "open" and severity == "GAP":
            errors.append(f"review_findings[{finding_id}]: open GAP requires resolution")
            continue
        if status == "open" and priority == "P1":
            errors.append(f"review_findings[{finding_id}]: open P1 finding requires resolution")
            continue
        if status == "accepted" and severity == "GAP":
            errors.append(
                f"review_findings[{finding_id}]: GAP cannot be accepted; "
                "fix it or record a user-confirmed non-goal"
            )
            continue
        if status == "accepted" and priority == "P1" and not item.get("justification"):
            errors.append(f"review_findings[{finding_id}]: accepted P1 requires justification")
            continue
        if status == "accepted" and is_blocker:
            errors.append(f"review_findings[{finding_id}]: {priority}/{severity} cannot be accepted")
            continue
        if status == "non-goal":
            if not item.get("user_confirmed"):
                errors.append(
                    f"review_findings[{finding_id}]: non-goal requires user-confirmed scope change"
                )
                continue
            non_goal_ref = str(item.get("non_goal_ref") or "")
            if not non_goal_ref:
                errors.append(
                    f"review_findings[{finding_id}]: non-goal requires non_goal_ref"
                )
                continue
            if non_goal_ref not in design_non_goal_ids:
                errors.append(
                    f"review_findings[{finding_id}]: non_goal_ref {non_goal_ref!r} "
                    "must match a stable id in design-snapshot.yaml boundaries.non_goals"
                )
                continue
        if status == "fixed":
            resolution_task = str(item.get("resolution_task") or "")
            fix_evidence = str(item.get("fix_evidence") or "")
            if not resolution_task and not fix_evidence:
                errors.append(
                    f"review_findings[{finding_id}]: fixed {priority}/{severity} requires "
                    "resolution_task or fix_evidence"
                )
                continue
            if resolution_task:
                if resolution_task not in declared_task_ids:
                    errors.append(
                        f"review_findings[{finding_id}]: resolution_task {resolution_task!r} "
                        "is not declared in task-gates.yaml"
                    )
                    continue
                result = passed_results.get(resolution_task)
                if not result or not _verified_values(result):
                    errors.append(
                        f"review_findings[{finding_id}]: resolution_task {resolution_task!r} "
                        "must have a pass task_result with verified evidence"
                    )
                    continue
            if fix_evidence:
                commit = (
                    fix_evidence[len("commit:"):]
                    if fix_evidence.startswith("commit:")
                    else fix_evidence
                ).strip()
                if fix_evidence not in verified_values and not _commit_exists(commit):
                    errors.append(
                        f"review_findings[{finding_id}]: fix_evidence {fix_evidence!r} "
                        "must match verified task evidence or an existing commit"
                    )
    return errors
