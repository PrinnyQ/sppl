#!/usr/bin/env python3
"""SPPL audit: show workflow truth status, conflicts, and evidence quality at a glance."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _architecture import architecture_build_warnings  # noqa: E402
from _assembly import application_assembly_errors  # noqa: E402
from _preconditions import handoff_drift_details, handoff_lock_errors  # noqa: E402
from _patterns import pattern_map_errors  # noqa: E402
from _review import review_finding_errors  # noqa: E402
from _test_report import (  # noqa: E402
    fresh_test_evidence_errors,
    required_verified_test_evidence_errors,
    verified_test_evidence,
)
from _yaml_io import dotted_get, read_yaml, trace_path_for  # noqa: E402

_TASKS_MD_ITEM_RE = re.compile(r"^\s*[-*]\s*\[(?P<mark>[ xX])\]\s*(?P<text>.+)")
_COMPLETION_BYPASS_KEYWORDS = re.compile(
    r"延期补充|延后补充|deferred|后续|暂不实现|TODO|待实现|推迟|"
    r"跳过|未实现|未验证|无法验证|无法完成|"
    r"\bskip(?:ped)?\b|\bblocked\b|not implemented|not verified|"
    r"cannot verify|unable to verify",
    re.IGNORECASE,
)


def _trace_events(trace_path: Path) -> list[dict[str, Any]]:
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


def _has_evidence_type(events: list[dict[str, Any]], evidence_type: str) -> str:
    """Return 'verified', 'observed', 'claimed', or 'missing'."""
    for event in reversed(events):
        if event.get("event") == "evidence_added" and event.get("type") == evidence_type:
            level = event.get("level")
            if level in ("verified", "observed", "claimed"):
                return level
            return "claimed"
    return "missing"


def _tasks_md_stats(tasks_md_path: Path) -> dict[str, int]:
    stats = {"total": 0, "complete": 0, "incomplete": 0, "deferred_as_done": 0}
    if not tasks_md_path.exists():
        return stats
    for line in tasks_md_path.read_text(encoding="utf-8").splitlines():
        match = _TASKS_MD_ITEM_RE.match(line)
        if not match:
            continue
        stats["total"] += 1
        mark = match.group("mark")
        text = match.group("text").strip()
        if mark == " ":
            stats["incomplete"] += 1
        else:
            stats["complete"] += 1
            normalized = text.lower()
            if (
                _COMPLETION_BYPASS_KEYWORDS.search(text)
                and "non-goal" not in normalized
                and "non_goal" not in normalized
            ):
                stats["deferred_as_done"] += 1
    return stats


def _task_gates_stats(task_gates_path: Path) -> dict[str, Any]:
    stats: dict[str, Any] = {"total": 0, "pass": 0, "fail": 0, "empty_evidence": 0, "claimed_only": 0, "verified": 0}
    if not task_gates_path.exists():
        return stats
    try:
        data = read_yaml(task_gates_path)
    except SystemExit:
        return stats
    results = data.get("task_results")
    if not isinstance(results, list):
        return stats
    stats["total"] = len(results)
    for result in results:
        if not isinstance(result, dict):
            continue
        status = result.get("status")
        if status == "pass":
            stats["pass"] += 1
        elif status == "fail":
            stats["fail"] += 1
        evidence = result.get("evidence")
        if not evidence or not isinstance(evidence, list) or len(evidence) == 0:
            stats["empty_evidence"] += 1
        elif all(isinstance(e, dict) and e.get("level") == "claimed" for e in evidence):
            stats["claimed_only"] += 1
        elif any(isinstance(e, dict) and e.get("level") == "verified" for e in evidence):
            stats["verified"] += 1
    return stats


def _check_status(ok: bool, label: str) -> str:
    return f"PASS  {label}" if ok else f"FAIL  {label}"


def _warn_status(label: str) -> str:
    return f"WARN  {label}"


def run_audit(state_path: Path, *, strict: bool = False) -> int:
    state = read_yaml(state_path)
    phase = state.get("phase", "unknown")
    workflow = state.get("workflow", "unknown")
    status = state.get("status", "unknown")
    change_name = dotted_get(state, "change.name") or "unknown"

    trace_path = trace_path_for(state_path, state)
    events = _trace_events(trace_path)

    print(f"=== SPPL Audit: {change_name} ===")
    print(f"workflow: {workflow}  phase: {phase}  status: {status}")
    if strict:
        print("mode: strict")
    print()

    strict_failures = 0

    # --- OpenSpec ---
    print("--- OpenSpec ---")
    openspec_delegation = _has_evidence_type(events, "openspec-delegation")
    print(_check_status(openspec_delegation != "missing", f"OpenSpec delegation: {openspec_delegation}"))

    tasks_md_path_value = dotted_get(state, "artifacts.tasks")
    if tasks_md_path_value:
        tasks_md_path = Path(str(tasks_md_path_value))
        stats = _tasks_md_stats(tasks_md_path)
        ok = stats["total"] > 0 and stats["incomplete"] == 0 and stats["deferred_as_done"] == 0
        print(_check_status(ok, f"tasks.md: {stats['complete']}/{stats['total']} complete"))
        if stats["deferred_as_done"] > 0:
            print(_warn_status(f"  {stats['deferred_as_done']} deferred items marked [x] without non-goal"))
    else:
        print("FAIL  tasks.md: not configured")

    # Check archive command
    archive_commands = [e for e in events if e.get("event") == "command_run" and "openspec archive" in str(e.get("command", ""))]
    if phase in ("archive", "done"):
        if archive_commands:
            latest = archive_commands[-1]
            exit_code = latest.get("exit_code")
            print(_check_status(str(exit_code) == "0", f"OpenSpec archive command: exit_code={exit_code}"))
        else:
            print("FAIL  OpenSpec archive command: not recorded")
    print()

    # --- Superpowers ---
    print("--- Superpowers ---")
    brainstorming = _has_evidence_type(events, "superpowers-brainstorming")
    writing_plans = _has_evidence_type(events, "superpowers-writing-plans")
    print(_check_status(brainstorming != "missing", f"brainstorming: {brainstorming}"))
    print(_check_status(writing_plans != "missing", f"writing-plans: {writing_plans}"))

    # Detect execution skill
    exec_skills = ["test-driven-development", "executing-plans", "subagent-driven-development", "systematic-debugging"]
    found_exec = []
    for skill in exec_skills:
        if _has_evidence_type(events, f"superpowers-{skill}") != "missing":
            found_exec.append(skill)
    if found_exec:
        print(f"PASS  execution skill: {', '.join(found_exec)}")
    elif phase in ("build", "verify", "archive", "done"):
        print("WARN  execution skill: none recorded")
    print()

    # --- Task Gates ---
    print("--- Task Gates ---")
    task_gates_path_value = dotted_get(state, "artifacts.task_gates")
    if task_gates_path_value:
        task_gates_path = Path(str(task_gates_path_value))
        gate_stats = _task_gates_stats(task_gates_path)
        print(f"      results: {gate_stats['pass']}/{gate_stats['total']} pass")
        if gate_stats["empty_evidence"] > 0:
            print(f"FAIL  {gate_stats['empty_evidence']} task(s) with empty evidence")
        if gate_stats["claimed_only"] > 0:
            print(f"WARN  {gate_stats['claimed_only']} task(s) with claimed-only evidence")
        if gate_stats["verified"] > 0:
            print(f"PASS  {gate_stats['verified']} task(s) with verified evidence")
    else:
        print("WARN  task-gates.yaml: not configured")
    print()

    # --- Completion Evidence ---
    print("--- Completion Evidence ---")
    if phase in {"verify", "archive", "done"}:
        finding_errors = review_finding_errors(state_path, state)
        if finding_errors:
            for item in finding_errors:
                print(f"FAIL  {item}")
            if strict:
                strict_failures += len(finding_errors)
        else:
            print("PASS  structured review findings")

        fresh_records = verified_test_evidence(state, state_path=state_path)
        fresh_errors = required_verified_test_evidence_errors(
            state,
            state_path=state_path,
        )
        fresh_errors.extend(fresh_test_evidence_errors(state, state_path=state_path))
        if fresh_errors:
            for item in fresh_errors:
                print(f"FAIL  {item}")
            if strict:
                strict_failures += len(fresh_errors)
        elif fresh_records:
            print(f"PASS  {len(fresh_records)} commit-bound verified test evidence record(s)")
        else:
            print("WARN  no commit-bound verified test evidence")

        assembly_errors = application_assembly_errors(state_path, state)
        if assembly_errors:
            for item in assembly_errors:
                print(f"FAIL  {item}")
            if strict:
                strict_failures += len(assembly_errors)
        else:
            print("PASS  application assembly gate")

        summary_value = dotted_get(state, "artifacts.run_summary")
        if phase in {"archive", "done"} and summary_value:
            root = project_root_for_state(state_path)
            summary_path = Path(str(summary_value))
            if not summary_path.is_absolute():
                summary_path = root / summary_path
            summary = read_yaml(summary_path) if summary_path.exists() else {}
            summary_status = dotted_get(summary, "result.status")
            if summary_status != "pass":
                print(f"FAIL  run-summary result.status={summary_status!r}")
                if strict:
                    strict_failures += 1
            else:
                print("PASS  run-summary verdict")
    else:
        print("      not yet required")
    print()

    # --- Handoff ---
    print("--- Handoff ---")
    handoff_hash = dotted_get(state, "handoff.hash")
    handoff_ctx = dotted_get(state, "handoff.design_context")
    if handoff_hash:
        ctx_path = Path(str(handoff_ctx)) if handoff_ctx else None
        exists = ctx_path.exists() if ctx_path else False
        print(_check_status(exists, f"handoff hash: {handoff_hash[:16]}..."))
        if not exists:
            print("WARN  design-context.json file not found")
        if workflow == "full" and phase in ("prepare", "build", "verify", "archive", "done"):
            lock_errors = handoff_lock_errors(
                state_path,
                state,
                tasks_scope_normalized=True,
            )
            for item in lock_errors:
                if "drift" in item:
                    print(f"FAIL  {item}")
                    for detail in handoff_drift_details(
                        state_path,
                        state,
                        tasks_scope_normalized=True,
                    ):
                        print(f"      {detail}")
                    strict_failures += 1
                elif strict and "missing evidence_added type=sppl-handoff" in item:
                    print(f"FAIL  {item}")
                    strict_failures += 1
    else:
        if phase in ("prepare", "build", "verify", "archive", "done"):
            print("FAIL  handoff: not generated")
            if strict and workflow == "full":
                strict_failures += 1
        else:
            print("      handoff: not yet required")
    print()

    # --- Pattern Map ---
    print("--- Pattern Map ---")
    if workflow == "full" and phase in ("prepare", "build", "verify", "archive", "done"):
        pattern_errors = pattern_map_errors(state_path, state)
        if pattern_errors:
            for item in pattern_errors:
                print(f"FAIL  {item}")
            if strict:
                strict_failures += len(pattern_errors)
        else:
            print("PASS  locked pattern map and task references")
    else:
        print("      not required")
    print()

    # --- Architecture (audit-only warnings) ---
    print("--- Architecture ---")
    arch_warnings = architecture_build_warnings(state_path, state)
    if arch_warnings:
        for item in arch_warnings:
            print(_warn_status(item))
    else:
        print("      none detected")
    print()

    # --- State Conflicts ---
    print("--- Conflicts ---")
    conflicts_found = False

    # tasks.md vs task-gates conflict
    if tasks_md_path_value and task_gates_path_value:
        tasks_md_path = Path(str(tasks_md_path_value))
        task_gates_path = Path(str(task_gates_path_value))
        if tasks_md_path.exists() and task_gates_path.exists():
            t_stats = _tasks_md_stats(tasks_md_path)
            g_stats = _task_gates_stats(task_gates_path)
            if t_stats["total"] > 0 and t_stats["incomplete"] > 0 and g_stats["pass"] == g_stats["total"] and g_stats["total"] > 0:
                print(f"CONFLICT  tasks.md {t_stats['complete']}/{t_stats['total']} vs task-gates {g_stats['pass']}/{g_stats['total']} pass")
                conflicts_found = True
                if strict:
                    strict_failures += 1

    # phase vs status conflict
    if phase == "done" and status in {"active", "blocked"}:
        print(f"CONFLICT  phase=done but status={status}")
        conflicts_found = True
        if strict:
            strict_failures += 1
    elif phase == "done" and status not in {"completed", "merged"}:
        print(f"CONFLICT  phase=done requires status=completed|merged, got {status}")
        conflicts_found = True
        if strict:
            strict_failures += 1

    force_events = [
        event for event in events
        if event.get("event") == "evidence_added" and event.get("type") == "force-with-reason"
    ]
    if force_events:
        latest = force_events[-1]
        reason = str(latest.get("reason", ""))
        print(
            f"WARN  force-with-reason used in phase {latest.get('phase')}: "
            f"{reason[:120]}{'...' if len(reason) > 120 else ''}"
        )
        conflicts_found = True
        if strict:
            strict_failures += 1

    if not conflicts_found:
        print("      none detected")
    print()

    # --- Recommended Action ---
    print("--- Recommended Action ---")
    if phase == "done" and not conflicts_found:
        print("      Workflow complete. No action needed.")
    elif conflicts_found:
        print("      Resolve conflicts: reconcile tasks.md with task-gates.yaml")
    elif tasks_md_path_value:
        tasks_md_path = Path(str(tasks_md_path_value))
        stats = _tasks_md_stats(tasks_md_path)
        if stats["incomplete"] > 0:
            print(f"      Complete {stats['incomplete']} remaining tasks in tasks.md before advancing")
        else:
            print(f"      Phase {phase} appears ready for exit; run `sppl guard` to confirm")
    else:
        print(f"      Configure artifacts.tasks and proceed with {phase}")

    if strict and strict_failures > 0:
        print(f"strict: {strict_failures} blocking issue(s) detected")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="SPPL audit: workflow truth report")
    parser.add_argument("--state", required=True, help="Path to .sppl/state.yaml")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero when blocking drift or handoff issues are detected")
    args = parser.parse_args()
    return run_audit(Path(args.state), strict=args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
