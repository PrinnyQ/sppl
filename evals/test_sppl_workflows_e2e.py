#!/usr/bin/env python3
"""End-to-end smoke tests for SPPL workflow happy paths."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import hashlib
import yaml

ROOT = Path(__file__).resolve().parents[3]
SPPL = ROOT / "skills" / "sppl" / "scripts" / "sppl.py"


def run_sppl(
    args: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(SPPL), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"sppl failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def state_set(root: Path, state_path: Path, key: str, value: str) -> None:
    run_sppl(["state", "set", "--state", str(state_path), key, value], cwd=root, check=True)


def record_evidence(
    root: Path,
    state_path: Path,
    phase: str,
    evidence_type: str,
    artifact: str,
    *,
    actor: str = "main",
) -> None:
    run_sppl(
        [
            "state", "trace",
            "--state", str(state_path),
            "--phase", phase,
            "--event", "evidence_added",
            "--actor", actor,
            "--data", f"type={evidence_type}",
            "--data", f"artifact={artifact}",
        ],
        cwd=root,
        check=True,
    )


def record_command(root: Path, state_path: Path, phase: str, command: str, exit_code: int = 0) -> None:
    run_sppl(
        [
            "state", "trace",
            "--state", str(state_path),
            "--phase", phase,
            "--event", "command_run",
            "--data", f"command={command}",
            "--data", f"exit_code={exit_code}",
        ],
        cwd=root,
        check=True,
    )


def write_task_gates(
    change_dir: Path,
    task_description: str,
    with_result: bool,
    *,
    with_pattern: bool = False,
    verified: bool = False,
    root: Path | None = None,
) -> None:
    result_block = ""
    if with_result:
        if verified:
            if root is None:
                raise AssertionError("root is required for verified task evidence")
            report = change_dir / ".sppl" / "test-results.json"
            report.write_text(
                '{"summary":{"total":1,"passed":1,"failed":0,"skipped":0}}\n',
                encoding="utf-8",
            )
            head_ref = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            result_block = (
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: verified\n"
                "        command: pytest\n"
                "        format: pytest-json\n"
                "        output_ref: openspec/changes/demo/.sppl/test-results.json\n"
                f"        sha256: {hashlib.sha256(report.read_bytes()).hexdigest()}\n"
                "        exit_code: 0\n"
                f"        head_ref: {head_ref}\n"
                f"        collected_at: '{datetime.now(timezone.utc).isoformat()}'\n"
            )
        else:
            result_block = (
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: observed\n"
                "        command: pytest\n"
                "        exit_code: 0\n"
            )
    task_gates = (
        "tasks:\n"
        "  - id: T1\n"
        "    source: openspec/changes/demo/tasks.md#1\n"
        f"    description: {task_description}\n"
        "    required_evidence:\n"
        "      - type: test\n"
        "        command: pytest\n"
        "    completion_rule: all_evidence_present\n"
        f"{result_block}"
    )
    task_gates_path = change_dir / ".sppl" / "task-gates.yaml"
    task_gates_path.write_text(task_gates, encoding="utf-8")
    if with_pattern:
        pattern_dir = change_dir / ".sppl"
        pattern_dir.mkdir(parents=True, exist_ok=True)
        pattern_path = pattern_dir / "patterns.md"
        pattern_path.write_text(
            "---\n"
            "schema_version: 1\n"
            "required: true\n"
            "reason: architecture.review_status=reviewed\n"
            "assignments:\n"
            "  - id: PM-001\n"
            "    task_ids: [T1]\n"
            "    target: src/demo.py\n"
            "    role: service\n"
            "    data_flow: request-response\n"
            "    analog: src/existing.py\n"
            "    symbols: [ExistingService]\n"
            "    status: reuse\n"
            "---\n\n# Pattern Map\n",
            encoding="utf-8",
        )
        data = yaml.safe_load(task_gates_path.read_text(encoding="utf-8"))
        data["pattern_map"] = {
            "path": "openspec/changes/demo/.sppl/patterns.md",
            "sha256": hashlib.sha256(pattern_path.read_bytes()).hexdigest(),
            "required": True,
        }
        data["tasks"][0]["pattern_refs"] = ["PM-001"]
        task_gates_path.write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=False),
            encoding="utf-8",
        )


def commit_fixture(root: Path) -> None:
    subprocess.run(["git", "init"], cwd=root, capture_output=True, check=True)
    subprocess.run(
        ["git", "config", "user.email", "sppl-eval@example.invalid"],
        cwd=root,
        check=True,
    )
    subprocess.run(["git", "config", "user.name", "SPPL Eval"], cwd=root, check=True)
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(
        ["git", "commit", "-m", "fixture baseline", "--allow-empty"],
        cwd=root,
        capture_output=True,
        check=True,
    )


def fake_openspec_env(root: Path) -> dict[str, str]:
    fake_bin = Path(tempfile.mkdtemp(prefix="sppl-fake-openspec-"))
    archive_dir = "openspec\\changes\\archive\\2026-06-08-demo"
    if os.name == "nt":
        fake = fake_bin / "openspec.cmd"
        fake.write_text(
            "@echo off\r\n"
            "if not \"%1\"==\"archive\" exit /B 2\r\n"
            "if not \"%2\"==\"demo\" exit /B 2\r\n"
            f"mkdir {archive_dir}\r\n"
            f"xcopy /E /I /Q openspec\\changes\\demo {archive_dir} >nul\r\n"
            "rmdir /S /Q openspec\\changes\\demo\r\n"
            "exit /B 0\r\n",
            encoding="utf-8",
        )
    else:
        fake = fake_bin / "openspec"
        fake.write_text(
            "#!/bin/sh\n"
            "[ \"$1\" = archive ] || exit 2\n"
            "[ \"$2\" = demo ] || exit 2\n"
            "mkdir -p openspec/changes/archive/2026-06-08-demo\n"
            "cp -R openspec/changes/demo/. openspec/changes/archive/2026-06-08-demo/\n"
            "rm -rf openspec/changes/demo\n",
            encoding="utf-8",
        )
        fake.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(fake_bin) + os.pathsep + env.get("PATH", "")
    return env


def prepare_archive_and_close(root: Path, change_dir: Path, state_path: Path, workflow: str) -> Path:
    run_sppl(
        [
            "summary",
            "--state", str(state_path),
            "--out", "openspec/changes/demo/.sppl/run-summary.yaml",
            "--update-state",
        ],
        cwd=root,
        check=True,
    )
    run_sppl(
        [
            "score",
            "--state", str(state_path),
            "--out", "openspec/changes/demo/.sppl/scorecard.yaml",
            "--update-state",
        ],
        cwd=root,
        check=True,
    )
    if workflow == "full":
        run_sppl(
            [
                "state", "trace",
                "--state", str(state_path),
                "--phase", "archive",
                "--event", "evidence_added",
                "--data", "type=implementation-branch-handled",
                "--data", "artifact=run-summary.yaml",
                "--data", "outcome=kept-with-reason",
            ],
            cwd=root,
            check=True,
        )

    env = fake_openspec_env(root)
    run_sppl(["archive", "--state", str(state_path)], cwd=root, env=env, check=True)

    archived_dir = root / "openspec" / "changes" / "archive" / "2026-06-08-demo"
    archived_state = archived_dir / ".sppl" / "state.yaml"
    assert archived_state.exists(), "archive closeout should leave state under openspec/changes/archive"
    assert not change_dir.exists(), "active change directory should be removed by openspec archive"
    state_text = archived_state.read_text(encoding="utf-8")
    assert "phase: done" in state_text, state_text
    assert "status: completed" in state_text, state_text
    assert "archive: passed" in state_text, state_text
    assert "openspec/changes/archive/2026-06-08-demo/.sppl/trace.jsonl" in state_text, state_text

    events = [
        json.loads(line)
        for line in (archived_dir / ".sppl" / "trace.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert events[-2]["event"] == "phase_exit" and events[-2]["phase"] == "archive", events[-2:]
    assert events[-1]["event"] == "phase_enter" and events[-1]["phase"] == "done", events[-2:]
    return archived_state


def record_verify_evidence(root: Path, state_path: Path) -> None:
    subagent_evidence = {
        "spec-conformance": ("subagent:openspec-conformance-checker", ".sppl/subagents/openspec-conformance-checker.md"),
        "test-audit": ("subagent:test-auditor", ".sppl/subagents/test-auditor.md"),
        "correctness-review": ("subagent:correctness-reviewer", ".sppl/subagents/correctness-reviewer.md"),
        "maintainability-review": ("subagent:maintainability-reviewer", ".sppl/subagents/maintainability-reviewer.md"),
    }
    out_dir = state_path.parent / "subagents"
    out_dir.mkdir(parents=True, exist_ok=True)
    subagent_body = (
        "| priority | severity | area | finding | evidence | required_action |\n"
        "|---|---|---|---|---|---|\n"
        "| P3 | NIT | fixture | no blocking finding | fixture | none |\n"
    )
    for _, artifact in subagent_evidence.values():
        (state_path.parent.parent / artifact).write_text(subagent_body, encoding="utf-8")
    record_evidence(root, state_path, "verify", "openspec-validate-pass", "openspec-validate.json")
    for kind in ("correctness", "maintainability"):
        run_sppl(
            [
                "state", "trace",
                "--state", str(state_path),
                "--phase", "verify",
                "--event", "review_loop",
                "--data", f"kind={kind}",
            ],
            cwd=root,
            check=True,
        )
    for evidence_type, (actor, artifact) in subagent_evidence.items():
        record_evidence(root, state_path, "verify", evidence_type, artifact, actor=actor)


def write_verify_reports(root: Path, change_dir: Path, state_path: Path) -> None:
    (change_dir / "verification-report.md").write_text(
        "## Testing Summary\n\n| task_id | expected verification | trace evidence | status |\n|---|---|---|---|\n\n"
        "## Verify Decision\n\n| item | priority | severity | decision | reason |\n|---|---|---|---|---|\n",
        encoding="utf-8",
    )
    review_table = (
        "| priority | severity | area | finding | evidence | required_action |\n"
        "|---|---|---|---|---|---|\n"
    )
    (change_dir / "review-report.md").write_text(review_table, encoding="utf-8")
    (change_dir / "maintainability-report.md").write_text(review_table, encoding="utf-8")
    for key, name in (
        ("artifacts.verification_report", "verification-report.md"),
        ("artifacts.review_report", "review-report.md"),
        ("artifacts.maintainability_report", "maintainability-report.md"),
    ):
        state_set(root, state_path, key, f"openspec/changes/demo/{name}")


def test_full_workflow_e2e() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_sppl(
            ["state", "init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"

        (change_dir / "proposal.md").write_text("# Proposal\n", encoding="utf-8")
        record_evidence(root, state_path, "open", "openspec-delegation", "proposal.md")
        run_sppl(["state", "advance", "--state", str(state_path), "--to", "design"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [ ] T1: implement demo\n", encoding="utf-8")
        (change_dir / "clarifications.md").write_text(
            "- [resolved] L0.Q1: scope confirmed\n"
            "- [resolved] L1.Q1: call chain confirmed\n"
            "- [resolved] L2.Q1: technical path confirmed\n"
            "- [resolved] L3.Q1: boundaries confirmed\n"
            "- [resolved] L4.Q1: plan direction confirmed\n"
            "- [resolved] L4.E2E: e2e=none; env=none; standard=pytest smoke evidence\n"
            "- [resolved] L5.Q1: task split confirmed\n",
            encoding="utf-8",
        )
        design_doc = root / "docs" / "superpowers" / "specs" / "2026-06-08-demo-design.md"
        design_doc.parent.mkdir(parents=True, exist_ok=True)
        design_doc.write_text("# Design\n", encoding="utf-8")
        (change_dir / "design-review.md").write_text("# Design Review\n", encoding="utf-8")
        state_set(root, state_path, "artifacts.design_doc", "docs/superpowers/specs/2026-06-08-demo-design.md")
        state_set(root, state_path, "configuration.status", "confirmed")
        state_set(root, state_path, "verification.e2e.required", "false")
        state_set(root, state_path, "verification.e2e.reason", "No task-level e2e needed for smoke test")
        run_sppl(
            [
                "state", "review-design",
                "--state", str(state_path),
                "--artifact", "openspec/changes/demo/design-review.md",
                "--coverage", "passed",
                "--adversarial", "passed",
                "--blockers", "none",
                "--reviewer", "main",
            ],
            cwd=root,
            check=True,
        )
        record_evidence(root, state_path, "design", "superpowers-brainstorming", "docs/superpowers/specs/2026-06-08-demo-design.md")
        record_evidence(root, state_path, "design", "openspec-delegation", "proposal.md,tasks.md,specs")
        record_evidence(root, state_path, "design", "user-confirmation", "design.md")
        (change_dir / ".sppl" / "design-snapshot.yaml").write_text(
            "schema_version: 1\n"
            "kind: sppl-design-snapshot\n"
            "change: demo\n"
            "generated_at: '2026-06-09T00:00:00Z'\n"
            "interface_contracts:\n"
            "  - name: demo-api\n"
            "    summary: Expose demo capability\n"
            "side_effects:\n"
            "  - description: Updates demo behavior\n"
            "risk_tags:\n"
            "  - compatibility\n"
            "boundaries:\n"
            "  in_scope:\n"
            "    - demo feature\n"
            "  out_of_scope: []\n"
            "  non_goals: []\n"
            "configuration:\n"
            "  status: confirmed\n"
            "e2e:\n"
            "  required: false\n"
            "  level: none\n"
            "  command: null\n"
            "  reason: No task-level e2e needed for smoke test\n"
            "  coverage:\n"
            "    scenario: no externally observable task-level workflow\n"
            "    user_paths: []\n"
            "  environment:\n"
            "    services: []\n"
            "    fixtures: []\n"
            "    data: []\n"
            "    credentials: []\n"
            "  execution_standard:\n"
            "    trigger: build phase before verify\n"
            "    pass_criteria:\n"
            "      - pytest command covers the smoke task contract\n"
            "    evidence:\n"
            "      - verification.e2e.reason\n"
            "rollback:\n"
            "  strategy: revert commit\n"
            "capabilities:\n"
            "  - name: demo\n"
            "layered_inquiry:\n"
            "  levels: [L0, L1, L2, L3, L4, L5]\n"
            "architecture:\n"
            "  review_status: reviewed\n"
            "  existing_patterns_reviewed:\n"
            "    - internal/demo\n"
            "  reuse_decisions:\n"
            "    - capability: demo\n"
            "      reuse: internal/demo\n"
            "  new_abstractions: []\n",
            encoding="utf-8",
        )
        state_set(root, state_path, "artifacts.design_snapshot", "openspec/changes/demo/.sppl/design-snapshot.yaml")
        run_sppl(["handoff", "--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)
        run_sppl(["state", "advance", "--state", str(state_path), "--to", "prepare"], cwd=root, check=True)

        (change_dir / "prepare.md").write_text("# Prepare\n", encoding="utf-8")
        (change_dir / "verification-guide.md").write_text("# Verification\n", encoding="utf-8")
        write_task_gates(change_dir, "implement demo", with_result=False, with_pattern=True)
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        state_set(root, state_path, "artifacts.prepare", "openspec/changes/demo/prepare.md")
        state_set(root, state_path, "artifacts.verification_guide", "openspec/changes/demo/verification-guide.md")
        state_set(root, state_path, "execution.isolation", "branch")
        state_set(root, state_path, "execution.build_mode", "executing-plans")
        state_set(root, state_path, "execution.tdd_policy", "strict")
        state_set(root, state_path, "change.base_ref", "base-sha")
        state_set(root, state_path, "environment.baseline_status", "pass")
        (root / "openspec" / "project-gates.yaml").write_text(
            "application_assembly:\n  required: false\n",
            encoding="utf-8",
        )
        record_evidence(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_evidence(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_sppl(["state", "advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: implement demo\n", encoding="utf-8")
        commit_fixture(root)
        write_task_gates(
            change_dir,
            "implement demo",
            with_result=True,
            with_pattern=True,
            verified=True,
            root=root,
        )
        record_evidence(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        record_command(root, state_path, "build", "pytest", 0)
        run_sppl(["state", "advance", "--state", str(state_path), "--to", "verify"], cwd=root, check=True)

        write_verify_reports(root, change_dir, state_path)
        record_verify_evidence(root, state_path)
        run_sppl(["verify-exit", "--state", str(state_path)], cwd=root, check=True)
        archived_state = prepare_archive_and_close(root, change_dir, state_path, "full")
        run_sppl(["archive", "--state", str(archived_state)], cwd=root, check=True)
        run_sppl(["archive", "--state", str(state_path)], cwd=root, check=True)


def test_hotfix_workflow_e2e() -> None:
    run_light_workflow_e2e("hotfix")


def test_tweak_workflow_e2e() -> None:
    run_light_workflow_e2e("tweak")


def run_light_workflow_e2e(workflow: str) -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_sppl(
            ["state", "init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", workflow],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        (change_dir / "proposal.md").write_text("# Proposal\n", encoding="utf-8")
        (change_dir / "tasks.md").write_text("- [x] T1: apply change\n", encoding="utf-8")
        commit_fixture(root)
        write_task_gates(
            change_dir,
            "apply change",
            with_result=True,
            verified=True,
            root=root,
        )

        record_evidence(root, state_path, "open", "openspec-delegation", "proposal.md,tasks.md")
        if workflow == "hotfix":
            record_evidence(root, state_path, "open", "bug-reproduction", "proposal.md")
        else:
            record_evidence(root, state_path, "open", "no-behavior-change-intent", "proposal.md")
        run_sppl(["state", "set", "--state", str(state_path), "change.base_ref", "HEAD"], cwd=root, check=True)
        run_sppl(["state", "advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        record_command(root, state_path, "build", "pytest", 0)
        if workflow == "hotfix":
            record_evidence(root, state_path, "build", "root-cause-eliminated", "verification-report.md")
        run_sppl(["state", "advance", "--state", str(state_path), "--to", "verify"], cwd=root, check=True)

        write_verify_reports(root, change_dir, state_path)
        record_verify_evidence(root, state_path)
        if workflow == "tweak":
            record_evidence(root, state_path, "verify", "no-behavior-change-confirmed", "verification-report.md")
        run_sppl(["verify-exit", "--state", str(state_path)], cwd=root, check=True)
        prepare_archive_and_close(root, change_dir, state_path, workflow)


def main() -> int:
    test_full_workflow_e2e()
    test_hotfix_workflow_e2e()
    test_tweak_workflow_e2e()
    print("SPPL workflow E2E smoke tests OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
