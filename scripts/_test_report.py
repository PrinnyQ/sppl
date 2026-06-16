"""Parse common test report formats for verified evidence hardening."""

from __future__ import annotations

import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any

from _yaml_io import change_dir_for_state, dotted_get, read_yaml


def _normalize_ref(value: Any) -> str:
    return str(value).strip().replace("\\", "/")


def _project_gates_path(state: dict[str, Any], project_root: Path) -> Path | None:
    value = dotted_get(state, "artifacts.project_gates")
    if not value:
        candidate = project_root / "openspec" / "project-gates.yaml"
        return candidate if candidate.exists() else None
    path = Path(str(value))
    return path if path.is_absolute() else project_root / path


def _configured_test_reports(
    state: dict[str, Any],
    project_root: Path,
) -> tuple[list[dict[str, str]], list[str]]:
    gates_path = _project_gates_path(state, project_root)
    if not gates_path or not gates_path.exists():
        return [], []

    display = gates_path.as_posix()
    try:
        data = read_yaml(gates_path)
    except SystemExit:
        return [], [f"project-gates.yaml unreadable: {display}"]

    if "test_reports" not in data:
        return [], []

    reports = data.get("test_reports")
    if not isinstance(reports, list):
        return [], [f"project-gates.yaml test_reports must be a list ({display})"]
    if not reports:
        return [], []

    errors: list[str] = []
    configured: list[dict[str, str]] = []
    for index, item in enumerate(reports):
        if not isinstance(item, dict):
            errors.append(f"project-gates.yaml test_reports[{index}] must be an object")
            continue
        report_format = str(item.get("format", "")).strip()
        path = _normalize_ref(item.get("path", ""))
        if not report_format or not path:
            errors.append(f"project-gates.yaml test_reports[{index}] requires format and path")
            continue
        configured.append({"format": report_format, "path": path})

    if errors:
        return configured, errors
    return configured, []


def _resolve_report_path(project_root: Path, output_ref: str) -> Path:
    path = Path(output_ref)
    return path if path.is_absolute() else project_root / path


def _parse_pytest_json(path: Path) -> dict[str, int]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    summary = payload.get("summary", {}) if isinstance(payload, dict) else {}
    if isinstance(summary, dict) and summary:
        return {
            "total": int(summary.get("total", 0) or 0),
            "passed": int(summary.get("passed", 0) or 0),
            "failed": int(summary.get("failed", 0) or 0),
            "skipped": int(summary.get("skipped", 0) or 0),
        }
    tests = payload.get("tests", []) if isinstance(payload, dict) else []
    passed = failed = skipped = 0
    if isinstance(tests, list):
        for test in tests:
            if not isinstance(test, dict):
                continue
            outcome = str(test.get("outcome", "")).lower()
            if outcome == "passed":
                passed += 1
            elif outcome == "failed":
                failed += 1
            elif outcome in {"skipped", "xfailed", "xpassed"}:
                skipped += 1
    total = passed + failed + skipped
    return {"total": total, "passed": passed, "failed": failed, "skipped": skipped}


def _parse_junit_xml(path: Path) -> dict[str, int]:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    if root.tag == "testsuites":
        suites = list(root.findall("testsuite"))
    elif root.tag == "testsuite":
        suites = [root]
    else:
        return {"total": 0, "passed": 0, "failed": 0, "skipped": 0}
    total = failures = errors = skipped = 0
    for suite in suites:
        total += int(suite.attrib.get("tests", 0) or 0)
        failures += int(suite.attrib.get("failures", 0) or 0)
        errors += int(suite.attrib.get("errors", 0) or 0)
        skipped += int(suite.attrib.get("skipped", 0) or 0)
    failed = failures + errors
    passed = max(total - failed - skipped, 0)
    return {"total": total, "passed": passed, "failed": failed, "skipped": skipped}


def _parse_go_test_json(path: Path) -> dict[str, int]:
    passed = failed = skipped = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict) or not event.get("Test"):
            continue
        action = event.get("Action")
        if action == "pass":
            passed += 1
        elif action == "fail":
            failed += 1
        elif action == "skip":
            skipped += 1
    total = passed + failed + skipped
    return {"total": total, "passed": passed, "failed": failed, "skipped": skipped}


def parse_test_report(path: Path, report_format: str) -> dict[str, int]:
    if report_format == "pytest-json":
        return _parse_pytest_json(path)
    if report_format == "junit-xml":
        return _parse_junit_xml(path)
    if report_format == "go-test-json":
        return _parse_go_test_json(path)
    raise ValueError(f"unsupported test report format: {report_format}")


def validate_test_report_file(path: Path, report_format: str) -> list[str]:
    if not path.exists() or path.stat().st_size == 0:
        return [f"test report missing or empty: {path.as_posix()}"]
    try:
        stats = parse_test_report(path, report_format)
    except (json.JSONDecodeError, ET.ParseError, ValueError, OSError) as exc:
        return [f"test report parse failed ({path.as_posix()}): {exc}"]
    errors: list[str] = []
    if stats["total"] <= 0:
        errors.append(f"test report has no executed tests: {path.as_posix()}")
    if stats["failed"] > 0:
        errors.append(f"test report contains failures ({stats['failed']}): {path.as_posix()}")
    return errors


