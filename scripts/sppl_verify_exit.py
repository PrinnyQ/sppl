#!/usr/bin/env python3
"""Atomic verify-phase exit: audit, guard, and advance to archive."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _hardening import project_root_for_state  # noqa: E402
from _preconditions import (  # noqa: E402
    tasks_md_status,
    transition_precondition_errors,
)
from _review import (  # noqa: E402
    collect_review_findings,
    review_finding_errors,
    write_review_findings,
)
from _yaml_io import read_yaml  # noqa: E402
from sppl_state import complete_verify_transition  # noqa: E402

SCRIPT_DIR = Path(__file__).resolve().parent


def _run(script: str, args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run SPPL verify exit ritual (audit, guard, set-phase archive)",
    )
    parser.add_argument("--state", required=True, help="Path to openspec/changes/<name>/.sppl/state.yaml")
    args = parser.parse_args()

    state_path = Path(args.state)
    state = read_yaml(state_path)
    phase = state.get("phase")
    if phase != "verify":
        print(f"verify-exit requires phase=verify, got {phase!r}", file=sys.stderr)
        return 1

    cwd = project_root_for_state(state_path)

    for warning in tasks_md_status(state):
        print(f"blocked: {warning}", file=sys.stderr)
        return 1

    missing = transition_precondition_errors(
        state_path,
        state,
        "verify",
        "archive",
        for_verify_exit=True,
    )
    if missing:
        print("verify-exit blocked:", file=sys.stderr)
        for item in missing:
            print(f"- {item}", file=sys.stderr)
        print(
            "Complete sppl-verify steps (audit, openspec validate, subagent reviews, "
            "reports, trace evidence, state set artifact paths) before verify-exit.",
            file=sys.stderr,
        )
        return 1

    findings = collect_review_findings(state_path, state)
    write_review_findings(state_path, state, findings)
    print(f"verify-exit: collected {len(findings)} review finding(s)")

    finding_errors = review_finding_errors(state_path, state)
    if finding_errors:
        print("verify-exit blocked by review findings:", file=sys.stderr)
        for item in finding_errors:
            print(f"- {item}", file=sys.stderr)
        return 1

    steps: list[tuple[str, list[str]]] = [
        ("sppl_audit.py", ["--state", str(state_path)]),
        ("sppl_guard.py", ["--state", str(state_path), "--allow-pending-exit"]),
    ]

    for script, step_args in steps:
        label = f"{script} {' '.join(step_args)}"
        print(f"verify-exit: {label}")
        result = _run(script, step_args, cwd)
        if result.returncode != 0:
            print(f"verify-exit failed at: {label}", file=sys.stderr)
            return result.returncode

    created_pass = complete_verify_transition(state_path)
    if created_pass:
        print("verify-exit: recorded verification-pass")
    else:
        print("verify-exit: recovered existing verification-pass")

    print("verify-exit: OK (phase is now archive)")
    print("REQUIRED_NEXT_SKILL: sppl-archive")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
