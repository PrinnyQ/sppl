#!/usr/bin/env python3
"""SPPL phase-exit precondition check."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _preconditions import (  # noqa: E402
    build_exit_pending_assessment,
    design_snapshot_contract_drift_errors,
    empty_shell_assessment,
    handoff_drift_details,
    next_phase_for,
    premature_main_spec_warnings,
    task_gates_evidence_quality,
    tasks_md_status,
    transition_precondition_errors,
    verify_exit_pending_assessment,
    verify_ritual_incomplete_warnings,
)
from _yaml_io import read_yaml  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="SPPL phase-exit precondition check")
    parser.add_argument("--state", required=True)
    parser.add_argument(
        "--allow-pending-exit",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args()

    state_path = Path(args.state)
    state = read_yaml(state_path)
    phase = str(state.get("phase", "unknown"))
    next_phase = next_phase_for(state)

    verify_pending = verify_exit_pending_assessment(state_path, state)
    for_verify_exit = bool(verify_pending.get("pending"))

    missing: list[str] = []
    if next_phase:
        missing = transition_precondition_errors(
            state_path,
            state,
            phase,
            next_phase,
            for_verify_exit=for_verify_exit,
        )

    path_warnings: list[str] = premature_main_spec_warnings(state_path, state)
    contract_drift: list[str] = design_snapshot_contract_drift_errors(state_path, state)
    tasks_warnings: list[str] = []
    evidence_warnings: list[str] = []
    if phase in ("build", "verify", "archive"):
        tasks_warnings = tasks_md_status(state)
        evidence_warnings = task_gates_evidence_quality(state)

    print(f"phase: {phase}")

    build_pending = build_exit_pending_assessment(state_path, state)
    build_exit_pending = bool(build_pending.get("pending"))
    if build_exit_pending:
        print("build_exit_pending: true")
        print(f"build_exit_reason: {build_pending.get('reason')}")
        if args.allow_pending_exit:
            print("build_exit_action: acknowledged by atomic exit")
        else:
            print(f"build_exit_action: {build_pending.get('action')}")

    verify_exit_pending = for_verify_exit
    if verify_exit_pending:
        print("verify_exit_pending: true")
        print(f"verify_exit_reason: {verify_pending.get('reason')}")
        if args.allow_pending_exit:
            print("verify_exit_action: acknowledged by atomic exit")
        else:
            print(f"verify_exit_action: {verify_pending.get('action')}")

    verify_ritual_warnings: list[str] = []
    if phase == "verify":
        verify_ritual_warnings = verify_ritual_incomplete_warnings(state_path, state)

    shell = empty_shell_assessment(state_path, state)
    if shell.get("is_empty_shell"):
        print("empty_shell: true")
        print(f"empty_shell_reason: {shell.get('reason')}")
        print("empty_shell_action: ask user to choose recover (openspec instructions proposal) or abandon-and-recreate after explicit confirmation")

    if missing:
        print("missing:")
        for item in missing:
            print(f"- {item}")

        if state.get("workflow") == "full" and any("handoff hash drift" in item for item in missing):
            normalized = phase == "prepare"
            drift = handoff_drift_details(state_path, state, tasks_scope_normalized=normalized)
            if drift:
                print("handoff_drift:")
                for item in drift:
                    print(f"- {item}")

    if contract_drift:
        print("design_contract_drift:")
        for item in contract_drift:
            print(f"- {item}")

    if path_warnings:
        print("openspec_path:")
        for item in path_warnings:
            print(f"- {item}")

    if tasks_warnings:
        print("tasks_md:")
        for item in tasks_warnings:
            print(f"- {item}")

    if evidence_warnings:
        print("evidence_quality:")
        for item in evidence_warnings:
            print(f"- {item}")

    if verify_ritual_warnings:
        print("verify_ritual:")
        for item in verify_ritual_warnings:
            print(f"- {item}")

    if build_exit_pending and not args.allow_pending_exit:
        print("next_action: run <sppl> build-exit --state <path> immediately, then call sppl-verify")
        return 1

    if verify_exit_pending and not args.allow_pending_exit:
        print("next_action: run <sppl> verify-exit --state <path> immediately, then call sppl-archive")
        return 1

    if missing or contract_drift or path_warnings or tasks_warnings or evidence_warnings or verify_ritual_warnings:
        print(
            "next_action: stay in current phase, fix missing items above, rerun guard until exit 0; "
            "do NOT use --force-with-reason unless the user explicitly requests it with --user-confirmed"
        )
        return 1

    if (build_exit_pending or verify_exit_pending) and args.allow_pending_exit:
        print("missing: none")
        print("next_action: pending exit acknowledged by atomic exit")
        return 0

    print("missing: none")
    print("next_action: continue phase-specific gate checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