def _verified_output_refs(data: dict[str, Any]) -> set[str]:
    refs: set[str] = set()
    results = data.get("task_results")
    if not isinstance(results, list):
        return refs
    for result in results:
        if not isinstance(result, dict) or result.get("status") != "pass":
            continue
        evidence = result.get("evidence")
        if not isinstance(evidence, list):
            continue
        for item in evidence:
            if not isinstance(item, dict) or item.get("level") != "verified":
                continue
            output_ref = item.get("output_ref")
            if output_ref:
                refs.add(_normalize_ref(output_ref))
    return refs


def verified_test_evidence(
    state: dict[str, Any],
    *,
    state_path: Path | None = None,
    project_root: Path | None = None,
) -> list[dict[str, Any]]:
    from _hardening import project_root_for_state

    root = project_root or (project_root_for_state(state_path) if state_path else Path.cwd())
    task_gates = dotted_get(state, "artifacts.task_gates")
    if not task_gates:
        return []
    path = Path(str(task_gates))
    if not path.is_absolute():
        path = root / path
    if not path.exists():
        return []
    data = read_yaml(path)
    records: list[dict[str, Any]] = []
    results = data.get("task_results")
    if not isinstance(results, list):
        return records
    for result in results:
        if not isinstance(result, dict) or result.get("status") != "pass":
            continue
        task_id = str(result.get("id", "<unknown>"))
        evidence = result.get("evidence")
        if not isinstance(evidence, list):
            continue
        for item in evidence:
            if (
                isinstance(item, dict)
                and item.get("level") == "verified"
                and item.get("type") in {"test", "e2e_test", "integration_test"}
            ):
                records.append({"task_id": task_id, **item})
    return records


def required_verified_test_evidence_errors(
    state: dict[str, Any],
    *,
    state_path: Path | None = None,
    project_root: Path | None = None,
) -> list[str]:
    """Require every declared test contract to have matching verified evidence."""
    from _hardening import project_root_for_state

    root = project_root or (project_root_for_state(state_path) if state_path else Path.cwd())
    task_gates = dotted_get(state, "artifacts.task_gates")
    if not task_gates:
        return ["artifacts.task_gates: required for verified test evidence"]
    path = Path(str(task_gates))
    if not path.is_absolute():
        path = root / path
    if not path.exists():
        return [f"artifacts.task_gates: file not found ({task_gates})"]

    data = read_yaml(path)
    tasks = data.get("tasks")
    results = data.get("task_results")
    if not isinstance(tasks, list) or not isinstance(results, list):
        return []
    result_by_id = {
        str(item.get("id")): item
        for item in results
        if isinstance(item, dict) and item.get("id")
    }
    test_types = {"test", "e2e_test", "integration_test"}
    errors: list[str] = []
    for task in tasks:
        if not isinstance(task, dict) or not task.get("id"):
            continue
        task_id = str(task["id"])
        result = result_by_id.get(task_id)
        if not result or result.get("status") != "pass":
            continue
        evidence = result.get("evidence")
        evidence_items = evidence if isinstance(evidence, list) else []
        requirements = task.get("required_evidence")
        if not isinstance(requirements, list):
            continue
        for requirement in requirements:
            if not isinstance(requirement, dict):
                continue
            evidence_type = str(requirement.get("type") or "")
            if evidence_type not in test_types:
                continue
            command = str(requirement.get("command") or "")
            matched = any(
                isinstance(item, dict)
                and item.get("level") == "verified"
                and item.get("type") == evidence_type
                and (not command or str(item.get("command") or "") == command)
                for item in evidence_items
            )
            if not matched:
                command_text = f" command={command!r}" if command else ""
                errors.append(
                    f"task_results {task_id}: required {evidence_type}{command_text} "
                    "must have matching verified evidence before archive"
                )
    return errors


