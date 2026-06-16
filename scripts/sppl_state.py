#!/usr/bin/env python3
"""SPPL state and trace helper."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _yaml_io import (  # noqa: E402
    PHASES,
    TRACE_EVENTS,
    append_trace,
    change_dir_for_state,
    dotted_get,
    dotted_set,
    machine_dir_for_state,
    read_yaml,
    require_yaml,
    trace_path_for,
    write_yaml,
    utc_now,
)
from _preconditions import (  # noqa: E402
    RETURN_PHASES,
    VERIFY_SUBAGENT_ACTORS,
    non_waivable_transition_errors,
    VERIFY_SUBAGENT_ARTIFACTS,
    WORKFLOW_PHASE_ORDER,
    return_to_design_errors,
    transition_precondition_errors,
)
from _schema_validate import validate_document_against_schema_file  # noqa: E402
from _hardening import events_since_latest_phase_enter, project_root_for_state  # noqa: E402
from _handoff import context_hash, task_item_id  # noqa: E402
from _request_contract import request_contract_force_allowed  # noqa: E402

EVENT_REQUIRED_FIELDS = {
    "gate_pass": ["gate"],
    "gate_fail": ["gate", "reason"],
    "command_run": ["command", "exit_code"],
    "evidence_added": ["type", "artifact"],
    "review_loop": ["kind"],
    "return_to_build": ["reason"],
    "clarification_needed": ["reason"],
    "task_failed": ["task_id", "reason"],

    "task_recovered": ["task_id"],
}

CHANGE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def template_state(name: str, workflow: str, change_dir: Path) -> dict[str, Any]:
    if workflow not in WORKFLOW_PHASE_ORDER:
        raise SystemExit(f"Unknown workflow: {workflow}")
    if not CHANGE_NAME_RE.fullmatch(name):
        raise SystemExit("Change name must match ^[a-z0-9][a-z0-9-]*$")
    base = f"{change_dir.as_posix().rstrip('/')}"
    machine = f"{base}/.sppl"

    return {
        "workflow": workflow,
        "phase": "open",
        "status": "active",
        "change": {
            "name": name,
            "created_at": utc_now()[:10],
            "base_ref": None,
            "primary_model": None,
            "reviewer_model": None,
        },
        "request": {
            "artifact": None,
            "sha256": None,
            "contract": None,
            "contract_sha256": None,
        },
        "artifacts": {
            "proposal": f"{base}/proposal.md",
            "design": f"{base}/design.md",
            "clarifications": f"{base}/clarifications.md",
            "tasks": f"{base}/tasks.md",
            "project_gates": "openspec/project-gates.yaml",

            "design_doc": None,
            "design_snapshot": f"{machine}/design-snapshot.yaml",
            "design_review": f"{base}/design-review.md",
            "prepare": None,
            "verification_guide": None,
            "task_gates": f"{machine}/task-gates.yaml",
            "baseline_snapshot": f"{machine}/baseline-snapshot.yaml",
            "trace": f"{machine}/trace.jsonl",

            "verification_report": None,
            "review_report": None,
            "maintainability_report": None,
            "run_summary": None,
            "scorecard": f"{machine}/scorecard.yaml",
        },
        "environment": {
            "package_manager": None,
            "build_command": None,
            "test_command": None,
            "lint_command": None,
            "required_services": [],
            "missing_dependencies": [],
            "baseline_status": "pending",
            "e2e_snapshot_status": "pending",
        },
        "configuration": {"status": "pending", "notes": None},
        "verification": {
            "e2e": {"required": None, "command": None, "reason": None},
        },
        "execution": {"isolation": None, "build_mode": None, "tdd_policy": None},
        "handoff": {"design_context": None, "hash": None, "generated_at": None},
        "review": {
            "design": {"coverage": "pending", "adversarial": "pending", "blockers": "pending", "reviewer": None},
            "correctness": "required",
            "maintainability": "required",
            "adversarial": "v1.1",
            "simplification": "maintainability-section",
            "cross_model": {"enabled": False, "reviewer_model": None},
        },
        "gates": {phase: "pending" for phase in PHASES},
    }


def _source_path(value: str | None, env_name: str) -> Path | None:
    raw = value or os.environ.get(env_name)
    if not raw:
        return None
    path = Path(raw).resolve()
    if not path.is_file():
        raise SystemExit(f"{env_name} file not found: {path}")
    return path


def _benchmark_dir_for_change(change_dir: Path) -> Path | None:
    for candidate in (change_dir, *change_dir.parents):
        meta = candidate / ".sppl-benchmark"
        if (meta / "agent-request.md").is_file() or (meta / "environment.json").is_file():
            return meta
    return None


def _benchmark_environment(change_dir: Path) -> dict[str, Any]:
    meta = _benchmark_dir_for_change(change_dir)
    if meta is None:
        return {}
    path = meta / "environment.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"invalid benchmark environment.json: {path}: {exc}") from exc
    return data if isinstance(data, dict) else {}


def _benchmark_request_file(change_dir: Path) -> Path | None:
    meta = _benchmark_dir_for_change(change_dir)
    if meta is None:
        return None
    path = meta / "agent-request.md"
    return path.resolve() if path.is_file() else None


def _bind_request(state: dict[str, Any], change_dir: Path, args: argparse.Namespace) -> None:
    request_file = _source_path(getattr(args, "request_file", None), "SPPL_REQUEST_FILE")
    contract_file = _source_path(
        getattr(args, "request_contract", None),
        "SPPL_REQUEST_CONTRACT",
    )
    if not request_file:
        request_file = _benchmark_request_file(change_dir)
    if contract_file and not request_file:
        raise SystemExit("request contract requires --request-file or SPPL_REQUEST_FILE")
    if not request_file:
        return

    machine_dir = change_dir / ".sppl"
    target = machine_dir / "request.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(request_file, target)
    request_sha = hashlib.sha256(target.read_bytes()).hexdigest()
    state["request"]["artifact"] = target.as_posix()
    state["request"]["sha256"] = request_sha

    if contract_file:
        contract_target = machine_dir / "request-contract.yaml"
        shutil.copyfile(contract_file, contract_target)
        contract = read_yaml(contract_target)
        if str(contract.get("request_sha256") or "") != request_sha:
            raise SystemExit(
                "request contract request_sha256 does not match the locked request file"
            )
        state["request"]["contract"] = contract_target.as_posix()
        state["request"]["contract_sha256"] = hashlib.sha256(
            contract_target.read_bytes()
        ).hexdigest()


def _bind_benchmark_metadata(state: dict[str, Any], change_dir: Path) -> None:
    env = _benchmark_environment(change_dir)
    if not env:
        return
    model = env.get("model")
    if model and not state.get("change", {}).get("primary_model"):
        state["change"]["primary_model"] = str(model)
    expected_request_sha = env.get("request_sha256")
    actual_request_sha = state.get("request", {}).get("sha256")
    if (
        expected_request_sha
        and actual_request_sha
        and str(expected_request_sha) != str(actual_request_sha)
    ):
        raise SystemExit(
            "benchmark environment request_sha256 does not match the locked request file"
        )


def cmd_init(args: argparse.Namespace) -> None:
    change_dir = Path(args.change_dir)
    state_path = change_dir / ".sppl" / "state.yaml"
    legacy_state_path = change_dir / ".sppl.yaml"
    if state_path.exists() or legacy_state_path.exists():
        existing = state_path if state_path.exists() else legacy_state_path
        raise SystemExit(
            f"SPPL state already exists at {existing}; refuse to overwrite. "
            "Do not delete it or retry init with --force. "
            "Read the existing state with `state get --state <path> phase` and run `guard --state <path>`."
        )
    change_dir.mkdir(parents=True, exist_ok=True)
    state = template_state(args.change_name, args.workflow, change_dir)
    _bind_request(state, change_dir, args)
    _bind_benchmark_metadata(state, change_dir)
    write_yaml(state_path, state)
    trace_path = trace_path_for(state_path, state)
    trace_path.write_text("", encoding="utf-8")
    append_trace(trace_path, "phase_enter", phase="open", actor="main")
    print(f"initialized {state_path}")


def cmd_get(args: argparse.Namespace) -> None:
    state = read_yaml(Path(args.state))
    value = dotted_get(state, args.key)
    if value is None:
        raise SystemExit(f"Missing key: {args.key}")
    print(value)


def _checkpoint_head(state_path: Path) -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=state_path.parent,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def _checkpoint_task_ids(state_path: Path, state: dict[str, Any]) -> set[str]:
    value = dotted_get(state, "artifacts.tasks")
    if not value:
        return set()
    path = Path(str(value))
    if not path.is_absolute():
        root = project_root_for_state(state_path)
        path = root / path
    if not path.is_file():
        return set()
    task_re = re.compile(r"^\s*[-*]\s*\[[ xX]\]\s*(?P<text>.+)")
    task_ids: set[str] = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = task_re.match(line)
        if match and (task_id := task_item_id(match.group("text"))):
            task_ids.add(task_id)
    return task_ids


def cmd_checkpoint(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    if state.get("phase") != "build":
        raise SystemExit(f"checkpoint requires phase=build, got {state.get('phase')!r}")
    task_ids = _checkpoint_task_ids(state_path, state)
    if args.task_id not in task_ids:
        raise SystemExit(f"checkpoint task_id not found in tasks.md: {args.task_id}")

    path = machine_dir_for_state(state_path) / "build-checkpoint.yaml"
    existing: dict[str, Any] = {}
    if path.is_file():
        try:
            existing = read_yaml(path)
        except SystemExit:
            existing = {}
    now = utc_now()
    started_at = (
        existing.get("started_at")
        if existing.get("task_id") == args.task_id
        else now
    )
    payload = {
        "schema_version": 1,
        "change": str((state.get("change") or {}).get("name") or change_dir_for_state(state_path).name),
        "phase": "build",
        "task_id": args.task_id,
        "status": args.status,
        "started_at": started_at or now,
        "updated_at": now,
        "head_ref": _checkpoint_head(state_path),
        "files": list(args.file or []),
        "note": args.note,
        "last_command": args.last_command,
    }
    write_yaml(path, payload)
    print(f"checkpoint: {args.task_id} status={args.status} path={path}")


DESIGN_CONTRACT_KEYS = frozenset({
    "configuration.status",
    "verification.e2e.required",
    "verification.e2e.command",
    "verification.e2e.reason",
})


def _design_contract_set_error(state: dict[str, Any], key: str, user_confirmed: bool) -> str | None:
    if key not in DESIGN_CONTRACT_KEYS:
        return None
    if state.get("phase") == "design":
        return None
    if user_confirmed:
        return None
    return (
        f"Cannot set {key} outside design phase (current phase={state.get('phase')}). "
        "Set during sppl-design, or return to design with clarification_needed; "
        "never hand-edit .sppl.yaml. If e2e env is unavailable, use "
        "environment.e2e_snapshot_status=blocked via doctor during prepare."
    )


def cmd_set(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    if args.key in {"phase", "status"} or args.key == "gates" or args.key.startswith("gates."):
        raise SystemExit("Use set-phase to mutate phase, status, or gates")

    contract_error = _design_contract_set_error(state, args.key, getattr(args, "user_confirmed", False))
    if contract_error:
        print(contract_error, file=sys.stderr)
        raise SystemExit(1)

    dotted_set(state, args.key, args.value)
    write_yaml(state_path, state)


def cmd_review_design(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    artifact = args.artifact or dotted_get(state, "artifacts.design_review")
    if not artifact:
        raise SystemExit("artifacts.design_review is required")
    if not Path(str(artifact)).exists():
        raise SystemExit(f"design review artifact not found: {artifact}")

    dotted_set(state, "artifacts.design_review", str(artifact))
    dotted_set(state, "review.design.coverage", args.coverage)
    dotted_set(state, "review.design.adversarial", args.adversarial)
    dotted_set(state, "review.design.blockers", args.blockers)
    dotted_set(state, "review.design.reviewer", args.reviewer)
    write_yaml(state_path, state)

    trace_path = trace_path_for(state_path, state)
    append_trace(
        trace_path,
        "evidence_added",
        phase="design",
        actor=args.actor,
        type="design-coverage-review",
        artifact=str(artifact),
        reviewer=args.reviewer,
    )
    append_trace(
        trace_path,
        "evidence_added",
        phase="design",
        actor=args.actor,
        type="design-adversarial-review",
        artifact=str(artifact),
        reviewer=args.reviewer,
    )



def _force_with_reason_allowed(user_confirmed: bool) -> bool:
    return user_confirmed or os.environ.get("SPPL_ALLOW_FORCE") == "1"


def _verification_pass_recorded(state_path: Path, state: dict[str, Any]) -> bool:
    trace_path = trace_path_for(state_path, state)
    if not trace_path.exists():
        return False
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
    return any(
        (
            event.get("event") == "evidence_added"
            and event.get("type") == "verification-pass"
            and event.get("phase") == "verify"
        )
        for event in events_since_latest_phase_enter(events, "verify")
    )


def complete_verify_transition(state_path: Path, actor: str = "main") -> bool:
    """Record verification-pass and advance verify -> archive as one trusted operation.

    Returns True when this call created verification-pass. An existing pass is
    treated as recoverable state so a previous interrupted verify-exit can finish.
    """
    state = read_yaml(state_path)
    if state.get("phase") != "verify":
        raise SystemExit(f"complete verify transition requires phase=verify, got {state.get('phase')!r}")

    pass_recorded = _verification_pass_recorded(state_path, state)
    errors = transition_precondition_errors(
        state_path,
        state,
        "verify",
        "archive",
        for_verify_exit=not pass_recorded,
    )
    if errors:
        print("Missing requirements before completing verify:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        raise SystemExit(1)

    trace_path = trace_path_for(state_path, state)
    if not pass_recorded:
        artifact = dotted_get(state, "artifacts.verification_report") or "verification-report.md"
        append_trace(
            trace_path,
            "evidence_added",
            phase="verify",
            actor=actor,
            type="verification-pass",
            artifact=str(artifact),
        )

    append_trace(trace_path, "phase_exit", phase="verify", actor=actor)
    state.setdefault("gates", {})["verify"] = "passed"
    state["phase"] = "archive"
    state.setdefault("gates", {}).setdefault("archive", "pending")
    write_yaml(state_path, state)
    append_trace(trace_path, "phase_enter", phase="archive", actor=actor)
    print("phase: verify -> archive")
    return not pass_recorded


def _enforce_transition_preconditions(
    state_path: Path,
    state: dict[str, Any],
    old_phase: str,
    to_phase: str,
    actor: str,
    force_with_reason: str | None,
    user_confirmed: bool,
) -> None:
    if force_with_reason and not request_contract_force_allowed(state_path, state):
        raise SystemExit(
            "request contract sets force_allowed=false; "
            "--force-with-reason is disabled for this run"
        )
    if force_with_reason and old_phase == "archive" and to_phase == "done":
        raise SystemExit(
            "archive -> done is non-waivable; rerun <sppl> archive and fix its "
            "reported failure instead of using --force-with-reason"
        )
    errors = transition_precondition_errors(state_path, state, old_phase, to_phase)
    blocked = non_waivable_transition_errors(state_path, state, old_phase, to_phase)
    if not errors:
        return
    if force_with_reason and blocked:
        print("Non-waivable gate failures:", file=sys.stderr)
        for error in blocked:
            print(f"- {error}", file=sys.stderr)
        print(
            "verify-exit-owned pass, structured review gates, and review source integrity "
            "cannot be bypassed with --force-with-reason.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    if force_with_reason:
        if not _force_with_reason_allowed(user_confirmed):
            print(
                "--force-with-reason requires --user-confirmed when the user explicitly "
                "requested a forced transition, or SPPL_ALLOW_FORCE=1 for migration scripts.",
                file=sys.stderr,
            )
            raise SystemExit(1)
        append_trace(
            trace_path_for(state_path, state),
            "evidence_added",
            phase=old_phase,
            actor=actor,
            type="force-with-reason",
            artifact=state_path.as_posix(),
            reason=force_with_reason,
            missing="; ".join(errors),
        )
        return
    print(f"Missing requirements before exiting {old_phase}:", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    print(
        "Fix missing requirements and rerun guard. Do not use --force-with-reason unless the user "
        "explicitly requests it (--user-confirmed).",
        file=sys.stderr,
    )
    raise SystemExit(1)


def cmd_set_phase(args: argparse.Namespace) -> None:
    state_path = Path(args.state)
    state = read_yaml(state_path)
    workflow = state.get("workflow", "full")
    allowed = WORKFLOW_PHASE_ORDER.get(workflow)
    if not allowed or args.to not in allowed:
        raise SystemExit(f"Phase {args.to} not allowed for workflow {workflow}")

    old_phase = state.get("phase")
    if old_phase not in allowed:
        raise SystemExit(f"Current phase {old_phase} not allowed for workflow {workflow}")
    if old_phase == args.to:
        raise SystemExit(f"Already in phase: {args.to}")
    if old_phase == "done":
        raise SystemExit("done is terminal; refusing phase transition")

    old_index = allowed.index(old_phase)

    new_index = allowed.index(args.to)
    if args.no_pass:
        if args.force_with_reason:
            raise SystemExit(
                "--force-with-reason is invalid with --no-pass; "
                "return transitions do not bypass forward gates"
            )
        if args.to not in RETURN_PHASES.get(workflow, set()) or new_index >= old_index:
            raise SystemExit(f"Return transition {old_phase} -> {args.to} not allowed for workflow {workflow}")
        if workflow == "full" and args.to == "design":
            errors = return_to_design_errors(state_path, state)
            if errors:
                for error in errors:
                    print(error, file=sys.stderr)
                raise SystemExit(1)
    elif old_index + 1 >= len(allowed) or new_index != old_index + 1:

        expected = "terminal" if old_index + 1 >= len(allowed) else allowed[old_index + 1]
        raise SystemExit(f"Phase transition must be adjacent: expected {expected}")

    if not args.no_pass:
        _enforce_transition_preconditions(
            state_path,
            state,
            old_phase,
            args.to,
            args.actor,
            args.force_with_reason,
            getattr(args, "user_confirmed", False),
        )

    trace_path = trace_path_for(state_path, state)

    if old_phase in PHASES:
        if not args.no_pass:
            state.setdefault("gates", {})[old_phase] = "passed"
        append_trace(trace_path, "phase_exit", phase=old_phase, actor=args.actor)

    state["phase"] = args.to

    if old_phase == "archive" and args.to == "done":
        state["status"] = "completed"
    elif args.to == "abandoned":
        state["status"] = "abandoned"

    if args.to in PHASES:
        state.setdefault("gates", {}).setdefault(args.to, "pending")

    write_yaml(state_path, state)
    append_trace(trace_path, "phase_enter", phase=args.to, actor=args.actor)
    print(f"phase: {old_phase} -> {args.to}")


def cmd_rewrite_paths(args: argparse.Namespace) -> None:
    """Idempotently rewrite artifact paths after `openspec archive` has moved the change directory.

    Replace every leading occurrence of --from with --to inside artifacts.* string
    values. The state file location itself is not moved here; the caller passes the
    state file at its new on-disk location.
    """
    state_path = Path(args.state)
    state = read_yaml(state_path)
    artifacts = state.get("artifacts")
    if not isinstance(artifacts, dict):
        raise SystemExit("artifacts: missing or not a mapping; cannot rewrite")

    src = args.src.replace("\\", "/").rstrip("/")
    dst = args.dst.replace("\\", "/").rstrip("/")
    if not src or not dst:
        raise SystemExit("--from and --to must be non-empty")
    if src == dst:
        print("rewrite-paths: source equals destination; nothing to do")
        return

    rewritten: list[str] = []
    for key, value in list(artifacts.items()):
        if not isinstance(value, str) or not value:
            continue
        normalized = value.replace("\\", "/")
        if normalized == src or normalized.startswith(src + "/"):
            artifacts[key] = dst + normalized[len(src):]
            rewritten.append(f"artifacts.{key}")

    request = state.get("request")
    if isinstance(request, dict):
        for key in ("artifact", "contract"):
            value = request.get(key)
            if not isinstance(value, str) or not value:
                continue
            normalized = value.replace("\\", "/")
            if normalized == src or normalized.startswith(src + "/"):
                request[key] = dst + normalized[len(src):]
                rewritten.append(f"request.{key}")

    handoff = state.get("handoff")
    if isinstance(handoff, dict):
        value = handoff.get("design_context")
        if isinstance(value, str) and value:
            normalized = value.replace("\\", "/")
            if normalized == src or normalized.startswith(src + "/"):
                handoff["design_context"] = dst + normalized[len(src):]
                rewritten.append("handoff.design_context")

    ctx_value = dotted_get(state, "handoff.design_context")
    if ctx_value:
        root = project_root_for_state(state_path)
        ctx_path = Path(str(ctx_value))
        if not ctx_path.is_absolute():
            ctx_path = root / ctx_path
        if ctx_path.exists():
            try:
                payload = json.loads(ctx_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                payload = None
            if isinstance(payload, dict) and isinstance(payload.get("sources"), list):
                for item in payload["sources"]:
                    if not isinstance(item, dict):
                        continue
                    path_value = str(item.get("path", "")).replace("\\", "/")
                    if "logical_path" not in item:
                        item["logical_path"] = (
                            path_value[len(src):].lstrip("/")
                            if path_value == src or path_value.startswith(src + "/")
                            else path_value
                        )
                    if path_value == src or path_value.startswith(src + "/"):
                        item["path"] = dst + path_value[len(src):]
                payload["context_hash"] = context_hash(payload["sources"])
                state.setdefault("handoff", {})["hash"] = payload["context_hash"]
                ctx_path.write_text(
                    json.dumps(payload, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
                rewritten.append("handoff.design_context.sources")

    write_yaml(state_path, state)

    task_gates_value = dotted_get(state, "artifacts.task_gates")
    if task_gates_value:
        root = project_root_for_state(state_path)
        task_gates_path = Path(str(task_gates_value))
        if not task_gates_path.is_absolute():
            task_gates_path = root / task_gates_path
        if task_gates_path.exists():
            task_gates = read_yaml(task_gates_path)
            nested_rewrites = 0

            def _rewrite_nested(value: Any) -> Any:
                nonlocal nested_rewrites
                if isinstance(value, dict):
                    return {key: _rewrite_nested(item) for key, item in value.items()}
                if isinstance(value, list):
                    return [_rewrite_nested(item) for item in value]
                if isinstance(value, str):
                    normalized = value.replace("\\", "/")
                    if normalized == src or normalized.startswith(src + "/"):
                        nested_rewrites += 1
                        return dst + normalized[len(src):]
                return value

            rewritten_task_gates = _rewrite_nested(task_gates)
            if nested_rewrites:
                write_yaml(task_gates_path, rewritten_task_gates)
                rewritten.append(f"artifacts.task_gates nested paths ({nested_rewrites})")

    if rewritten:
        print(f"rewrite-paths: rewrote {len(rewritten)} artifact path(s): {', '.join(rewritten)}")
    else:
        print("rewrite-paths: no artifact paths matched (already rewritten or different prefix)")


def cmd_trace(args: argparse.Namespace) -> None:
    if args.event in {"phase_enter", "phase_exit"}:
        raise SystemExit("Use set-phase to emit phase_enter / phase_exit events")
    if args.event not in TRACE_EVENTS:
        print(f"Unknown trace event: {args.event}. Allowed: {sorted(TRACE_EVENTS)}", file=sys.stderr)
        raise SystemExit(2)
    state_path = Path(args.state)
    state = read_yaml(state_path)
    extra: dict[str, Any] = {}
    for item in args.data or []:
        key, sep, value = item.partition("=")
        if not key or not sep:
            raise SystemExit(f"Invalid --data: {item}")
        extra[key] = value
    missing = [key for key in EVENT_REQUIRED_FIELDS.get(args.event, []) if key not in extra]
    if missing:
        raise SystemExit(f"Trace event {args.event} missing required data: {', '.join(missing)}")
    if args.event == "evidence_added":
        evidence_type = str(extra.get("type", ""))
        if evidence_type == "verification-pass":
            raise SystemExit(
                "verification-pass must be emitted by verify-exit, not manual state trace"
            )
        if evidence_type == "sppl-archive-wrapper":
            raise SystemExit(
                "sppl-archive-wrapper must be emitted by <sppl> archive, "
                "not manual state trace"
            )
        if evidence_type.startswith(('"', "'")) or evidence_type.endswith(('"', "'")):
            raise SystemExit(
                f"evidence_added type must not be quoted: {evidence_type!r}; "
                "use --data type=<name> --data artifact=<path>"
            )
        if "result" in extra and not extra.get("artifact"):
            raise SystemExit(
                "evidence_added requires artifact=<path>, not result=...; "
                "see skills/sppl/reference/trace-events.md"
            )
        if args.phase == "verify" and evidence_type in VERIFY_SUBAGENT_ACTORS:
            expected_actor = VERIFY_SUBAGENT_ACTORS[evidence_type]
            if args.actor != expected_actor:
                raise SystemExit(
                    f"verify evidence type={evidence_type} requires --actor {expected_actor}; "
                    "dispatch read-only subagent — main agent must not self-review"
                )
            expected_artifact = VERIFY_SUBAGENT_ARTIFACTS[evidence_type]
            artifact = str(extra.get("artifact", ""))
            normalized = artifact.replace("\\", "/")
            while normalized.startswith("./"):
                normalized = normalized[2:]
            root = project_root_for_state(state_path)
            change_dir = change_dir_for_state(state_path)
            try:
                change_rel = change_dir.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                change_rel = change_dir.as_posix()
            if normalized not in {expected_artifact, f"{change_rel}/{expected_artifact}"}:
                raise SystemExit(
                    f"verify evidence type={evidence_type} requires artifact={expected_artifact} "
                    "(raw subagent output), not the final report"
                )
            artifact_path = change_dir / expected_artifact if normalized == expected_artifact else root / normalized
            if not artifact_path.exists() or not artifact_path.read_text(encoding="utf-8").strip():
                raise SystemExit(
                    f"verify evidence type={evidence_type} requires non-empty raw subagent output: "
                    f"{expected_artifact}"
                )
    if "gate" in extra and extra["gate"] not in PHASES:
        raise SystemExit(f"Trace event {args.event} has invalid gate: {extra['gate']}")
    if args.event == "review_loop" and extra.get("kind") not in {"correctness", "maintainability", "cross_model"}:
        raise SystemExit("Trace event review_loop requires kind=correctness|maintainability|cross_model")
    append_trace(trace_path_for(state_path, state), args.event, phase=args.phase, actor=args.actor, **extra)


def cmd_validate(args: argparse.Namespace) -> None:
    require_yaml()
    yaml_path = Path(args.file)
    schema_path = Path(args.schema)
    doc = read_yaml(yaml_path)
    errors = validate_document_against_schema_file(doc, schema_path)
    if errors:
        print(f"validate FAILED: {yaml_path.as_posix()} against {schema_path.as_posix()}")
        for error in errors:
            print(f"- {error}")
        raise SystemExit(1)
    print("validate OK")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SPPL state helper")
    sub = parser.add_subparsers(required=True)

    init = sub.add_parser("init", help="Initialize .sppl/state.yaml and .sppl/trace.jsonl in a change dir")
    init.add_argument("--change-dir", required=True)
    init.add_argument("--change-name", required=True)
    init.add_argument("--workflow", default="full", choices=["full", "hotfix", "tweak"])
    init.add_argument("--request-file", help="Authoritative original request to lock under .sppl/")
    init.add_argument("--request-contract", help="Machine-checkable acceptance contract bound to the request")
    init.set_defaults(func=cmd_init)

    get = sub.add_parser("get", help="Read one dotted state key")
    get.add_argument("--state", required=True)
    get.add_argument("key")
    get.set_defaults(func=cmd_get)

    checkpoint = sub.add_parser("checkpoint", help="Write the resumable build task checkpoint")
    checkpoint.add_argument("--state", required=True)
    checkpoint.add_argument("--task-id", required=True)
    checkpoint.add_argument("--status", required=True, choices=["in-progress", "blocked", "completed"])
    checkpoint.add_argument("--note")
    checkpoint.add_argument("--file", action="append", default=[])
    checkpoint.add_argument("--last-command")
    checkpoint.set_defaults(func=cmd_checkpoint)

    set_cmd = sub.add_parser("set", help="Set one dotted state key (phase/gates not allowed)")
    set_cmd.add_argument("--state", required=True)
    set_cmd.add_argument("key")
    set_cmd.add_argument("value")
    set_cmd.add_argument(
        "--user-confirmed",
        action="store_true",
        help="Required to change design contract keys outside design phase when user explicitly approved",
    )
    set_cmd.set_defaults(func=cmd_set)

    review_design = sub.add_parser("review-design", help="Record machine-checkable design review status and evidence")
    review_design.add_argument("--state", required=True)
    review_design.add_argument("--artifact", required=True)
    review_design.add_argument("--coverage", required=True, choices=["passed", "blocked"])
    review_design.add_argument("--adversarial", required=True, choices=["passed", "blocked"])
    review_design.add_argument("--blockers", required=True, choices=["none", "blocked"])
    review_design.add_argument("--reviewer", required=True, choices=["main", "subagent"])
    review_design.add_argument("--actor", default="main")
    review_design.set_defaults(func=cmd_review_design)

    set_phase = sub.add_parser("set-phase", help="Atomic checked phase transition with trace")
    set_phase.add_argument("--state", required=True)
    set_phase.add_argument("--to", required=True)
    set_phase.add_argument("--actor", default="main")
    set_phase.add_argument("--no-pass", action="store_true",
                           help="Do not mark previous gate as passed (use for return_to_build flows)")
    set_phase.add_argument("--force-with-reason",
                           help="Override missing exit requirements for explicit recovery/migration and record rationale")
    set_phase.add_argument(
        "--user-confirmed",
        action="store_true",
        help="Required with --force-with-reason when the user explicitly approved bypassing gates",
    )
    set_phase.set_defaults(func=cmd_set_phase)

    advance = sub.add_parser("advance", help="Preferred forward transition alias for set-phase with checks enabled")
    advance.add_argument("--state", required=True)
    advance.add_argument("--to", required=True)
    advance.add_argument("--actor", default="main")
    advance.add_argument("--force-with-reason",
                         help="Override missing exit requirements for explicit recovery/migration and record rationale")
    advance.add_argument(
        "--user-confirmed",
        action="store_true",
        help="Required with --force-with-reason when the user explicitly approved bypassing gates",
    )
    advance.set_defaults(func=cmd_set_phase, no_pass=False)

    rewrite = sub.add_parser(
        "rewrite-paths",
        help="Rewrite artifacts.* paths after `openspec archive` moved the change dir; idempotent.",
    )
    rewrite.add_argument("--state", required=True, help="Path to .sppl/state.yaml at its new (post-archive) location")
    rewrite.add_argument("--from", dest="src", required=True, help="Old path prefix, e.g. openspec/changes/<name>")
    rewrite.add_argument("--to", dest="dst", required=True, help="New path prefix, e.g. openspec/changes/archive/<date>-<name>")
    rewrite.set_defaults(func=cmd_rewrite_paths)

    trace = sub.add_parser("trace", help="Append one trace event (phase_enter/phase_exit forbidden here)")
    trace.add_argument("--state", required=True)
    trace.add_argument("--phase", required=True)
    trace.add_argument("--event", required=True)
    trace.add_argument("--actor", default="main")
    trace.add_argument("--data", action="append", default=[])
    trace.set_defaults(func=cmd_trace)

    validate = sub.add_parser("validate", help="Validate a YAML file against a JSON Schema")
    validate.add_argument("--file", required=True)
    validate.add_argument("--schema", required=True)
    validate.set_defaults(func=cmd_validate)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    args.func(args)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