def _git_head(root: Path) -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _dirty_implementation_paths(
    root: Path,
    state_path: Path | None,
    output_refs: set[str],
) -> list[str]:
    result = subprocess.run(
        ["git", "status", "--porcelain=v1", "--untracked-files=all"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []

    excluded_prefix = ""
    if state_path:
        try:
            excluded_prefix = change_dir_for_state(state_path).resolve().relative_to(root.resolve()).as_posix().rstrip("/") + "/"
        except ValueError:
            excluded_prefix = ""
    excluded_files = {_normalize_ref(value) for value in output_refs}

    dirty: list[str] = []
    for line in result.stdout.splitlines():
        if len(line) < 4:
            continue
        value = line[3:].strip().strip('"').replace("\\", "/")
        if " -> " in value:
            value = value.split(" -> ", 1)[1].strip().strip('"')
        if value.startswith(("openspec/", "docs/superpowers/", ".sppl-canary/", ".sppl-benchmark/")):
            continue
        if excluded_prefix and value.startswith(excluded_prefix):
            continue
        if value in excluded_files:
            continue
        dirty.append(value)
    return sorted(set(dirty))


def _implementation_paths_between(
    root: Path,
    old_ref: str,
    new_ref: str,
    output_refs: set[str],
) -> list[str] | None:
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", old_ref, new_ref],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if ancestor.returncode != 0:
        return None
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{old_ref}..{new_ref}"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    excluded = {_normalize_ref(value) for value in output_refs}
    return sorted(
        {
            value.strip().replace("\\", "/")
            for value in result.stdout.splitlines()
            if value.strip()
            and not value.strip().replace("\\", "/").startswith(
                ("openspec/", "docs/superpowers/", ".sppl-canary/")
            )
            and value.strip().replace("\\", "/") not in excluded
        }
    )


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def fresh_test_evidence_errors(
    state: dict[str, Any],
    *,
    state_path: Path | None = None,
    project_root: Path | None = None,
) -> list[str]:
    from _hardening import project_root_for_state

    root = project_root or (project_root_for_state(state_path) if state_path else Path.cwd())
    records = verified_test_evidence(state, state_path=state_path, project_root=root)
    if not records:
        return []

    current_head = _git_head(root)
    output_refs = {
        _normalize_ref(item.get("output_ref"))
        for item in records
        if item.get("output_ref")
    }
    dirty_paths = _dirty_implementation_paths(root, state_path, output_refs)
    errors: list[str] = []
    if dirty_paths:
        errors.append(
            "verified test evidence is stale because implementation working tree is dirty: "
            + ", ".join(dirty_paths[:10])
        )
    for item in records:
        task_id = item["task_id"]
        label = f"task_results {task_id} verified {item.get('type')} evidence"
        for field in (
            "command",
            "format",
            "output_ref",
            "sha256",
            "exit_code",
            "head_ref",
            "collected_at",
        ):
            if item.get(field) in (None, ""):
                errors.append(f"{label} missing {field}")
        output_ref = item.get("output_ref")
        if output_ref:
            report_path = _resolve_report_path(root, _normalize_ref(output_ref))
            if not report_path.exists() or report_path.stat().st_size == 0:
                errors.append(f"{label} output_ref missing or empty: {output_ref}")
            else:
                actual_sha = hashlib.sha256(report_path.read_bytes()).hexdigest()
                if str(item.get("sha256", "")) != actual_sha:
                    errors.append(
                        f"{label} sha256 mismatch for {output_ref}: "
                        f"expected {item.get('sha256')}, got {actual_sha}"
                    )
                report_format = str(item.get("format", ""))
                if report_format:
                    errors.extend(
                        f"{label}: {message}"
                        for message in validate_test_report_file(report_path, report_format)
                    )
        try:
            exit_code = int(item.get("exit_code"))
        except (TypeError, ValueError):
            exit_code = -1
        if exit_code != 0:
            errors.append(f"{label} exit_code must be 0")
        if current_head is None:
            errors.append(f"{label} cannot verify head_ref outside a git repository")
        else:
            head_ref = str(item.get("head_ref", ""))
            if head_ref != current_head:
                changed = _implementation_paths_between(
                    root,
                    head_ref,
                    current_head,
                    output_refs,
                )
                if changed is None:
                    errors.append(
                        f"{label} head_ref is stale or not an ancestor of current HEAD: "
                        f"expected {current_head}, got {head_ref}"
                    )
                elif changed:
                    errors.append(
                        f"{label} head_ref is stale because implementation changed after testing: "
                        + ", ".join(changed[:10])
                    )
        if not _valid_timestamp(item.get("collected_at")):
            errors.append(f"{label} collected_at must be an ISO-8601 timestamp")
    return errors


def test_report_evidence_errors(
    state: dict[str, Any],
    *,
    state_path: Path | None = None,
    project_root: Path | None = None,
) -> list[str]:
    from _hardening import project_root_for_state

    root = project_root or (project_root_for_state(state_path) if state_path else Path.cwd())
    configured, config_errors = _configured_test_reports(state, root)
    if config_errors:
        return config_errors
    if not configured:
        return []

    task_gates = dotted_get(state, "artifacts.task_gates")
    if not task_gates:
        return ["artifacts.task_gates: required when project-gates.yaml defines test_reports"]
    path = Path(str(task_gates))
    if not path.is_absolute():
        path = root / path
    if not path.exists():
        return [f"artifacts.task_gates: file not found ({task_gates})"]

    data = read_yaml(path)
    verified_refs = _verified_output_refs(data)
    errors: list[str] = []
    for item in configured:
        rel_ref = item["path"]
        report_format = item["format"]
        report_path = _resolve_report_path(root, rel_ref)
        errors.extend(
            f"project-gates test_reports {rel_ref}: {message}"
            for message in validate_test_report_file(report_path, report_format)
        )
        if rel_ref not in verified_refs:
            errors.append(
                "project-gates test_reports "
                f"{rel_ref}: must be referenced by a pass task's verified evidence output_ref"
            )
    return errors
