#!/usr/bin/env python3
"""P1 enforcement tests for sppl_state.py."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
STATE = ROOT / "skills" / "sppl" / "scripts" / "sppl_state.py"
DOCTOR = ROOT / "skills" / "sppl" / "scripts" / "sppl_doctor.py"
HANDOFF = ROOT / "skills" / "sppl" / "scripts" / "sppl_handoff.py"
AUDIT = ROOT / "skills" / "sppl" / "scripts" / "sppl_audit.py"
SCORE = ROOT / "skills" / "sppl" / "scripts" / "sppl_score.py"
GUARD = ROOT / "skills" / "sppl" / "scripts" / "sppl_guard.py"
ARCHIVE = ROOT / "skills" / "sppl" / "scripts" / "sppl_archive.py"
SUMMARY = ROOT / "skills" / "sppl" / "scripts" / "sppl_summary.py"
VERIFY_EXIT = ROOT / "skills" / "sppl" / "scripts" / "sppl_verify_exit.py"
REVIEW = ROOT / "skills" / "sppl" / "scripts" / "sppl_review.py"
CODEBASE = ROOT / "skills" / "sppl" / "scripts" / "sppl_codebase.py"
STATUS = ROOT / "skills" / "sppl" / "scripts" / "sppl_status.py"
CHECKPOINT_SCHEMA = ROOT / "skills" / "sppl" / "schemas" / "build-checkpoint-yaml.schema.json"


def run_cmd(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(STATE), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"command failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_doctor(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(DOCTOR), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"doctor failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_guard(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(GUARD), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"guard failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_audit(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(AUDIT), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"audit failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_handoff(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(HANDOFF), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"handoff failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_score(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(SCORE), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"score failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_verify_exit(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(VERIFY_EXIT), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"verify-exit failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_review(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(REVIEW), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"review failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_summary(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(SUMMARY), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"summary failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_archive(
    args: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(ARCHIVE), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"archive failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_git(args: list[str], cwd: Path, check: bool = False) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"git failed: {args}\nstdout={result.stdout}\nstderr={result.stderr}")
    return result


def run_codebase(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CODEBASE), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def run_status(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(STATUS), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def read_trace(change_dir: Path) -> list[dict[str, object]]:
    lines = (change_dir / ".sppl" / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def record_delegation(
    root: Path,
    state_path: Path,
    phase: str,
    kind: str,
    artifact: str,
    *,
    actor: str = "main",
) -> None:
    run_cmd(
        [
            "trace",
            "--state", str(state_path),
            "--phase", phase,
            "--event", "evidence_added",
            "--actor", actor,
            "--data", f"type={kind}",
            "--data", f"artifact={artifact}",
        ],
        cwd=root,
        check=True,
    )


def _minimal_verify_report_text(name: str) -> str:
    if name == "verification-report.md":
        return (
            "## Testing Summary\n\n"
            "| task_id | expected verification | trace evidence | status |\n"
            "|---|---|---|---|\n\n"
            "## Verify Decision\n\n"
            "| item | priority | severity | decision | reason |\n"
            "|---|---|---|---|---|\n"
        )
    return (
        "| priority | severity | area | finding | evidence | required_action |\n"
        "|---|---|---|---|---|---|\n"
    )


def _write_minimal_verify_reports(change_dir: Path) -> None:
    for report in ("verification-report.md", "review-report.md", "maintainability-report.md"):
        (change_dir / report).write_text(_minimal_verify_report_text(report), encoding="utf-8")


VERIFY_SUBAGENT_EVIDENCE = {
    "spec-conformance": ("subagent:openspec-conformance-checker", ".sppl/subagents/openspec-conformance-checker.md"),
    "test-audit": ("subagent:test-auditor", ".sppl/subagents/test-auditor.md"),
    "correctness-review": ("subagent:correctness-reviewer", ".sppl/subagents/correctness-reviewer.md"),
    "maintainability-review": ("subagent:maintainability-reviewer", ".sppl/subagents/maintainability-reviewer.md"),
}


def _write_minimal_subagent_reports(change_dir: Path) -> None:
    out_dir = change_dir / ".sppl" / "subagents"
    out_dir.mkdir(parents=True, exist_ok=True)
    body = (
        "| priority | severity | area | finding | evidence | required_action |\n"
        "|---|---|---|---|---|---|\n"
        "| P3 | NIT | fixture | no blocking finding | fixture | none |\n"
    )
    for _, artifact in VERIFY_SUBAGENT_EVIDENCE.values():
        (change_dir / artifact).write_text(body, encoding="utf-8")


def closed_layered_clarifications() -> str:
    return (
        "# Clarifications\n\n"
        "## Items\n\n"
        "- [resolved] L0.Q1: Requirement restatement is confirmed.\n"
        "- [resolved] L1.Q1: Call chain and ownership are confirmed.\n"
        "- [resolved] L2.Q1: Technical path is selected.\n"
        "- [resolved] L3.Q1: Scope boundaries are confirmed.\n"
        "- [resolved] L4.Q1: Plan direction is confirmed.\n"
        "- [resolved] L4.E2E: e2e=none; env=none; standard=unit/integration checks.\n"
        "- [resolved] L5.Q1: Task split direction is confirmed.\n"
    )


def _attach_pattern_contract(change_dir: Path, task_gates_path: Path | None = None) -> None:
    task_gates_path = task_gates_path or change_dir / ".sppl" / "task-gates.yaml"
    data = yaml.safe_load(task_gates_path.read_text(encoding="utf-8")) or {}
    tasks = data.get("tasks") or []
    assignments = []
    for index, task in enumerate(tasks, 1):
        task_id = str(task["id"])
        assignment_id = f"PM-{index:03d}"
        task["pattern_refs"] = [assignment_id]
        task.pop("pattern_not_applicable_reason", None)
        assignments.append(
            {
                "id": assignment_id,
                "task_ids": [task_id],
                "target": f"src/{task_id.lower()}.py",
                "role": "service",
                "data_flow": "request-response",
                "analog": "src/existing.py",
                "symbols": ["ExistingService"],
                "status": "reuse",
            }
        )
    pattern_dir = change_dir / ".sppl"
    pattern_dir.mkdir(parents=True, exist_ok=True)
    pattern_path = pattern_dir / "patterns.md"
    frontmatter = {
        "schema_version": 1,
        "required": True,
        "reason": "architecture.review_status=reviewed",
        "assignments": assignments,
    }
    pattern_path.write_text(
        "---\n"
        + yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=False)
        + "---\n\n# Pattern Map\n",
        encoding="utf-8",
    )
    root = change_dir.parents[2]
    data["pattern_map"] = {
        "path": pattern_path.relative_to(root).as_posix(),
        "sha256": hashlib.sha256(pattern_path.read_bytes()).hexdigest(),
        "required": True,
    }
    task_gates_path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )


def _write_codebase_map(root: Path, mapped_commit: str) -> Path:
    map_dir = root / ".sppl" / "codebase"
    map_dir.mkdir(parents=True, exist_ok=True)
    for name in (
        "STACK.md",
        "INTEGRATIONS.md",
        "ARCHITECTURE.md",
        "STRUCTURE.md",
        "CONVENTIONS.md",
        "TESTING.md",
        "CONCERNS.md",
    ):
        (map_dir / name).write_text(f"# {name}\n", encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "mapper_version": "0.2.0",
        "mapped_commit": mapped_commit,
        "generated_at": "2026-06-12T00:00:00Z",
        "generated_from_dirty_worktree": False,
        "tracked_inputs": {
            "dependency_manifests": ["package.json"],
            "module_descriptors": [],
            "build_configs": [],
            "entrypoints": [],
            "test_configs": [],
            "integration_configs": [],
        },
        "discovery_patterns": ["package.json", "**/package.json"],
        "topology_hash": None,
        "documents": {
            "STACK.md": "tech",
            "INTEGRATIONS.md": "tech",
            "ARCHITECTURE.md": "arch",
            "STRUCTURE.md": "arch",
            "CONVENTIONS.md": "quality",
            "TESTING.md": "quality",
            "CONCERNS.md": "concerns",
        },
    }
    (map_dir / "MANIFEST.yaml").write_text(
        yaml.safe_dump(manifest, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )
    return map_dir


def test_codebase_status_distinguishes_reuse_code_drift_and_structural_drift() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
        (root / "package.json").write_text('{"name":"demo"}\n', encoding="utf-8")
        (root / "src").mkdir()
        (root / "src" / "demo.py").write_text("VALUE = 1\n", encoding="utf-8")
        run_git(["add", "."], cwd=root, check=True)
        run_git(["commit", "-m", "baseline"], cwd=root, check=True)
        head = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()
        missing = run_codebase(["status", "--root", str(root), "--json"], cwd=root)
        assert missing.returncode == 1, missing.stdout + missing.stderr
        assert json.loads(missing.stdout)["status"] == "missing"
        _write_codebase_map(root, head)

        reused = run_codebase(["status", "--root", str(root), "--json"], cwd=root)
        assert reused.returncode == 0, reused.stdout + reused.stderr
        assert json.loads(reused.stdout)["status"] == "reuse"

        (root / "src" / "demo.py").write_text("VALUE = 2\n", encoding="utf-8")
        code_drift = run_codebase(["status", "--root", str(root), "--json"], cwd=root)
        assert code_drift.returncode == 0, code_drift.stdout + code_drift.stderr
        assert json.loads(code_drift.stdout)["status"] == "reuse-with-code-drift"

        (root / "package.json").write_text('{"name":"demo","private":true}\n', encoding="utf-8")
        stale = run_codebase(["status", "--root", str(root), "--json"], cwd=root)
        assert stale.returncode == 1, stale.stdout + stale.stderr
        payload = json.loads(stale.stdout)
        assert payload["status"] == "stale" and "package.json" in payload["files"]

        run_git(["add", "package.json"], cwd=root, check=True)
        run_git(["commit", "-m", "change dependency manifest"], cwd=root, check=True)
        committed_stale = run_codebase(["status", "--root", str(root), "--json"], cwd=root)
        assert committed_stale.returncode == 1, committed_stale.stdout + committed_stale.stderr
        committed_payload = json.loads(committed_stale.stdout)
        assert committed_payload["status"] == "stale" and "package.json" in committed_payload["files"]


def test_codebase_status_rejects_sensitive_map_content() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
        (root / "package.json").write_text('{"name":"demo"}\n', encoding="utf-8")
        run_git(["add", "."], cwd=root, check=True)
        run_git(["commit", "-m", "baseline"], cwd=root, check=True)
        head = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()
        map_dir = _write_codebase_map(root, head)
        (map_dir / "INTEGRATIONS.md").write_text("api_key = supersecretvalue\n", encoding="utf-8")

        result = run_codebase(["status", "--root", str(root), "--json"], cwd=root)
        assert result.returncode == 2, result.stdout + result.stderr
        payload = json.loads(result.stdout)
        assert payload["status"] == "error"
        assert any("sensitive values" in reason for reason in payload["reasons"])


def test_pattern_map_accepts_architecture_not_applicable_stub() -> None:
    scripts_dir = ROOT / "skills" / "sppl" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    try:
        from _patterns import pattern_map_errors, pattern_sha256

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            change_dir = root / "openspec" / "changes" / "demo"
            pattern_dir = change_dir / ".sppl"
            pattern_dir.mkdir(parents=True)
            state_path = change_dir / ".sppl" / "state.yaml"
            state_path.write_text("workflow: full\n", encoding="utf-8")
            (change_dir / ".sppl" / "design-snapshot.yaml").write_text(
                "architecture:\n"
                "  review_status: not-applicable\n"
                "  reason: No implementation pattern surface\n",
                encoding="utf-8",
            )
            pattern_path = pattern_dir / "patterns.md"
            pattern_path.write_text(
                "---\n"
                "schema_version: 1\n"
                "required: false\n"
                "reason: No implementation pattern surface\n"
                "assignments: []\n"
                "---\n\n# Pattern Map\n",
                encoding="utf-8",
            )
            (change_dir / ".sppl" / "task-gates.yaml").write_text(
                "pattern_map:\n"
                "  path: openspec/changes/demo/.sppl/patterns.md\n"
                f"  sha256: {pattern_sha256(pattern_path)}\n"
                "  required: false\n"
                "tasks:\n"
                "  - id: T1\n"
                "    description: documentation-only task\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: docs/example.md\n"
                "    completion_rule: all_evidence_present\n",
                encoding="utf-8",
            )
            state = {
                "workflow": "full",
                "artifacts": {
                    "design_snapshot": "openspec/changes/demo/.sppl/design-snapshot.yaml",
                    "task_gates": "openspec/changes/demo/.sppl/task-gates.yaml",
                },
            }
            assert pattern_map_errors(state_path, state) == []
    finally:
        sys.path.pop(0)


def test_init_declares_baseline_snapshot_artifact() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )

        state_text = (change_dir / ".sppl" / "state.yaml").read_text(encoding="utf-8")

        assert "baseline_snapshot: openspec/changes/demo/.sppl/baseline-snapshot.yaml" in state_text


def test_init_existing_state_reports_recovery_instead_of_force_or_delete() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )

        result = run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
        )

        combined = result.stdout + result.stderr
        assert result.returncode != 0
        assert "SPPL state already exists" in combined
        assert "--force" in combined
        assert "Do not delete" in combined
        assert "state get" in combined
        assert "guard" in combined


def test_doctor_writes_generic_baseline_snapshot_and_updates_state() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        snapshot = change_dir / ".sppl" / "baseline-snapshot.yaml"
        state_path = change_dir / ".sppl" / "state.yaml"

        result = run_doctor(
            ["--state", str(state_path), "--snapshot", "--out", str(snapshot), "--update-state"],
            cwd=root,
        )

        assert result.returncode == 0, result.stdout + result.stderr
        snapshot_text = snapshot.read_text(encoding="utf-8")
        assert "kind: baseline-snapshot" in snapshot_text
        assert "status: pass" in snapshot_text
        assert "checks:" in snapshot_text
        state_text = state_path.read_text(encoding="utf-8")
        assert "baseline_snapshot: openspec/changes/demo/.sppl/baseline-snapshot.yaml" in state_text
        assert "baseline_status: pass" in state_text


def test_set_phase_blocks_missing_required_artifacts() -> None:

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )

        result = run_cmd(
            ["set-phase", "--state", str(change_dir / ".sppl" / "state.yaml"), "--to", "design"],
            cwd=root,
        )

        assert result.returncode != 0, "set-phase should fail when proposal.md is missing"
        combined = result.stdout + result.stderr
        assert "Missing requirements before exiting open" in combined
        assert "artifacts.proposal" in combined


def test_open_exit_requires_openspec_delegation_evidence() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        (change_dir / "proposal.md").write_text("# Proposal\n", encoding="utf-8")

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "design"], cwd=root)
        assert blocked.returncode != 0, "open->design should block when OPSX/OpenSpec delegation is not recorded"
        combined = blocked.stdout + blocked.stderr
        assert "openspec-delegation" in combined, combined

        record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md")
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "design"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_light_workflows_require_open_task_gates_and_intent_evidence() -> None:
    """Hotfix/tweak skip design+prepare, so open must create the light build contract."""
    for workflow, missing_evidence, evidence_type in (
        ("hotfix", "bug-reproduction", "bug-reproduction"),
        ("tweak", "no-behavior-change-intent", "no-behavior-change-intent"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            change_dir = root / "openspec" / "changes" / workflow
            run_cmd(
                ["init", "--change-dir", str(change_dir), "--change-name", workflow, "--workflow", workflow],
                cwd=root,
                check=True,
            )
            state_path = change_dir / ".sppl" / "state.yaml"
            (change_dir / "proposal.md").write_text("# Proposal\n", encoding="utf-8")
            record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md")

            blocked = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
            assert blocked.returncode != 0, f"{workflow} open->build should block without light artifacts"
            combined = blocked.stdout + blocked.stderr
            assert "artifacts.tasks" in combined and "artifacts.task_gates" in combined, combined
            assert "change.base_ref" in combined, combined
            assert missing_evidence in combined, combined

            (change_dir / "tasks.md").write_text("- [x] T1: light task\n", encoding="utf-8")
            (change_dir / ".sppl" / "task-gates.yaml").write_text(
                "tasks:\n"
                "  - id: T1\n"
                "    description: light task\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: observed\n"
                "        command: pytest\n"
                "        exit_code: 0\n",
                encoding="utf-8",
            )
            record_delegation(root, state_path, "open", evidence_type, "proposal.md")
            run_cmd(["set", "--state", str(state_path), "change.base_ref", "HEAD"], cwd=root, check=True)

            ok = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
            assert ok.returncode == 0, ok.stdout + ok.stderr


def test_set_phase_force_with_reason_records_escape_hatch() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"

        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )

        result = run_cmd(
            [
                "set-phase",
                "--state",
                str(change_dir / ".sppl" / "state.yaml"),
                "--to",
                "design",
                "--force-with-reason",
                "manual recovery after imported proposal",
                "--user-confirmed",
            ],
            cwd=root,
        )

        assert result.returncode == 0, result.stderr
        events = read_trace(change_dir)
        assert any(
            event.get("event") == "evidence_added"
            and event.get("type") == "force-with-reason"
                and str(event.get("artifact", "")).endswith("/.sppl/state.yaml")
            and "manual recovery" in str(event.get("reason"))
            for event in events
        ), events
        assert events[-1]["event"] == "phase_enter" and events[-1]["phase"] == "design"


def test_state_set_blocks_e2e_contract_outside_design() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        run_cmd(["set-phase", "--state", str(state_path), "--to", "design", "--force-with-reason", "test", "--user-confirmed"], cwd=root, check=True)
        run_cmd(["set-phase", "--state", str(state_path), "--to", "prepare", "--force-with-reason", "test", "--user-confirmed"], cwd=root, check=True)
        run_cmd(["set-phase", "--state", str(state_path), "--to", "build", "--force-with-reason", "test", "--user-confirmed"], cwd=root, check=True)

        blocked = run_cmd(
            ["set", "--state", str(state_path), "verification.e2e.required", "false"],
            cwd=root,
        )
        assert blocked.returncode != 0, blocked.stderr
        assert "outside design phase" in blocked.stderr.lower(), blocked.stderr


def test_guard_reports_design_contract_drift_after_raw_e2e_edit() -> None:
    """Raw .sppl.yaml edits after design must not silently downgrade e2e."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_prepare(root, e2e_required="true")
        state_text = state_path.read_text(encoding="utf-8")
        edited = state_text.replace("required: 'true'", "required: 'false'", 1)
        assert edited != state_text, state_text
        state_path.write_text(edited, encoding="utf-8")

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, guarded.stdout
        assert "design_contract_drift:" in guarded.stdout, guarded.stdout
        assert "e2e.required" in guarded.stdout, guarded.stdout


def test_force_with_reason_requires_user_confirmed() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(
            [
                "set-phase",
                "--state",
                str(change_dir / ".sppl" / "state.yaml"),
                "--to",
                "design",
                "--force-with-reason",
                "agent self-bypass attempt",
            ],
            cwd=root,
        )
        assert blocked.returncode != 0, "force without --user-confirmed should be rejected"
        assert "user-confirmed" in blocked.stderr.lower(), blocked.stderr


def test_advance_is_checked_set_phase_alias() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        (change_dir / "proposal.md").write_text("# Why\n\nDemo\n", encoding="utf-8")
        record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md")

        result = run_cmd(
            ["advance", "--state", str(state_path), "--to", "design"],
            cwd=root,
        )

        assert result.returncode == 0, result.stderr
        events = read_trace(change_dir)
        assert events[-1]["event"] == "phase_enter" and events[-1]["phase"] == "design"


def _bootstrap_to_design(root: Path, change_dir: Path) -> Path:
    """Init a full-workflow change and advance to design with a draft proposal."""
    run_cmd(
        ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
        cwd=root,
        check=True,
    )
    state_path = change_dir / ".sppl" / "state.yaml"
    (change_dir / "proposal.md").write_text("# Why\n\nDemo\n", encoding="utf-8")
    record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md")
    run_cmd(
        ["advance", "--state", str(state_path), "--to", "design"],
        cwd=root,
        check=True,
    )
    return state_path


def _populate_design_artifacts(change_dir: Path, state_path: Path, root: Path) -> None:
    """Create the artifact files design->prepare expects."""
    (change_dir / "tasks.md").write_text("- [ ] T1: do thing\n", encoding="utf-8")
    (change_dir / "clarifications.md").write_text(
        closed_layered_clarifications(),
        encoding="utf-8",
    )
    design_doc = root / "docs" / "superpowers" / "specs" / "2026-05-27-demo-design.md"
    design_doc.parent.mkdir(parents=True, exist_ok=True)
    design_doc.write_text("# Design\n", encoding="utf-8")
    run_cmd(
        ["set", "--state", str(state_path), "artifacts.design_doc", str(design_doc.as_posix())],
        cwd=root,
        check=True,
    )


def _record_design_confirmation(root: Path, state_path: Path) -> None:
    record_delegation(root, state_path, "design", "superpowers-brainstorming", "design-doc")
    record_delegation(root, state_path, "design", "openspec-delegation", "proposal.md,tasks.md,specs")
    run_cmd(
        [
            "trace",
            "--state", str(state_path),
            "--phase", "design",
            "--event", "evidence_added",
            "--data", "type=user-confirmation",
            "--data", "artifact=design.md",
        ],
        cwd=root,
        check=True,
    )


def _record_design_contracts(root: Path, state_path: Path, e2e_required: str = "false") -> None:
    run_cmd(["set", "--state", str(state_path), "configuration.status", "confirmed"], cwd=root, check=True)
    run_cmd(["set", "--state", str(state_path), "verification.e2e.required", e2e_required], cwd=root, check=True)
    if e2e_required == "true":
        run_cmd(["set", "--state", str(state_path), "verification.e2e.command", "python -m pytest e2e"], cwd=root, check=True)
    else:
        run_cmd(["set", "--state", str(state_path), "verification.e2e.reason", "No task-level e2e required"], cwd=root, check=True)


def _record_verify_evidence(root: Path, state_path: Path) -> None:
    _write_minimal_subagent_reports(state_path.parent.parent)
    record_delegation(root, state_path, "verify", "openspec-validate-pass", "openspec-validate.json")
    for kind in ("correctness", "maintainability"):
        run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "verify",
                "--event", "review_loop",
                "--data", f"kind={kind}",
            ],
            cwd=root,
            check=True,
        )
    for evidence_type, (actor, artifact) in VERIFY_SUBAGENT_EVIDENCE.items():
        record_delegation(root, state_path, "verify", evidence_type, artifact, actor=actor)


def _complete_verify_to_archive(root: Path, state_path: Path) -> None:
    _materialize_verified_test_evidence(root, state_path)
    run_verify_exit(["--state", str(state_path)], cwd=root, check=True)


def _materialize_verified_test_evidence(root: Path, state_path: Path) -> None:
    """Bind passing test contracts to a real report and the current fixture commit."""
    head = run_git(["rev-parse", "HEAD"], cwd=root)
    if head.returncode != 0:
        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
    run_git(["add", "."], cwd=root, check=True)
    run_git(["commit", "-m", "verified fixture state", "--allow-empty"], cwd=root, check=True)
    head_ref = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()

    change_dir = state_path.parent.parent
    report = change_dir / ".sppl" / "test-results.json"
    report.write_text(
        '{"summary":{"total":1,"passed":1,"failed":0,"skipped":0}}\n',
        encoding="utf-8",
    )
    report_ref = report.resolve().relative_to(root.resolve()).as_posix()
    report_sha = hashlib.sha256(report.read_bytes()).hexdigest()

    state = yaml.safe_load(state_path.read_text(encoding="utf-8"))
    task_gates_value = state["artifacts"]["task_gates"]
    task_gates_path = Path(str(task_gates_value))
    if not task_gates_path.is_absolute():
        task_gates_path = root / task_gates_path
    data = yaml.safe_load(task_gates_path.read_text(encoding="utf-8"))
    tasks = {
        str(item["id"]): item
        for item in data.get("tasks", [])
        if isinstance(item, dict) and item.get("id")
    }
    test_types = {"test", "e2e_test", "integration_test"}
    for result in data.get("task_results", []):
        if not isinstance(result, dict) or result.get("status") != "pass":
            continue
        task = tasks.get(str(result.get("id")))
        requirements = task.get("required_evidence", []) if task else []
        evidence = result.setdefault("evidence", [])
        for requirement in requirements:
            if not isinstance(requirement, dict) or requirement.get("type") not in test_types:
                continue
            evidence_type = str(requirement["type"])
            command = str(requirement.get("command") or "")
            evidence[:] = [
                item
                for item in evidence
                if not (
                    isinstance(item, dict)
                    and item.get("type") == evidence_type
                    and (not command or item.get("command") == command)
                )
            ]
            evidence.append(
                {
                    "type": evidence_type,
                    "level": "verified",
                    "command": command,
                    "format": "pytest-json",
                    "output_ref": report_ref,
                    "sha256": report_sha,
                    "exit_code": 0,
                    "head_ref": head_ref,
                    "collected_at": datetime.now(timezone.utc).isoformat(),
                }
            )
    task_gates_path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=False),
        encoding="utf-8",
    )


def _record_root_cause_eliminated(root: Path, state_path: Path) -> None:
    record_delegation(root, state_path, "build", "root-cause-eliminated", "verification-report.md")


def _record_no_behavior_change_confirmed(root: Path, state_path: Path) -> None:
    record_delegation(root, state_path, "verify", "no-behavior-change-confirmed", "verification-report.md")


def _write_design_snapshot(
    change_dir: Path,
    state_path: Path,
    root: Path,
    *,
    e2e_required: bool = False,
    architecture_yaml: str | None = None,
) -> None:
    e2e_block = (
        "  required: true\n"
        "  level: critical-path\n"
        "  command: python -m pytest e2e\n"
        "  reason: null\n"
        "  coverage:\n"
        "    scenario: demo critical user path\n"
        "    user_paths:\n"
        "      - demo happy path\n"
        "  environment:\n"
        "    services:\n"
        "      - local app server\n"
        "    fixtures:\n"
        "      - demo fixture\n"
        "    data:\n"
        "      - demo seed data\n"
        "    credentials: []\n"
        "  execution_standard:\n"
        "    trigger: build phase before verify\n"
        "    pass_criteria:\n"
        "      - command exits 0\n"
        "      - assertions cover the demo happy path\n"
        "    evidence:\n"
        "      - command_run for python -m pytest e2e\n"
        "      - task_results.evidence type=e2e_test\n"
        if e2e_required
        else "  required: false\n"
        "  level: none\n"
        "  command: null\n"
        "  reason: No task-level e2e required\n"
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
        "      - unit/integration/static checks satisfy the task contract\n"
        "    evidence:\n"
        "      - verification.e2e.reason\n"
    )
    default_architecture = (
        "architecture:\n"
        "  review_status: reviewed\n"
        "  existing_patterns_reviewed:\n"
        "    - internal/demo\n"
        "  reuse_decisions:\n"
        "    - capability: demo feature\n"
        "      reuse: internal/demo\n"
        "  new_abstractions: []\n"
    )
    snapshot_text = (
        "schema_version: 1\n"
        "kind: sppl-design-snapshot\n"
        "change: demo\n"
        "generated_at: '2026-06-09T00:00:00Z'\n"
        "interface_contracts:\n"
        "  - name: demo-api\n"
        "    summary: Expose the demo capability\n"
        "    inputs: []\n"
        "    outputs: []\n"
        "side_effects:\n"
        "  - description: Updates demo behavior\n"
        "    scope: local\n"
        "risk_tags:\n"
        "  - compatibility\n"
        "boundaries:\n"
        "  in_scope:\n"
        "    - demo feature\n"
        "  out_of_scope:\n"
        "    - unrelated modules\n"
        "  non_goals: []\n"
        "configuration:\n"
        "  status: confirmed\n"
        "  notes: null\n"
        "e2e:\n"
        f"{e2e_block}"
        "rollback:\n"
        "  strategy: revert commit\n"
        "  steps:\n"
        "    - git revert <commit>\n"
        "capabilities:\n"
        "  - name: demo\n"
        "    spec_path: null\n"
        "layered_inquiry:\n"
        "  levels: [L0, L1, L2, L3, L4, L5]\n"
        f"{architecture_yaml or default_architecture}"
    )
    (change_dir / ".sppl" / "design-snapshot.yaml").write_text(snapshot_text, encoding="utf-8")
    run_cmd(
        ["set", "--state", str(state_path), "artifacts.design_snapshot", "openspec/changes/demo/.sppl/design-snapshot.yaml"],
        cwd=root,
        check=True,
    )


def _finalize_design_lock(root: Path, state_path: Path, *, e2e_required: bool = False) -> None:
    _write_design_snapshot(state_path.parent.parent, state_path, root, e2e_required=e2e_required)
    run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)


def _record_design_review(
    root: Path,
    change_dir: Path,
    state_path: Path,
    coverage: str = "passed",
    adversarial: str = "passed",
    blockers: str = "none",
) -> None:
    (change_dir / "design-review.md").write_text(
        "# Design Review\n\n## Coverage\n\npassed\n\n## Adversarial\n\npassed\n\n## Blockers\n\nnone\n",
        encoding="utf-8",
    )
    run_cmd(
        [
            "review-design",
            "--state", str(state_path),
            "--artifact", (change_dir / "design-review.md").as_posix(),
            "--coverage", coverage,
            "--adversarial", adversarial,
            "--blockers", blockers,
            "--reviewer", "main",
        ],
        cwd=root,
        check=True,
    )


def test_design_to_prepare_requires_user_confirmation_evidence() -> None:
    """Rule A: design->prepare must have an evidence_added user-confirmation event."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)

        # No user-confirmation evidence yet => must block.
        blocked = run_cmd(
            ["advance", "--state", str(state_path), "--to", "prepare"],
            cwd=root,
        )
        assert blocked.returncode != 0, "design->prepare should block without user-confirmation evidence"
        combined = blocked.stdout + blocked.stderr
        assert "user-confirmation" in combined, combined

        # Record the evidence the design subskill is documented to emit.
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)
        _finalize_design_lock(root, state_path)

        ok = run_cmd(
            ["advance", "--state", str(state_path), "--to", "prepare"],
            cwd=root,
        )
        assert ok.returncode == 0, ok.stderr


def test_design_to_prepare_requires_config_and_e2e_clarification_contracts() -> None:
    """Design must clarify config ownership and whether this task has e2e before prepare."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_review(root, change_dir, state_path)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should block without config/e2e clarification contracts"
        combined = blocked.stdout + blocked.stderr
        assert "configuration.status" in combined and "verification.e2e.required" in combined, combined
        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, "guard should report the same config/e2e contracts as set-phase"
        assert "configuration.status" in guarded.stdout and "verification.e2e.required" in guarded.stdout, guarded.stdout

        _record_design_contracts(root, state_path)
        _finalize_design_lock(root, state_path)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_design_to_prepare_requires_design_review_gate() -> None:
    """Design review status is machine-gated, not inferred from markdown prose."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)

        (change_dir / "design-review.md").write_text("# Design Review\n", encoding="utf-8")
        implicit_pass = run_cmd([
            "review-design",
            "--state", str(state_path),
            "--artifact", (change_dir / "design-review.md").as_posix(),
        ], cwd=root)
        assert implicit_pass.returncode != 0, "review-design must not default to passed/none"

        missing = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert missing.returncode != 0, "design->prepare should block without machine review status"
        combined = missing.stdout + missing.stderr
        assert "design-coverage-review" in combined and "review.design.reviewer" in combined, combined
        guard_missing = run_guard(["--state", str(state_path)], cwd=root)
        assert guard_missing.returncode != 0, "guard should report missing design review status"
        assert "review.design.coverage" in guard_missing.stdout, guard_missing.stdout

        _record_design_review(root, change_dir, state_path, blockers="blocked")
        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should block when review blockers are not none"
        combined = blocked.stdout + blocked.stderr
        assert "review.design.blockers" in combined, combined
        guard_blocked = run_guard(["--state", str(state_path)], cwd=root)
        assert guard_blocked.returncode != 0, "guard should report design review blockers"
        assert "review.design.blockers" in guard_blocked.stdout, guard_blocked.stdout

        run_cmd(["set", "--state", str(state_path), "review.design.blockers", "none"], cwd=root, check=True)
        _finalize_design_lock(root, state_path)
        run_guard(["--state", str(state_path)], cwd=root, check=True)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_full_design_to_prepare_requires_closed_clarifications() -> None:

    """Rule B: full design->prepare requires a non-empty clarifications.md with no open items."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").unlink()

        missing = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert missing.returncode != 0, "design->prepare should block without clarifications.md"
        combined = missing.stdout + missing.stderr
        assert "clarifications" in combined, combined

        (change_dir / "clarifications.md").write_text("# Clarifications\n\n## Items\n\n", encoding="utf-8")
        empty = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert empty.returncode != 0, "design->prepare should block when the clarification list is empty"
        combined = empty.stdout + empty.stderr
        assert "at least one" in combined, combined

        (change_dir / "clarifications.md").write_text(
            "# Clarifications\n\n## Items\n\n- [open] Q1: Which behavior should win?\n",
            encoding="utf-8",
        )
        open_question = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert open_question.returncode != 0, "design->prepare should block when a clarification is open"
        combined = open_question.stdout + open_question.stderr
        assert "open" in combined and "Q1" in combined, combined

        (change_dir / "clarifications.md").write_text(
            closed_layered_clarifications(),
            encoding="utf-8",
        )
        _finalize_design_lock(root, state_path)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_full_design_to_prepare_requires_layered_inquiry_levels() -> None:
    """Full workflow must not pass design with unlayered closed clarification text."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").write_text(
            "# Clarifications\n\n"
            "## C1: S2S communication mode\n\n"
            "Use direct service-to-service calls.\n\n"
            "- [resolved] Q1: One generic question is closed.\n",
            encoding="utf-8",
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should require L0-L5 layered inquiry"
        combined = blocked.stdout + blocked.stderr
        assert "missing layered inquiry" in combined and "L0" in combined and "L5" in combined, combined


def test_full_design_to_prepare_accepts_layered_inquiry_in_order() -> None:
    """Layered inquiry items may be used when they progress from L0 to L5."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").write_text(

            "# Clarifications\n\n"
            "## Items\n\n"
            "- [resolved] L0.Q1: Requirement restatement is confirmed.\n"
            "- [resolved] L1.Q1: Call chain and upstream/downstream roles are confirmed.\n"
            "- [resolved] L2.Q1: Technical path is selected.\n"
            "- [resolved] L3.Q1: Scope boundaries are confirmed.\n"
            "- [resolved] L4.Q1: Plan preview is confirmed.\n"
            "- [resolved] L4.E2E: e2e=none; env=none; standard=unit/integration checks.\n"
            "- [resolved] L5.Q1: Todo granularity is confirmed.\n",
            encoding="utf-8",
        )

        _finalize_design_lock(root, state_path)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_design_to_prepare_requires_non_goals_in_openspec_proposal() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)
        (change_dir / "clarifications.md").write_text(
            "# Clarifications\n\n"
            "## Items\n\n"
            "- [resolved] L0.Q1: Requirement restatement is confirmed.\n"
            "- [resolved] L1.Q1: Call chain and ownership are confirmed.\n"
            "- [resolved] L2.Q1: Technical path is selected.\n"
            "- [non-goal] L3.NG1: Legacy data migration is out of scope.\n"
            "- [resolved] L4.Q1: Plan direction is confirmed.\n"
            "- [resolved] L4.E2E: e2e=none; env=none; standard=unit/integration checks.\n"
            "- [resolved] L5.Q1: Task split direction is confirmed.\n",
            encoding="utf-8",
        )
        _write_design_snapshot(change_dir, state_path, root)
        snapshot_path = change_dir / ".sppl" / "design-snapshot.yaml"
        snapshot = yaml.safe_load(snapshot_path.read_text(encoding="utf-8"))
        snapshot["boundaries"]["non_goals"] = ["[L3.NG1] Legacy data migration is out of scope."]
        snapshot_path.write_text(
            yaml.safe_dump(snapshot, sort_keys=False, allow_unicode=False),
            encoding="utf-8",
        )
        run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design should block when non-goals live outside OpenSpec proposal"
        combined = blocked.stdout + blocked.stderr
        assert "proposal.md missing a ## Non-Goals section" in combined, combined

        (change_dir / "proposal.md").write_text(
            "# Why\n\nDemo\n\n## Non-Goals\n\n"
            "- [L3.NG1] Legacy data migration is out of scope.\n",
            encoding="utf-8",
        )
        run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_status_reports_interrupted_build_and_requires_selection_for_multiple_changes() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        state = yaml.safe_load(state_path.read_text(encoding="utf-8"))
        state["phase"] = "build"
        state["gates"]["open"] = "passed"
        state["gates"]["design"] = "passed"
        state["gates"]["prepare"] = "passed"
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        (change_dir / "tasks.md").write_text(
            "- [x] T1: completed task\n"
            "- [ ] T2: interrupted task\n",
            encoding="utf-8",
        )
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: completed task\n"
            "    required_evidence:\n"
            "      - type: file\n"
            "        path: done.txt\n"
            "    completion_rule: all_evidence_present\n"
            "  - id: T2\n"
            "    description: interrupted task\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: file\n"
            "        level: observed\n"
            "        path: done.txt\n",
            encoding="utf-8",
        )
        run_cmd(
            [
                "checkpoint",
                "--state", str(state_path),
                "--task-id", "T2",
                "--status", "in-progress",
                "--note", "implementation started",
                "--file", "src/demo.py",
            ],
            cwd=root,
            check=True,
        )
        checkpoint_path = change_dir / ".sppl" / "build-checkpoint.yaml"
        run_cmd(
            ["validate", "--file", str(checkpoint_path), "--schema", str(CHECKPOINT_SCHEMA)],
            cwd=root,
            check=True,
        )

        result = run_status(["--root", str(root), "--json"], cwd=root)
        assert result.returncode == 0, result.stdout + result.stderr
        payload = json.loads(result.stdout)
        assert payload["phase"] == "build", payload
        assert payload["progress"]["completed"] == 1 and payload["progress"]["total"] == 2, payload
        assert payload["progress"]["first_incomplete"]["id"] == "T2", payload
        assert payload["checkpoint"]["task_id"] == "T2", payload
        assert payload["next_action"].startswith("resume task T2"), payload

        second = root / "openspec" / "changes" / "second"
        run_cmd(
            ["init", "--change-dir", str(second), "--change-name", "second", "--workflow", "tweak"],
            cwd=root,
            check=True,
        )
        selection = run_status(["--root", str(root), "--json"], cwd=root)
        assert selection.returncode == 1, selection.stdout + selection.stderr
        selection_payload = json.loads(selection.stdout)
        assert selection_payload["status"] == "selection-required", selection_payload
        assert len(selection_payload["changes"]) == 2, selection_payload


def test_status_discovers_legacy_root_state_layout() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], cwd=root, check=True)
        change_dir = root / "openspec" / "changes" / "legacy-demo"
        run_cmd(
            [
                "init",
                "--change-dir", str(change_dir),
                "--change-name", "legacy-demo",
                "--workflow", "full",
            ],
            cwd=root,
            check=True,
        )
        compact_state = change_dir / ".sppl" / "state.yaml"
        compact_trace = change_dir / ".sppl" / "trace.jsonl"
        legacy_state = change_dir / ".sppl.yaml"
        legacy_trace = change_dir / "trace.jsonl"
        state = yaml.safe_load(compact_state.read_text(encoding="utf-8"))
        state["artifacts"]["trace"] = legacy_trace.as_posix()
        legacy_state.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        compact_trace.replace(legacy_trace)
        compact_state.unlink()

        result = run_status(["--root", str(root), "--json"], cwd=root)
        assert result.returncode == 0, result.stdout + result.stderr
        payload = json.loads(result.stdout)
        assert payload["change"] == "legacy-demo"
        assert payload["state_path"] == "openspec/changes/legacy-demo/.sppl.yaml"


def test_full_design_to_prepare_requires_e2e_contract_clarification() -> None:
    """Brainstorming must close an explicit E2E Verification Contract item."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").write_text(
            "# Clarifications\n\n"
            "## Items\n\n"
            "- [resolved] L0.Q1: Requirement restatement is confirmed.\n"
            "- [resolved] L1.Q1: Call chain and upstream/downstream roles are confirmed.\n"
            "- [resolved] L2.Q1: Technical path is selected.\n"
            "- [resolved] L3.Q1: Scope boundaries are confirmed.\n"
            "- [resolved] L4.Q1: Plan preview is confirmed.\n"
            "- [resolved] L5.Q1: Todo granularity is confirmed.\n",
            encoding="utf-8",
        )

        _finalize_design_lock(root, state_path)
        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should require a closed E2E contract item"
        combined = blocked.stdout + blocked.stderr
        assert "E2E Verification Contract" in combined, combined


def test_full_design_to_prepare_rejects_end_to_end_mention_without_l4_e2e_item() -> None:
    """Mentioning end-to-end in another layer must not satisfy the E2E contract gate."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").write_text(
            "# Clarifications\n\n"
            "## Items\n\n"
            "- [resolved] L0.Q1: Requirement restatement is confirmed.\n"
            "- [resolved] L1.Q1: Call chain and upstream/downstream roles are confirmed.\n"
            "- [resolved] L2.Q1: Technical path is selected.\n"
            "- [resolved] L3.Q1: No end-to-end user workflow in scope.\n"
            "- [resolved] L4.Q1: Plan preview is confirmed.\n"
            "- [resolved] L5.Q1: Todo granularity is confirmed.\n",
            encoding="utf-8",
        )

        _finalize_design_lock(root, state_path)
        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should require L4.E2E, not incidental end-to-end text"
        combined = blocked.stdout + blocked.stderr
        assert "E2E Verification Contract" in combined, combined


def test_design_snapshot_blocks_e2e_level_required_mismatch() -> None:
    """design-snapshot e2e.level must agree with verification.e2e.required."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path, e2e_required="true")
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").write_text(closed_layered_clarifications(), encoding="utf-8")
        _write_design_snapshot(change_dir, state_path, root, e2e_required=False)
        run_cmd(
            ["set", "--state", str(state_path), "artifacts.design_snapshot", "openspec/changes/demo/.sppl/design-snapshot.yaml"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should block when e2e.level=none but required=true"
        combined = blocked.stdout + blocked.stderr
        assert "e2e.level=none requires verification.e2e.required=false" in combined, combined


def test_full_design_to_prepare_blocks_layered_inquiry_out_of_order() -> None:
    """Layered inquiry items must not ask lower layers after higher layers."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").write_text(

            "# Clarifications\n\n"
            "## Items\n\n"
            "- [resolved] L0.Q1: Requirement restatement is confirmed.\n"
            "- [resolved] L2.Q1: Technical path is selected.\n"
            "- [resolved] L1.Q1: Call chain is confirmed too late.\n",
            encoding="utf-8",
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should block out-of-order layered inquiry"
        combined = blocked.stdout + blocked.stderr
        assert "layered inquiry order" in combined and "L1" in combined and "L2" in combined, combined


def test_full_design_to_prepare_blocks_layered_inquiry_skipped_level() -> None:
    """Layered inquiry items must include every preceding layer up to the highest recorded layer."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        (change_dir / "clarifications.md").write_text(

            "# Clarifications\n\n"
            "## Items\n\n"
            "- [resolved] L0.Q1: Requirement restatement is confirmed.\n"
            "- [resolved] L2.Q1: Technical path is selected without L1.\n",
            encoding="utf-8",
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should block skipped layered inquiry levels"
        combined = blocked.stdout + blocked.stderr
        assert "missing layered inquiry level" in combined and "L1" in combined, combined


def _bootstrap_to_prepare(root: Path, *, e2e_required: str = "false") -> tuple[Path, Path]:
    """Bring a fresh change all the way to phase=prepare with the design evidence recorded."""
    change_dir = root / "openspec" / "changes" / "demo"
    project_gates = root / "openspec" / "project-gates.yaml"
    project_gates.parent.mkdir(parents=True, exist_ok=True)
    project_gates.write_text(
        "application_assembly:\n  required: false\n",
        encoding="utf-8",
    )
    state_path = _bootstrap_to_design(root, change_dir)
    _populate_design_artifacts(change_dir, state_path, root)
    _record_design_confirmation(root, state_path)
    _record_design_contracts(root, state_path, e2e_required=e2e_required)
    _record_design_review(root, change_dir, state_path)
    _finalize_design_lock(root, state_path, e2e_required=e2e_required == "true")
    run_cmd(
        ["advance", "--state", str(state_path), "--to", "prepare"],
        cwd=root,
        check=True,
    )
    return change_dir, state_path


def test_return_to_design_requires_clarification_needed_trace() -> None:
    """Rule C: returning to design is a normal path, but must record why clarification is needed."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)

        blocked = run_cmd(["set-phase", "--state", str(state_path), "--to", "design", "--no-pass"], cwd=root)
        assert blocked.returncode != 0, "returning to design should require clarification_needed trace first"
        combined = blocked.stdout + blocked.stderr
        assert "clarification_needed" in combined, combined

        run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "prepare",
                "--event", "clarification_needed",
                "--data", "reason=Acceptance criteria became ambiguous during planning",
            ],
            cwd=root,
            check=True,
        )
        ok = run_cmd(["set-phase", "--state", str(state_path), "--to", "design", "--no-pass"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr
        state_text = state_path.read_text(encoding="utf-8")
        assert "phase: design" in state_text
        assert "prepare: passed" not in state_text
        events = read_trace(change_dir)
        assert any(event.get("event") == "clarification_needed" for event in events), events


def _write_prepare_artifacts(change_dir: Path, state_path: Path, root: Path,
                              tasks_md: str, task_gates_yaml: str) -> None:

    (change_dir / "tasks.md").write_text(tasks_md, encoding="utf-8")
    (change_dir / "prepare.md").write_text("# Prepare\n", encoding="utf-8")
    (change_dir / "verification-guide.md").write_text("# Verification Guide\n", encoding="utf-8")
    (change_dir / ".sppl" / "task-gates.yaml").write_text(task_gates_yaml, encoding="utf-8")
    _attach_pattern_contract(change_dir)
    run_cmd(["set", "--state", str(state_path), "artifacts.prepare", f"{change_dir.as_posix()}/prepare.md"], cwd=root, check=True)
    run_cmd(["set", "--state", str(state_path), "artifacts.verification_guide", f"{change_dir.as_posix()}/verification-guide.md"], cwd=root, check=True)


def _ready_prepare_pattern_fixture(root: Path) -> tuple[Path, Path]:
    change_dir, state_path = _bootstrap_to_prepare(root)
    _write_prepare_artifacts(
        change_dir,
        state_path,
        root,
        tasks_md="- [ ] T1: implement pattern-aware change\n",
        task_gates_yaml=(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement pattern-aware change\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
        ),
    )
    (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
        "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
        encoding="utf-8",
    )
    run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
    run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
    run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
    run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
    run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
    record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
    record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
    return change_dir, state_path


def test_prepare_to_build_requires_pattern_map_contract() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _ready_prepare_pattern_fixture(root)
        task_gates_path = change_dir / ".sppl" / "task-gates.yaml"
        data = yaml.safe_load(task_gates_path.read_text(encoding="utf-8"))
        data.pop("pattern_map")
        task_gates_path.write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=False),
            encoding="utf-8",
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert blocked.returncode != 0
        assert "pattern_map is required" in (blocked.stdout + blocked.stderr)


def test_prepare_to_build_blocks_pattern_sha_drift_and_unknown_reference() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _ready_prepare_pattern_fixture(root)
        pattern_path = change_dir / ".sppl" / "patterns.md"
        pattern_path.write_text(pattern_path.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")

        drift = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert drift.returncode != 0
        assert "SHA drift" in (drift.stdout + drift.stderr)

        _attach_pattern_contract(change_dir)
        task_gates_path = change_dir / ".sppl" / "task-gates.yaml"
        data = yaml.safe_load(task_gates_path.read_text(encoding="utf-8"))
        data["tasks"][0]["pattern_refs"] = ["PM-999"]
        task_gates_path.write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=False),
            encoding="utf-8",
        )
        unknown = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert unknown.returncode != 0
        assert "unknown pattern assignment PM-999" in (unknown.stdout + unknown.stderr)


def test_prepare_to_build_requires_tasks_coverage_and_execution_fields() -> None:
    """Rule B: prepare->build needs task coverage, isolation, build mode, TDD policy, and base_ref."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)

        # Step 1: only T1 covered, T2 missing.
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n- [ ] T2: do other\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: src/foo.py\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        missing_t2 = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert missing_t2.returncode != 0, "prepare->build should block when tasks.md has uncovered ids"
        combined = missing_t2.stdout + missing_t2.stderr
        assert "T2" in combined, combined

        # Step 2: cover T2 but leave execution fields null.
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: do thing\n"
            "    required_evidence:\n"
            "      - type: file\n"
            "        path: src/foo.py\n"
            "    completion_rule: all_evidence_present\n"
            "  - id: T2\n"
            "    description: do other\n"
            "    required_evidence:\n"
            "      - type: file\n"
            "        path: src/bar.py\n"
            "    completion_rule: all_evidence_present\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        missing_exec = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert missing_exec.returncode != 0, "prepare->build should block when execution.build_mode is null"
        combined = missing_exec.stdout + missing_exec.stderr
        assert "execution.isolation" in combined and "execution.build_mode" in combined, combined

        # Step 3: fill execution fields, but baseline is still missing.
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)

        missing_baseline = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert missing_baseline.returncode != 0, "prepare->build should block without a baseline snapshot"
        combined = missing_baseline.stdout + missing_baseline.stderr
        assert "baseline_snapshot" in combined, combined

        # Step 4: record the baseline snapshot artifact and status, but planning delegation is still missing.
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)

        missing_planning = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert missing_planning.returncode != 0, "prepare->build should block when writing-plans delegation is missing"
        combined = missing_planning.stdout + missing_planning.stderr
        assert "superpowers-writing-plans" in combined and "build-mode-confirmation" in combined, combined

        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        missing_confirmation = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert missing_confirmation.returncode != 0, "prepare->build should block without user build mode confirmation"
        combined = missing_confirmation.stdout + missing_confirmation.stderr
        assert "build-mode-confirmation" in combined, combined

        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_prepare_to_build_requires_e2e_snapshot_when_e2e_required() -> None:
    """If a task declares e2e, prepare must prove the e2e env snapshot is complete before build."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root, e2e_required="true")
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: prove e2e\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: python -m pytest e2e\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert blocked.returncode != 0, "prepare->build should block when required e2e env snapshot is missing"
        combined = blocked.stdout + blocked.stderr
        assert "environment.e2e_snapshot_status" in combined, combined

        run_cmd(["set", "--state", str(state_path), "environment.e2e_snapshot_status", "pass"], cwd=root, check=True)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_build_to_verify_requires_isolation_confirmation_and_command_run() -> None:
    """Full build->verify needs actual workspace isolation confirmation and a successful command."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: implement\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: implement\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "build->verify should block without isolation confirmation and command_run"
        combined = blocked.stdout + blocked.stderr
        assert "workspace-isolation-confirmed" in combined and "command_run" in combined, combined

        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "open", "--event", "command_run",
             "--data", "command=pytest-before-build", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )
        still_blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert still_blocked.returncode != 0, "build->verify should still block without a successful build-phase command_run"
        combined = still_blocked.stdout + still_blocked.stderr
        assert "command_run" in combined, combined

        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=1"],
            cwd=root,
            check=True,
        )
        failed_command = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert failed_command.returncode != 0, "failed command_run should not satisfy build->verify"

        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_build_to_verify_cross_checks_task_evidence_against_trace() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [x] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: implement\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest -q\n"
                "    completion_rule: all_evidence_present\n"
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: observed\n"
                "        command: pytest -q\n"
                "        exit_code: 0\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "observed evidence must match a successful build command_run"
        combined = blocked.stdout + blocked.stderr
        assert "observed command" in combined and "pytest -q" in combined, combined

        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: verified\n"
            "        output_ref: missing-test-output.txt\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        blocked_verified = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked_verified.returncode != 0, "verified evidence output_ref must exist and be non-empty"
        combined = blocked_verified.stdout + blocked_verified.stderr
        assert "output_ref" in combined and "missing-test-output" in combined, combined


def test_build_to_verify_requires_e2e_command_and_task_evidence_when_e2e_required() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root, e2e_required="true")
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [x] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: implement e2e flow\n"
                "    required_evidence:\n"
                "      - type: e2e_test\n"
                "        command: python -m pytest e2e\n"
                "    completion_rule: all_evidence_present\n"
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: observed\n"
                "        command: pytest unit\n"
                "        exit_code: 0\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.e2e_snapshot_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest unit", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        missing_e2e_command = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert missing_e2e_command.returncode != 0
        combined = missing_e2e_command.stdout + missing_e2e_command.stderr
        assert "e2e command_run" in combined, combined

        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=python -m pytest e2e", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )
        missing_e2e_evidence = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert missing_e2e_evidence.returncode != 0
        combined = missing_e2e_evidence.stdout + missing_e2e_evidence.stderr
        assert "e2e_test" in combined, combined

        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement e2e flow\n"
            "    required_evidence:\n"
            "      - type: e2e_test\n"
            "        command: python -m pytest e2e\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: e2e_test\n"
            "        level: observed\n"
            "        command: python -m pytest e2e\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_guard_allows_build_exit_pending_inside_atomic_exit() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: implement\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: implement\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, guarded.stdout
        assert "build_exit_pending: true" in guarded.stdout, guarded.stdout

        allowed = run_guard(["--state", str(state_path), "--allow-pending-exit"], cwd=root)
        assert allowed.returncode == 0, allowed.stdout + allowed.stderr
        assert "build_exit_action: acknowledged by atomic exit" in allowed.stdout, allowed.stdout


def test_build_to_verify_blocks_tasks_scope_changes_without_approval() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], root, check=True)
        run_git(["config", "user.email", "sppl@example.invalid"], root, check=True)
        run_git(["config", "user.name", "SPPL Test"], root, check=True)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: implement\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_git(["add", "."], root, check=True)
        run_git(["commit", "-m", "baseline"], root, check=True)
        base_ref = run_git(["rev-parse", "HEAD"], root, check=True).stdout.strip()
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", base_ref], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: implement later <!-- non-goal: future iteration -->\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "build should not rewrite tasks.md scope without approval"
        combined = blocked.stdout + blocked.stderr
        assert "tasks.md scope changed" in combined, combined


def test_build_to_verify_reports_deferred_task_text_without_non_goal() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [x] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: implement\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(
            ["set", "--state", str(state_path), "artifacts.baseline_snapshot", (change_dir / ".sppl" / "baseline-snapshot.yaml").as_posix()],
            cwd=root,
            check=True,
        )
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: deferred test coverage\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "deferred completed tasks need explicit non-goal declaration"
        combined = blocked.stdout + blocked.stderr
        assert "deferred item marked [x] without non-goal declaration" in combined, combined
        assert "T1: deferred test coverage" in combined, combined


def test_build_to_verify_requires_openspec_validate_when_owned_artifacts_changed() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], root, check=True)
        run_git(["config", "user.email", "sppl@example.invalid"], root, check=True)
        run_git(["config", "user.name", "SPPL Test"], root, check=True)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: implement\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_git(["add", "."], root, check=True)
        run_git(["commit", "-m", "baseline"], root, check=True)
        base_ref = run_git(["rev-parse", "HEAD"], root, check=True).stdout.strip()
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", base_ref], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: implement\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "OpenSpec-owned artifact changes need native OpenSpec validation evidence"
        combined = blocked.stdout + blocked.stderr
        assert "openspec-validate-pass" in combined, combined




def test_verify_to_archive_requires_balanced_task_failed_recovered() -> None:
    """Rule C: verify->archive must not have unmatched task_failed events."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # Direct hotfix init keeps the flow short; build->verify enforcement already exists.
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "hotfix"],
            cwd=root,
            check=True,
        )
        # Open->build needs proposal + task-gates with task_results=pass.
        (change_dir / "proposal.md").write_text("# Bug\n", encoding="utf-8")
        (change_dir / "tasks.md").write_text("- [x] T1: fix bug\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: fix bug\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md,tasks.md")
        record_delegation(root, state_path, "open", "bug-reproduction", "proposal.md")
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "HEAD"], cwd=root, check=True)
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        # Emit an unbalanced task_failed (no task_recovered).

        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "task_failed",
             "--data", "task_id=T1", "--data", "reason=flaky"],
            cwd=root, check=True,
        )
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        # Reports for verify->archive entry.
        _write_minimal_verify_reports(change_dir)
        (change_dir / ".sppl" / "run-summary.yaml").write_text("placeholder\n", encoding="utf-8")
        run_cmd(["set", "--state", str(state_path), "artifacts.verification_report", f"{change_dir.as_posix()}/verification-report.md"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "artifacts.review_report", f"{change_dir.as_posix()}/review-report.md"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "artifacts.maintainability_report", f"{change_dir.as_posix()}/maintainability-report.md"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "artifacts.run_summary", f"{change_dir.as_posix()}/.sppl/run-summary.yaml"], cwd=root, check=True)

        run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root, check=True)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)

        # Still unmatched => block.
        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "archive"], cwd=root)
        assert blocked.returncode != 0, "verify->archive should block on unmatched task_failed"
        combined = blocked.stdout + blocked.stderr
        assert "task_failed" in combined and "T1" in combined, combined

        # Add the matching task_recovered => pass.
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "verify", "--event", "task_recovered",
             "--data", "task_id=T1"],
            cwd=root, check=True,
        )
        _complete_verify_to_archive(root, state_path)


def test_hotfix_build_to_verify_blocks_when_change_exceeds_light_scope() -> None:
    """Hotfix must upgrade to full when implementation diff is no longer small."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
        src = root / "src"
        src.mkdir()
        for index in range(3):
            (src / f"file{index}.txt").write_text("before\n", encoding="utf-8")
        run_git(["add", "src"], cwd=root, check=True)
        run_git(["commit", "-m", "baseline"], cwd=root, check=True)
        base_ref = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()

        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", str(change_dir), "--change-name", "demo", "--workflow", "hotfix"],
            cwd=root,
            check=True,
        )
        (change_dir / "proposal.md").write_text("# Bug\n", encoding="utf-8")
        (change_dir / "tasks.md").write_text("- [x] T1: fix bug\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: fix bug\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md,tasks.md")
        record_delegation(root, state_path, "open", "bug-reproduction", "proposal.md")
        run_cmd(["set", "--state", str(state_path), "change.base_ref", base_ref], cwd=root, check=True)
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        for index in range(3):
            (src / f"file{index}.txt").write_text("after\n", encoding="utf-8")
        run_git(["add", "src"], cwd=root, check=True)
        run_git(["commit", "-m", "hotfix changes"], cwd=root, check=True)
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "hotfix should not exit build after touching 3 implementation files"
        combined = blocked.stdout + blocked.stderr
        assert "upgrade to full workflow" in combined, combined

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, "guard should report the same hotfix upgrade condition"
        assert "upgrade to full workflow" in guarded.stdout, guarded.stdout


def test_verify_to_archive_requires_verify_evidence_and_cross_model_contract() -> None:
    """verify->archive requires explicit verification/review evidence, including cross-model when enabled."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)

        missing = run_cmd(["advance", "--state", str(state_path), "--to", "archive"], cwd=root)
        assert missing.returncode != 0, "verify->archive should block without verify evidence"
        combined = missing.stdout + missing.stderr
        assert "verification-pass" in combined and "maintainability-review" in combined, combined

        _record_verify_evidence(root, state_path)
        run_cmd(["set", "--state", str(state_path), "review.cross_model.enabled", "true"], cwd=root, check=True)
        cross_missing = run_cmd(["advance", "--state", str(state_path), "--to", "archive"], cwd=root)
        assert cross_missing.returncode != 0, "cross-model review should be required when enabled"
        combined = cross_missing.stdout + cross_missing.stderr
        assert "review.cross_model.reviewer_model" in combined and "cross-model-review" in combined, combined

        run_cmd(["set", "--state", str(state_path), "review.cross_model.reviewer_model", "reviewer-model"], cwd=root, check=True)
        record_delegation(root, state_path, "verify", "cross-model-review", "review-report.md")
        _record_root_cause_eliminated(root, state_path)
        _complete_verify_to_archive(root, state_path)


def test_guard_reports_empty_shell_for_open_residue() -> None:
    """Open phase with only SPPL state files should be flagged as empty shell residue."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "residue"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/residue", "--change-name", "residue", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, guarded.stdout
        assert "empty_shell: true" in guarded.stdout, guarded.stdout
        assert "interrupted init" in guarded.stdout, guarded.stdout


def test_empty_shell_false_when_exploration_exists() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "explored"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/explored", "--change-name", "explored", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        (change_dir / "exploration.md").write_text("# Exploration\n\nScope confirmed.\n", encoding="utf-8")
        state_path = change_dir / ".sppl" / "state.yaml"

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert "empty_shell: true" not in guarded.stdout, guarded.stdout


def test_empty_shell_false_when_proposal_exists() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "drafted"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/drafted", "--change-name", "drafted", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        (change_dir / "proposal.md").write_text("# Proposal\n\n## Why\nNeeded.\n", encoding="utf-8")
        state_path = change_dir / ".sppl" / "state.yaml"

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert "empty_shell: true" not in guarded.stdout, guarded.stdout


def test_state_set_rejects_direct_status_mutation() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", "hotfix"],
            cwd=root,
            check=True,
        )
        blocked = run_cmd(["set", "--state", str(change_dir / ".sppl" / "state.yaml"), "status", "completed"], cwd=root)
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        assert "set-phase" in (blocked.stdout + blocked.stderr)


def test_trace_rejects_manual_verification_pass() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        bad = run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "verify",
                "--event", "evidence_added",
                "--data", "type=verification-pass",
                "--data", "artifact=verification-report.md",
            ],
            cwd=root,
        )
        assert bad.returncode != 0, bad.stdout + bad.stderr
        assert "verify-exit" in (bad.stdout + bad.stderr)


def test_verify_exit_blocks_open_p0_finding() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        body = (
            "| priority | severity | area | finding | evidence | required_action |\n"
            "|---|---|---|---|---|---|\n"
            "| P0 | BLOCKER | internal/actor | nil deref | stack trace | fix before archive |\n"
        )
        (change_dir / ".sppl/subagents/correctness-reviewer.md").write_text(body, encoding="utf-8")
        blocked = run_verify_exit(["--state", str(state_path)], cwd=root)
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        assert "open P0/BLOCKER" in (blocked.stdout + blocked.stderr)


def test_review_collect_preserves_fix_evidence_and_reopens_changed_source() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        body = (
            "| priority | severity | area | finding | evidence | required_action |\n"
            "|---|---|---|---|---|---|\n"
            "| P0 | BLOCKER | internal/actor | nil deref | stack trace | fix before archive |\n"
        )
        source = change_dir / ".sppl/subagents/correctness-reviewer.md"
        source.write_text(body, encoding="utf-8")

        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)
        rejected = run_review(
            [
                "resolve",
                "--state", str(state_path),
                "--id", "correctness-review-001",
                "--status", "accepted",
                "--justification", "not reproducible",
            ],
            cwd=root,
        )
        assert rejected.returncode != 0, rejected.stdout + rejected.stderr
        assert "cannot be accepted" in (rejected.stdout + rejected.stderr)
        assert "status: open" in (change_dir / ".sppl" / "task-gates.yaml").read_text(encoding="utf-8")

        forged = run_review(
            [
                "resolve",
                "--state", str(state_path),
                "--id", "correctness-review-001",
                "--status", "fixed",
                "--fix-evidence", "trust-me",
            ],
            cwd=root,
        )
        assert forged.returncode != 0, forged.stdout + forged.stderr
        assert "must match verified task evidence or an existing commit" in (
            forged.stdout + forged.stderr
        )

        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
        run_git(["add", "."], cwd=root, check=True)
        run_git(["commit", "-m", "fix actor"], cwd=root, check=True)
        fix_commit = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()
        run_review(
            [
                "resolve",
                "--state", str(state_path),
                "--id", "correctness-review-001",
                "--status", "fixed",
                "--fix-evidence", f"commit:{fix_commit}",
            ],
            cwd=root,
            check=True,
        )
        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)
        unchanged = (change_dir / ".sppl" / "task-gates.yaml").read_text(encoding="utf-8")
        assert "status: fixed" in unchanged
        assert f"fix_evidence: commit:{fix_commit}" in unchanged

        source.write_text(body + "\nReviewer rerun with updated context.\n", encoding="utf-8")
        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)
        changed = (change_dir / ".sppl" / "task-gates.yaml").read_text(encoding="utf-8")
        assert "status: open" in changed
        assert "source_changed_from_sha256:" in changed
        assert "fix_evidence: null" in changed


def test_review_collect_cannot_erase_open_p0_by_removing_source_row() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        header = (
            "| priority | severity | area | finding | evidence | required_action |\n"
            "|---|---|---|---|---|---|\n"
        )
        source = change_dir / ".sppl/subagents/correctness-reviewer.md"
        source.write_text(
            header
            + "| P0 | BLOCKER | internal/actor | nil deref | stack trace | fix before archive |\n",
            encoding="utf-8",
        )
        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)

        source.write_text(header, encoding="utf-8")
        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)
        gates = (change_dir / ".sppl" / "task-gates.yaml").read_text(encoding="utf-8")
        assert "nil deref" in gates
        assert "status: open" in gates
        assert "source_changed_from_sha256:" in gates

        blocked = run_verify_exit(["--state", str(state_path)], cwd=root)
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        assert "source changed after resolution" in (blocked.stdout + blocked.stderr)


def test_force_cannot_bypass_missing_structured_review_gate() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)

        blocked = run_cmd(
            [
                "advance",
                "--state", str(state_path),
                "--to", "archive",
                "--force-with-reason", "recovery attempt",
                "--user-confirmed",
            ],
            cwd=root,
        )
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        combined = blocked.stdout + blocked.stderr
        assert "Non-waivable gate failures" in combined
        assert "missing review_findings" in combined


def test_force_cannot_bypass_verify_exit_owned_pass() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)

        blocked = run_cmd(
            [
                "advance",
                "--state", str(state_path),
                "--to", "archive",
                "--force-with-reason", "skip verify-exit",
                "--user-confirmed",
            ],
            cwd=root,
        )
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        combined = blocked.stdout + blocked.stderr
        assert "Non-waivable gate failures" in combined
        assert "reserved for <sppl> verify-exit" in combined


def test_verify_exit_recovers_existing_verification_pass() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)

        with (change_dir / ".sppl" / "trace.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "ts": "2026-06-11T00:00:00Z",
                        "phase": "verify",
                        "event": "evidence_added",
                        "actor": "main",
                        "type": "verification-pass",
                        "artifact": "verification-report.md",
                    },
                    sort_keys=True,
                )
                + "\n"
            )

        recovered = run_verify_exit(["--state", str(state_path)], cwd=root)
        assert recovered.returncode == 0, recovered.stdout + recovered.stderr
        assert "recovered existing verification-pass" in recovered.stdout
        state_text = state_path.read_text(encoding="utf-8")
        assert "phase: archive" in state_text
        pass_events = [
            event
            for event in read_trace(change_dir)
            if event.get("event") == "evidence_added" and event.get("type") == "verification-pass"
        ]
        assert len(pass_events) == 1


def test_verify_reentry_does_not_reuse_prior_verify_evidence() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        run_review(["collect", "--state", str(state_path)], cwd=root, check=True)

        with (change_dir / ".sppl" / "trace.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "ts": "2026-06-11T00:00:00Z",
                        "phase": "verify",
                        "event": "evidence_added",
                        "actor": "main",
                        "type": "verification-pass",
                        "artifact": "verification-report.md",
                    },
                    sort_keys=True,
                )
                + "\n"
            )

        run_cmd(
            ["set-phase", "--state", str(state_path), "--to", "build", "--no-pass"],
            cwd=root,
            check=True,
        )
        run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "build",
                "--event", "command_run",
                "--data", "command=pytest",
                "--data", "exit_code=0",
            ],
            cwd=root,
            check=True,
        )
        run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root, check=True)

        stale = run_verify_exit(["--state", str(state_path)], cwd=root)
        assert stale.returncode != 0, stale.stdout + stale.stderr
        combined = stale.stdout + stale.stderr
        assert "openspec-validate-pass" in combined
        pass_events = [
            event
            for event in read_trace(change_dir)
            if event.get("event") == "evidence_added" and event.get("type") == "verification-pass"
        ]
        assert len(pass_events) == 1

        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        completed = run_verify_exit(["--state", str(state_path)], cwd=root)
        assert completed.returncode == 0, completed.stdout + completed.stderr
        pass_events = [
            event
            for event in read_trace(change_dir)
            if event.get("event") == "evidence_added" and event.get("type") == "verification-pass"
        ]
        assert len(pass_events) == 2


def test_audit_strict_blocks_done_with_active_status() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", "hotfix"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        state_path.write_text(
            state_path.read_text(encoding="utf-8").replace("phase: open", "phase: done"),
            encoding="utf-8",
        )

        audited = run_audit(["--state", str(state_path), "--strict"], cwd=root)
        assert audited.returncode != 0, audited.stdout + audited.stderr
        assert "phase=done but status=active" in audited.stdout


def test_trace_rejects_quoted_evidence_type() -> None:
    """Fabricated trace with quoted type= must be rejected at write time."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        bad = run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "verify",
                "--event", "evidence_added",
                "--data", 'type="verification-pass"',
                "--data", "artifact=verification-report.md",
            ],
            cwd=root,
        )
        assert bad.returncode != 0, bad.stdout + bad.stderr
        assert "quoted" in (bad.stdout + bad.stderr).lower()


def test_guard_reports_verify_ritual_for_partial_reports() -> None:
    """Reports on disk without state set / trace evidence must surface verify_ritual."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        state_text = state_path.read_text(encoding="utf-8")
        state_text = state_text.replace(
            "  verification_report: openspec/changes/demo/verification-report.md\n",
            "",
        )
        state_path.write_text(state_text, encoding="utf-8")

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, guarded.stdout
        assert "verify_ritual:" in guarded.stdout, guarded.stdout
        assert "artifacts.verification_report" in guarded.stdout, guarded.stdout
        assert (change_dir / "verification-report.md").exists()


def test_guard_reports_verify_exit_pending_when_ritual_complete() -> None:
    """When verify->archive preconditions pass but phase stays verify, guard must demand verify-exit."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, guarded.stdout
        assert "verify_exit_pending: true" in guarded.stdout, guarded.stdout
        assert "verify-exit" in guarded.stdout, guarded.stdout

        allowed = run_guard(["--state", str(state_path), "--allow-pending-exit"], cwd=root)
        assert allowed.returncode == 0, allowed.stdout + allowed.stderr
        assert "verify_exit_action: acknowledged by atomic exit" in allowed.stdout, allowed.stdout


def test_guard_reports_unhandled_return_to_build_before_archive() -> None:
    """Guard should mirror the hard verify->archive return_to_build block."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "verify", "--event", "return_to_build",
             "--data", "reason=unhandled blocker"],
            cwd=root,
            check=True,
        )

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, "guard should block when verify latest event is return_to_build"
        assert "return_to_build" in guarded.stdout, guarded.stdout


def test_verify_rejects_main_agent_self_review_trace() -> None:
    """Main agent must not record verify review evidence; subagent actor is required."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        bad = run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "verify",
                "--event", "evidence_added",
                "--data", "type=test-audit",
                "--data", "artifact=verification-report.md",
            ],
            cwd=root,
        )
        assert bad.returncode != 0, bad.stdout + bad.stderr
        assert "subagent:test-auditor" in (bad.stdout + bad.stderr)


def test_verify_rejects_subagent_trace_pointing_to_final_report() -> None:
    """Subagent evidence must point at raw subagent output, not a main-written final report."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        bad = run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "verify",
                "--event", "evidence_added",
                "--actor", "subagent:correctness-reviewer",
                "--data", "type=correctness-review",
                "--data", "artifact=review-report.md",
            ],
            cwd=root,
        )
        assert bad.returncode != 0, bad.stdout + bad.stderr
        assert "raw subagent output" in (bad.stdout + bad.stderr)


def test_verify_to_archive_requires_openspec_validate_and_test_audit_evidence() -> None:
    """verify->archive requires final OpenSpec validation and testing audit evidence."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        _write_minimal_subagent_reports(change_dir)

        for kind in ("correctness", "maintainability"):
            run_cmd(
                [
                    "trace",
                    "--state", str(state_path),
                    "--phase", "verify",
                    "--event", "review_loop",
                    "--data", f"kind={kind}",
                ],
                cwd=root,
                check=True,
            )
        for evidence_type, (actor, artifact) in VERIFY_SUBAGENT_EVIDENCE.items():
            if evidence_type == "test-audit":
                continue
            record_delegation(root, state_path, "verify", evidence_type, artifact, actor=actor)

        missing_core = run_cmd(["advance", "--state", str(state_path), "--to", "archive"], cwd=root)
        assert missing_core.returncode != 0, "verify->archive should block without OpenSpec/test audit evidence"
        combined = missing_core.stdout + missing_core.stderr
        assert "openspec-validate-pass" in combined and "test-audit" in combined, combined

        record_delegation(root, state_path, "verify", "openspec-validate-pass", "openspec-validate.json")
        missing_test = run_cmd(["advance", "--state", str(state_path), "--to", "archive"], cwd=root)
        assert missing_test.returncode != 0, "verify->archive should block without test-audit evidence"
        assert "test-audit" in (missing_test.stdout + missing_test.stderr)

        record_delegation(
            root,
            state_path,
            "verify",
            "test-audit",
            VERIFY_SUBAGENT_EVIDENCE["test-audit"][1],
            actor="subagent:test-auditor",
        )
        _record_root_cause_eliminated(root, state_path)
        _complete_verify_to_archive(root, state_path)


def test_hotfix_verify_to_archive_requires_root_cause_eliminated() -> None:
    """Hotfix verification must prove the original root cause is eliminated before archive."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)

        missing = run_cmd(["advance", "--state", str(state_path), "--to", "archive"], cwd=root)
        assert missing.returncode != 0, "hotfix verify->archive should block without root-cause-eliminated evidence"
        assert "root-cause-eliminated" in (missing.stdout + missing.stderr)

        _record_root_cause_eliminated(root, state_path)
        _complete_verify_to_archive(root, state_path)


def test_tweak_verify_to_archive_requires_no_behavior_change_confirmed() -> None:
    """Tweak verification must prove the diff stayed behavior-neutral before archive."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _, state_path = _bootstrap_to_archive_ready(root, workflow="tweak")
        _record_verify_evidence(root, state_path)

        missing = run_cmd(["advance", "--state", str(state_path), "--to", "archive"], cwd=root)
        assert missing.returncode != 0, "tweak verify->archive should block without behavior-neutral evidence"
        assert "no-behavior-change-confirmed" in (missing.stdout + missing.stderr)

        _record_no_behavior_change_confirmed(root, state_path)
        _complete_verify_to_archive(root, state_path)


def _bootstrap_to_archive_ready(root: Path, workflow: str = "hotfix") -> tuple[Path, Path]:
    rel_change = "openspec/changes/demo"
    change_dir = root / rel_change
    run_cmd(
        ["init", "--change-dir", rel_change, "--change-name", "demo", "--workflow", workflow],
        cwd=root,
        check=True,
    )
    (change_dir / "proposal.md").write_text("# Bug\n", encoding="utf-8")
    (change_dir / "tasks.md").write_text("- [x] T1: fix bug\n", encoding="utf-8")
    (change_dir / ".sppl" / "task-gates.yaml").write_text(
        "tasks:\n"
        "  - id: T1\n"
        "    description: fix bug\n"
        "    required_evidence:\n"
        "      - type: test\n"
        "        command: pytest\n"
        "    completion_rule: all_evidence_present\n"
        "task_results:\n"
        "  - id: T1\n"
        "    status: pass\n"
        "    evidence:\n"
        "      - type: test\n"
        "        level: observed\n"
        "        command: pytest\n"
        "        exit_code: 0\n",
        encoding="utf-8",
    )
    state_path = change_dir / ".sppl" / "state.yaml"
    record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md,tasks.md")
    if workflow == "hotfix":
        record_delegation(root, state_path, "open", "bug-reproduction", "proposal.md")
    elif workflow == "tweak":
        record_delegation(root, state_path, "open", "no-behavior-change-intent", "proposal.md")
    run_cmd(["set", "--state", str(state_path), "change.base_ref", "HEAD"], cwd=root, check=True)
    run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)
    run_cmd(
        ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
         "--data", "command=pytest", "--data", "exit_code=0"],
        cwd=root,
        check=True,
    )
    _write_minimal_verify_reports(change_dir)
    for key, name in (
        ("artifacts.verification_report", "verification-report.md"),
        ("artifacts.review_report", "review-report.md"),
        ("artifacts.maintainability_report", "maintainability-report.md"),
    ):
        run_cmd(["set", "--state", str(state_path), key, f"{rel_change}/{name}"], cwd=root, check=True)
    run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root, check=True)
    _materialize_verified_test_evidence(root, state_path)
    return change_dir, state_path


def _bootstrap_to_archive(root: Path) -> tuple[Path, Path]:
    """Bring a hotfix change all the way to phase=archive with all reports populated.

    Uses a workspace-relative change-dir so the artifact paths in .sppl.yaml stay
    portable, matching how SPPL is invoked in production (cwd=repo root, paths
    relative to repo root).
    """
    rel_change = "openspec/changes/demo"
    change_dir = root / rel_change
    run_cmd(
        ["init", "--change-dir", rel_change, "--change-name", "demo", "--workflow", "hotfix"],
        cwd=root,
        check=True,
    )
    (change_dir / "proposal.md").write_text("# Bug\n", encoding="utf-8")
    (change_dir / "tasks.md").write_text("- [x] T1: fix bug\n", encoding="utf-8")
    (change_dir / ".sppl" / "task-gates.yaml").write_text(
        "tasks:\n"
        "  - id: T1\n"
        "    description: fix bug\n"
        "    required_evidence:\n"
        "      - type: test\n"
        "        command: pytest\n"
        "    completion_rule: all_evidence_present\n"
        "task_results:\n"
        "  - id: T1\n"
        "    status: pass\n"
        "    evidence:\n"
        "      - type: test\n"
        "        level: observed\n"
        "        command: pytest\n"
        "        exit_code: 0\n",
        encoding="utf-8",
    )
    state_path = change_dir / ".sppl" / "state.yaml"
    record_delegation(root, state_path, "open", "openspec-delegation", "proposal.md,tasks.md")
    record_delegation(root, state_path, "open", "bug-reproduction", "proposal.md")
    run_cmd(["set", "--state", str(state_path), "change.base_ref", "HEAD"], cwd=root, check=True)
    run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)
    run_cmd(
        ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
         "--data", "command=pytest", "--data", "exit_code=0"],
        cwd=root,
        check=True,
    )

    _write_minimal_verify_reports(change_dir)
    (change_dir / ".sppl" / "run-summary.yaml").write_text("placeholder\n", encoding="utf-8")
    for key, name in (
        ("artifacts.verification_report", "verification-report.md"),
        ("artifacts.review_report", "review-report.md"),
        ("artifacts.maintainability_report", "maintainability-report.md"),
        ("artifacts.run_summary", ".sppl/run-summary.yaml"),
    ):
        run_cmd(["set", "--state", str(state_path), key, f"{rel_change}/{name}"], cwd=root, check=True)

    run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root, check=True)
    _record_verify_evidence(root, state_path)
    _record_root_cause_eliminated(root, state_path)
    _complete_verify_to_archive(root, state_path)
    return change_dir, state_path


def _write_valid_run_summary(change_dir: Path) -> None:
    (change_dir / ".sppl" / "run-summary.yaml").write_text(
        "result:\n"
        "  status: pass\n"
        "effectiveness:\n"
        "  task_success: pass\n"
        "  spec_conformance: skipped\n"
        "  regressions: none\n"
        "cost:\n"
        "  tool_calls: null\n"
        "  commands: 1\n"
        "  elapsed_minutes: null\n"
        "  review_loops: 0\n"
        "robustness:\n"
        "  failures: 0\n"
        "  recovered_failures: 0\n"
        "  blocked_failures: 0\n"
        "  unsafe_operations_blocked: 0\n"
        "iteration:\n"
        "  trace_complete: true\n"
        "  evidence_files: []\n"
        "  ablation_ready: skipped\n",
        encoding="utf-8",
    )


def _record_branch_handled(root: Path, state_path: Path, outcome: str = "merged") -> None:
    run_cmd(
        [
            "trace",
            "--state", str(state_path),
            "--phase", "archive",
            "--event", "evidence_added",
            "--data", "type=implementation-branch-handled",
            "--data", "artifact=run-summary.yaml",
            "--data", f"outcome={outcome}",
        ],
        cwd=root,
        check=True,
    )


def test_summary_generates_run_summary_and_updates_state() -> None:
    """sppl_summary.py derives run-summary.yaml from trace and task-gates instead of hand-written counts."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive_ready(root)
        _record_verify_evidence(root, state_path)
        _record_root_cause_eliminated(root, state_path)
        _complete_verify_to_archive(root, state_path)
        run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "prepare",
                "--event", "gate_fail",
                "--data", "gate=prepare",
                "--data", "reason=schema repair",
            ],
            cwd=root,
            check=True,
        )
        run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "prepare",
                "--event", "command_run",
                "--data", "command=sppl state validate task-gates.yaml",
                "--data", "exit_code=1",
            ],
            cwd=root,
            check=True,
        )
        run_cmd(
            [
                "trace",
                "--state", str(state_path),
                "--phase", "archive",
                "--event", "command_run",
                "--data", "command=openspec archive demo -y",
                "--data", "exit_code=1",
            ],
            cwd=root,
            check=True,
        )
        cost_dir = root / ".sppl-benchmark"
        cost_dir.mkdir()
        (cost_dir / "agent-run.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "total_tokens": 1000,
                    "input_tokens": 900,
                    "output_tokens": 100,
                    "assistant_calls": 7,
                    "elapsed_seconds": 120,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        summary = change_dir / ".sppl" / "run-summary.yaml"
        result = run_summary(["--state", str(state_path), "--out", str(summary), "--update-state"], cwd=root)
        assert result.returncode == 0, result.stdout + result.stderr
        text = summary.read_text(encoding="utf-8")
        assert "status: pass" in text
        assert "task_success: pass" in text
        assert "commands: 3" in text
        assert "planning_commands: 1" in text
        assert "implementation_commands: 1" in text
        assert "verification_commands: 0" in text
        assert "archive_commands: 1" in text
        assert "failed_commands: 2" in text
        assert "workflow_repair_events: 1" in text
        assert "archive_recovery_commands: 1" in text
        assert "cost_source: .sppl-benchmark/agent-run.json" in text
        assert "total_tokens: 1000" in text
        assert "input_tokens: 900" in text
        assert "output_tokens: 100" in text
        assert "assistant_calls: 7" in text
        assert "elapsed_minutes: 2.0" in text
        assert "review_loops: 2" in text
        assert "failures: 0" in text
        assert "recovered_failures: 0" in text
        state_text = state_path.read_text(encoding="utf-8")
        assert "run_summary: " in state_text and "run-summary.yaml" in state_text


def test_score_generates_scorecard_and_updates_state() -> None:
    """sppl_score.py converts trace/run artifacts into a benchmark scorecard without inventing missing evidence."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive(root)
        _write_valid_run_summary(change_dir)
        scorecard = change_dir / ".sppl" / "scorecard.yaml"

        result = run_score(["--state", str(state_path), "--out", str(scorecard), "--update-state"], cwd=root)
        assert result.returncode == 0, result.stdout + result.stderr
        text = scorecard.read_text(encoding="utf-8")
        assert "kind: sppl-scorecard" in text
        assert "pass_at_1:" in text
        assert "trace_completeness:" in text
        assert "missing_evidence:" in text
        state_text = state_path.read_text(encoding="utf-8")
        assert "scorecard:" in state_text and "scorecard.yaml" in state_text


def test_archive_to_done_requires_successful_openspec_archive_command_run() -> None:
    """Rule D: archive->done requires a moved archive state, rewritten paths, and successful OpenSpec archive."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive(root)
        run_score(["--state", str(state_path), "--out", str(change_dir / ".sppl" / "scorecard.yaml"), "--update-state"], cwd=root, check=True)

        # No openspec archive command_run yet => block.
        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "done"], cwd=root)
        assert blocked.returncode != 0, "archive->done must require a successful openspec archive command_run"
        combined = blocked.stdout + blocked.stderr
        assert "openspec archive" in combined, combined

        # Record a failed attempt.
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "archive", "--event", "command_run",
             "--data", "command=openspec archive demo", "--data", "exit_code=1"],
            cwd=root, check=True,
        )
        still_blocked = run_cmd(["advance", "--state", str(state_path), "--to", "done"], cwd=root)
        assert still_blocked.returncode != 0, "archive->done must block when the latest openspec archive command_run failed"
        combined = still_blocked.stdout + still_blocked.stderr
        assert "exit_code" in combined, combined

        # A later successful command on the active path still cannot pass.
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "archive", "--event", "command_run",
             "--data", "command=openspec archive demo -y", "--data", "exit_code=0"],
            cwd=root, check=True,
        )
        active_blocked = run_cmd(["advance", "--state", str(state_path), "--to", "done"], cwd=root)
        assert active_blocked.returncode != 0, "archive->done must block before state is moved to archive"
        assert "openspec/changes/archive" in (active_blocked.stdout + active_blocked.stderr)

        # Simulate OpenSpec moving the change, then rewrite paths before tracing.
        archive_dir = root / "openspec" / "changes" / "archive" / "2026-05-27-demo"
        archive_dir.parent.mkdir(parents=True, exist_ok=True)
        change_dir.rename(archive_dir)
        new_state = archive_dir / ".sppl" / "state.yaml"
        run_cmd(["set", "--state", str(new_state), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(
            ["rewrite-paths", "--state", str(new_state),
             "--from", "openspec/changes/demo",
             "--to", "openspec/changes/archive/2026-05-27-demo"],
            cwd=root,
            check=True,
        )

        # Forbidden archive options still block after move/rewrite.
        run_cmd(
            ["trace", "--state", str(new_state), "--phase", "archive", "--event", "command_run",
             "--data", "command=openspec archive demo -y --no-validate", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )
        forbidden = run_cmd(["advance", "--state", str(new_state), "--to", "done"], cwd=root)
        assert forbidden.returncode != 0, "archive->done must block forbidden OpenSpec archive options"
        assert "--no-validate" in (forbidden.stdout + forbidden.stderr)

        # A later successful, non-forbidden run => must pass.
        run_cmd(
            ["trace", "--state", str(new_state), "--phase", "archive", "--event", "command_run",
             "--data", "command=openspec archive demo -y", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )
        ok = run_cmd(["advance", "--state", str(new_state), "--to", "done"], cwd=root)
        assert ok.returncode != 0, "archive->done must block until implementation branch is handled"
        assert "implementation-branch-handled" in (ok.stdout + ok.stderr)

        _record_branch_handled(root, new_state)
        ok = run_cmd(["advance", "--state", str(new_state), "--to", "done"], cwd=root)
        assert ok.returncode != 0, "archive->done must require the SPPL archive wrapper, not manual OpenSpec trace repair"
        assert "sppl-archive-wrapper" in (ok.stdout + ok.stderr)


def test_sppl_archive_runs_archive_rewrite_trace_and_done_in_order() -> None:
    """sppl_archive.py wraps OpenSpec archive without recreating the old trace path."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive(root)
        _write_valid_run_summary(change_dir)
        run_score(["--state", str(state_path), "--out", str(change_dir / ".sppl" / "scorecard.yaml"), "--update-state"], cwd=root, check=True)

        fake_bin = Path(tempfile.mkdtemp(prefix="sppl-fake-openspec-"))
        if os.name == "nt":
            fake = fake_bin / "openspec.cmd"
            fake.write_text(
                "@echo off\r\n"
                "if not \"%1\"==\"archive\" exit /B 2\r\n"
                "if not \"%2\"==\"demo\" exit /B 2\r\n"
                "mkdir openspec\\changes\\archive\\2026-05-27-demo\r\n"
                "xcopy /E /I /Q openspec\\changes\\demo openspec\\changes\\archive\\2026-05-27-demo >nul\r\n"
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
                "mkdir -p openspec/changes/archive/2026-05-27-demo\n"
                "cp -R openspec/changes/demo/. openspec/changes/archive/2026-05-27-demo/\n"
                "rm -rf openspec/changes/demo\n",
                encoding="utf-8",
            )
            fake.chmod(0o755)

        env = os.environ.copy()
        env["PATH"] = str(fake_bin) + os.pathsep + env.get("PATH", "")
        result = run_archive(["--state", str(state_path)], cwd=root, env=env)
        assert result.returncode == 0, result.stdout + result.stderr

        archived_dir = root / "openspec" / "changes" / "archive" / "2026-05-27-demo"
        archived_state = archived_dir / ".sppl" / "state.yaml"
        assert archived_state.exists()
        assert not change_dir.exists(), "active change directory must not be recreated"
        state_text = archived_state.read_text(encoding="utf-8")
        assert "phase: done" in state_text
        assert "status: completed" in state_text
        assert "openspec/changes/archive/2026-05-27-demo/.sppl/trace.jsonl" in state_text
        events = read_trace(archived_dir)
        assert events[-2]["event"] == "phase_exit" and events[-2]["phase"] == "archive"
        assert events[-1]["event"] == "phase_enter" and events[-1]["phase"] == "done"
        assert any(event.get("event") == "command_run" and event.get("exit_code") == "0" for event in events)
        summary = yaml.safe_load((archived_dir / ".sppl" / "run-summary.yaml").read_text(encoding="utf-8"))
        assert "<sppl> archive" in summary["iteration"]["evidence_files"]


def test_sppl_archive_strict_audit_failure_preserves_archive_phase() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive(root)
        _write_valid_run_summary(change_dir)
        run_score(
            ["--state", str(state_path), "--out", str(change_dir / ".sppl" / "scorecard.yaml"), "--update-state"],
            cwd=root,
            check=True,
        )

        fake_bin = Path(tempfile.mkdtemp(prefix="sppl-fake-openspec-"))
        if os.name == "nt":
            fake = fake_bin / "openspec.cmd"
            fake.write_text(
                "@echo off\r\n"
                "mkdir openspec\\changes\\archive\\2026-05-27-demo\r\n"
                "xcopy /E /I /Q openspec\\changes\\demo openspec\\changes\\archive\\2026-05-27-demo >nul\r\n"
                "exit /B 0\r\n",
                encoding="utf-8",
            )
        else:
            fake = fake_bin / "openspec"
            fake.write_text(
                "#!/bin/sh\n"
                "mkdir -p openspec/changes/archive/2026-05-27-demo\n"
                "cp -R openspec/changes/demo/. openspec/changes/archive/2026-05-27-demo/\n",
                encoding="utf-8",
            )
            fake.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = str(fake_bin) + os.pathsep + env.get("PATH", "")

        result = run_archive(["--state", str(state_path)], cwd=root, env=env)
        assert result.returncode != 0, result.stdout + result.stderr
        assert "active change directory still exists" in (result.stdout + result.stderr)
        archived_state = (
            root / "openspec" / "changes" / "archive" / "2026-05-27-demo" / ".sppl" / "state.yaml"
        )
        state_text = archived_state.read_text(encoding="utf-8")
        assert "phase: archive" in state_text
        assert "status: active" in state_text


def test_sppl_archive_requires_branch_handling_before_openspec_archive() -> None:
    """sppl_archive.py must stop before OpenSpec archive when branch handling evidence is missing."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive(root)
        _write_valid_run_summary(change_dir)
        run_score(["--state", str(state_path), "--out", str(change_dir / ".sppl" / "scorecard.yaml"), "--update-state"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)

        result = run_archive(["--state", str(state_path)], cwd=root)
        assert result.returncode != 0, result.stdout + result.stderr
        assert "implementation-branch-handled" in (result.stdout + result.stderr)
        assert change_dir.exists(), "archive command must not move the change before branch handling evidence exists"


def test_rewrite_paths_updates_artifact_paths_after_openspec_archive() -> None:
    """Rule E: rewrite-paths rewrites all openspec/changes/<name>/... artifact paths to the post-archive prefix and is idempotent."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_archive(root)

        # Simulate `openspec archive` having moved the directory.
        archive_dir = root / "openspec" / "changes" / "archive" / "2026-05-27-demo"
        archive_dir.parent.mkdir(parents=True, exist_ok=True)
        change_dir.rename(archive_dir)
        new_state = archive_dir / ".sppl" / "state.yaml"
        assert new_state.exists(), "state file must follow the moved directory"

        # Run rewrite-paths with the new prefix.
        result = run_cmd(
            ["rewrite-paths", "--state", str(new_state),
             "--from", "openspec/changes/demo",
             "--to", "openspec/changes/archive/2026-05-27-demo"],
            cwd=root,
        )
        assert result.returncode == 0, result.stdout + result.stderr

        text = new_state.read_text(encoding="utf-8")
        assert "openspec/changes/archive/2026-05-27-demo/proposal.md" in text, text
        assert "openspec/changes/archive/2026-05-27-demo/.sppl/trace.jsonl" in text, text
        assert "openspec/changes/archive/2026-05-27-demo/.sppl/task-gates.yaml" in text, text
        # Must not retain stale prefix anywhere under artifacts.
        assert "openspec/changes/demo/" not in text, text

        # Idempotent: running again must succeed and produce identical content.
        before = new_state.read_text(encoding="utf-8")
        result2 = run_cmd(
            ["rewrite-paths", "--state", str(new_state),
             "--from", "openspec/changes/demo",
             "--to", "openspec/changes/archive/2026-05-27-demo"],
            cwd=root,
        )
        assert result2.returncode == 0, result2.stdout + result2.stderr
        assert new_state.read_text(encoding="utf-8") == before


def test_handoff_generates_deterministic_context_and_updates_state() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        (change_dir / "proposal.md").write_text("# Proposal\n", encoding="utf-8")
        (change_dir / "design.md").write_text("# Design\n", encoding="utf-8")
        (change_dir / "tasks.md").write_text("- [ ] T1: implement\n", encoding="utf-8")
        (change_dir / "clarifications.md").write_text("- [resolved] L0.Q1: confirmed\n", encoding="utf-8")
        spec = change_dir / "specs" / "demo" / "spec.md"
        spec.parent.mkdir(parents=True, exist_ok=True)
        spec.write_text("# Spec\n", encoding="utf-8")
        design_doc = root / "docs" / "superpowers" / "specs" / "2026-05-28-demo-design.md"
        design_doc.parent.mkdir(parents=True, exist_ok=True)
        design_doc.write_text("# Design Doc\n", encoding="utf-8")
        run_cmd(["set", "--state", str(state_path), "artifacts.design_doc", design_doc.as_posix()], cwd=root, check=True)

        result = run_handoff(["--state", str(state_path), "--update-state"], cwd=root)
        assert result.returncode == 0, result.stdout + result.stderr

        context_json = change_dir / ".sppl" / "handoff" / "design-context.json"
        context_md = change_dir / ".sppl" / "handoff" / "design-context.md"
        assert context_json.exists(), "handoff must write design-context.json"
        assert context_md.exists(), "handoff must write design-context.md"
        payload = json.loads(context_json.read_text(encoding="utf-8"))
        source_paths = {item["path"] for item in payload["sources"]}
        assert "openspec/changes/demo/proposal.md" in source_paths
        assert "openspec/changes/demo/specs/demo/spec.md" in source_paths
        assert payload["context_hash"]
        state_text = state_path.read_text(encoding="utf-8")
        assert "design_context: openspec/changes/demo/.sppl/handoff/design-context.json" in state_text
        assert "hash:" in state_text

        before_hash = payload["context_hash"]
        second = run_handoff(["--state", str(state_path), "--update-state"], cwd=root)
        assert second.returncode == 0, second.stdout + second.stderr
        second_payload = json.loads(context_json.read_text(encoding="utf-8"))
        assert second_payload["context_hash"] == before_hash


def test_design_to_prepare_requires_design_snapshot_and_handoff_lock() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should block without design-snapshot and handoff lock"
        combined = blocked.stdout + blocked.stderr
        assert "design_snapshot" in combined or "handoff.hash" in combined, combined


def test_prepare_to_build_blocks_handoff_hash_drift() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        (change_dir / "proposal.md").write_text("# Changed proposal\n", encoding="utf-8")

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert blocked.returncode != 0, "prepare->build should block when locked design artifacts drift"
        combined = blocked.stdout + blocked.stderr
        assert "handoff hash drift" in combined, combined


def test_audit_strict_fails_on_handoff_drift() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        (change_dir / "proposal.md").write_text("# Changed proposal\n", encoding="utf-8")

        ok = run_audit(["--state", str(state_path)], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr

        strict = run_audit(["--state", str(state_path), "--strict"], cwd=root)
        assert strict.returncode != 0, "audit --strict should fail on handoff drift"
        assert "handoff hash drift" in strict.stdout, strict.stdout


def test_design_to_prepare_blocks_invalid_design_snapshot_schema() -> None:
    """Invalid design-snapshot.yaml must block design->prepare even without jsonschema installed."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)
        (change_dir / ".sppl" / "design-snapshot.yaml").write_text(
            "schema_version: 1\nkind: sppl-design-snapshot\nchange: demo\n",
            encoding="utf-8",
        )
        run_cmd(
            ["set", "--state", str(state_path), "artifacts.design_snapshot", "openspec/changes/demo/.sppl/design-snapshot.yaml"],
            cwd=root,
            check=True,
        )
        run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, "design->prepare should block on invalid design-snapshot schema"
        combined = blocked.stdout + blocked.stderr
        assert "interface_contracts" in combined or "design snapshot" in combined.lower(), combined


def test_design_snapshot_requires_architecture_review_paths() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)
        _write_design_snapshot(
            change_dir,
            state_path,
            root,
            architecture_yaml=(
                "architecture:\n"
                "  review_status: reviewed\n"
                "  existing_patterns_reviewed: []\n"
                "  reuse_decisions: []\n"
                "  new_abstractions: []\n"
            ),
        )
        run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        combined = blocked.stdout + blocked.stderr
        assert "existing_patterns_reviewed" in combined, combined


def test_design_snapshot_rejects_invalid_architecture_paths() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)
        _write_design_snapshot(
            change_dir,
            state_path,
            root,
            architecture_yaml=(
                "architecture:\n"
                "  review_status: reviewed\n"
                "  existing_patterns_reviewed:\n"
                "    - '   '\n"
                "  reuse_decisions:\n"
                "    - capability: demo feature\n"
                "      reuse: ../outside\n"
                "  new_abstractions:\n"
                "    - name: DemoManager\n"
                "      path: C:/absolute/demo\n"
                "      reason: no existing owner\n"
            ),
        )
        run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        combined = blocked.stdout + blocked.stderr
        assert "existing_patterns_reviewed[0]" in combined, combined
        assert "reuse_decisions[0].reuse" in combined, combined
        assert "new_abstractions[0].path" in combined, combined


def test_design_snapshot_allows_architecture_not_applicable() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)
        _write_design_snapshot(
            change_dir,
            state_path,
            root,
            architecture_yaml=(
                "architecture:\n"
                "  review_status: not-applicable\n"
                "  reason: Single-file config tweak with no reusable module surface\n"
                "  existing_patterns_reviewed: []\n"
                "  reuse_decisions: []\n"
                "  new_abstractions: []\n"
            ),
        )
        run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)
        ok = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_design_snapshot_not_applicable_requires_reason() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        state_path = _bootstrap_to_design(root, change_dir)
        _populate_design_artifacts(change_dir, state_path, root)
        _record_design_confirmation(root, state_path)
        _record_design_contracts(root, state_path)
        _record_design_review(root, change_dir, state_path)
        _write_design_snapshot(
            change_dir,
            state_path,
            root,
            architecture_yaml=(
                "architecture:\n"
                "  review_status: not-applicable\n"
                "  existing_patterns_reviewed: []\n"
                "  reuse_decisions: []\n"
                "  new_abstractions: []\n"
            ),
        )
        run_handoff(["--state", str(state_path), "--mode", "design", "--update-state"], cwd=root, check=True)
        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "prepare"], cwd=root)
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        assert "architecture.reason" in (blocked.stdout + blocked.stderr)


def test_audit_warns_undocumented_framework_package_without_blocking_verify() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)

        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir,
            state_path,
            root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_git(["add", "."], cwd=root, check=True)
        run_git(["commit", "-m", "baseline"], cwd=root, check=True)
        base_ref = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", base_ref], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        actor_copy = root / "framework" / "pkg" / "actorcopy" / "actor.go"
        actor_copy.parent.mkdir(parents=True, exist_ok=True)
        actor_copy.write_text("package actorcopy\n", encoding="utf-8")
        run_git(["add", "framework"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: do thing\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: do thing\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        record_delegation(root, state_path, "build", "openspec-validate-pass", "openspec-validate.json")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode == 0, blocked.stdout + blocked.stderr

        audited = run_audit(["--state", str(state_path)], cwd=root)
        assert audited.returncode == 0, audited.stdout + audited.stderr
        assert "architecture:" in audited.stdout, audited.stdout
        assert "framework/pkg/actorcopy" in audited.stdout, audited.stdout


def test_build_blocks_design_snapshot_lock_drift() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir,
            state_path,
            root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: src/foo.py\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        snapshot_path = change_dir / ".sppl" / "design-snapshot.yaml"
        snapshot_path.write_text(
            snapshot_path.read_text(encoding="utf-8").replace(
                "    - internal/demo\n",
                "    - internal/changed-after-design\n",
                1,
            ),
            encoding="utf-8",
        )

        guarded = run_guard(["--state", str(state_path)], cwd=root)
        assert guarded.returncode != 0, guarded.stdout + guarded.stderr
        assert "design-snapshot lock drift detected" in (guarded.stdout + guarded.stderr)

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, blocked.stdout + blocked.stderr
        assert "design-snapshot lock drift detected" in (blocked.stdout + blocked.stderr)


def test_prepare_to_build_allows_tasks_checkbox_only_changes() -> None:
    """Prepare may check off tasks.md boxes without tripping handoff scope drift."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        (change_dir / "tasks.md").write_text("- [x] T1: do thing\n", encoding="utf-8")
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [x] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: src/foo.py\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")

        ok = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_prepare_to_build_allows_adding_new_tasks_in_prepare() -> None:
    """Prepare may add new task ids without tripping locked-scope handoff drift."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n- [ ] T2: do other\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: src/foo.py\n"
                "    completion_rule: all_evidence_present\n"
                "  - id: T2\n"
                "    description: do other\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: src/bar.py\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")

        ok = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_prepare_to_build_blocks_tasks_scope_drift() -> None:
    """Changing task scope text in prepare must trip handoff drift before build."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        (change_dir / "tasks.md").write_text("- [ ] T99: totally new scope\n", encoding="utf-8")
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T99: totally new scope\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T99\n"
                "    description: totally new scope\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: src/foo.py\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert blocked.returncode != 0, "prepare->build should block when tasks scope drifts"
        combined = blocked.stdout + blocked.stderr
        assert "handoff hash drift" in combined, combined


def test_build_to_verify_requires_configured_test_reports() -> None:
    """Configured project-gates test_reports are a hard gate, not optional parsing."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        (root / "openspec" / "project-gates.yaml").write_text(
            "application_assembly:\n"
            "  required: false\n"
            "test_reports:\n"
            "  - format: pytest-json\n"
            "    path: reports/pytest.json\n",
            encoding="utf-8",
        )
        run_cmd(
            ["set", "--state", str(state_path), "artifacts.project_gates", "openspec/project-gates.yaml"],
            cwd=root,
            check=True,
        )
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: do thing\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: do thing\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "build->verify should block when configured test report is missing"
        combined = blocked.stdout + blocked.stderr
        assert "test_reports" in combined and "reports/pytest.json" in combined, combined

        report_dir = root / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / "pytest.json").write_text(
            json.dumps({"summary": {"total": 1, "passed": 1, "failed": 0, "skipped": 0}}),
            encoding="utf-8",
        )
        run_git(["init"], cwd=root, check=True)
        run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
        run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
        run_git(["add", "."], cwd=root, check=True)
        run_git(["commit", "-m", "verified implementation"], cwd=root, check=True)
        head_ref = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()
        report_sha = hashlib.sha256((report_dir / "pytest.json").read_bytes()).hexdigest()
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: implement\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n"
            "      - type: test\n"
            "        level: verified\n"
            "        command: pytest\n"
            "        format: pytest-json\n"
            "        output_ref: reports/pytest.json\n"
            f"        sha256: {report_sha}\n"
            "        exit_code: 0\n"
            f"        head_ref: {head_ref}\n"
            "        collected_at: '2026-06-12T00:00:00Z'\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)

        ok = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert ok.returncode == 0, ok.stdout + ok.stderr


def test_build_to_verify_blocks_corrupt_project_gates_test_reports() -> None:
    """Malformed project-gates test_reports must block, not silently disable the gate."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        (root / "openspec" / "project-gates.yaml").write_text(
            "application_assembly:\n"
            "  required: false\n"
            "test_reports: not-a-list\n",
            encoding="utf-8",
        )
        run_cmd(
            ["set", "--state", str(state_path), "artifacts.project_gates", "openspec/project-gates.yaml"],
            cwd=root,
            check=True,
        )
        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [ ] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")
        run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root, check=True)

        (change_dir / "tasks.md").write_text("- [x] T1: do thing\n", encoding="utf-8")
        (change_dir / ".sppl" / "task-gates.yaml").write_text(
            "tasks:\n"
            "  - id: T1\n"
            "    description: do thing\n"
            "    required_evidence:\n"
            "      - type: test\n"
            "        command: pytest\n"
            "    completion_rule: all_evidence_present\n"
            "task_results:\n"
            "  - id: T1\n"
            "    status: pass\n"
            "    evidence:\n"
            "      - type: test\n"
            "        level: observed\n"
            "        command: pytest\n"
            "        exit_code: 0\n",
            encoding="utf-8",
        )
        _attach_pattern_contract(change_dir)
        record_delegation(root, state_path, "build", "workspace-isolation-confirmed", ".sppl.yaml")
        run_cmd(
            ["trace", "--state", str(state_path), "--phase", "build", "--event", "command_run",
             "--data", "command=pytest", "--data", "exit_code=0"],
            cwd=root,
            check=True,
        )

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "verify"], cwd=root)
        assert blocked.returncode != 0, "build->verify should block on corrupt project-gates test_reports"
        combined = blocked.stdout + blocked.stderr
        assert "test_reports must be a list" in combined, combined


def test_prepare_to_build_blocks_stale_handoff_tasks_scope_metadata() -> None:
    """Pre-0.1.24 design-context without scope metadata must fail with a migration hint."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir, state_path = _bootstrap_to_prepare(root)
        context_json = change_dir / ".sppl" / "handoff" / "design-context.json"
        payload = json.loads(context_json.read_text(encoding="utf-8"))
        for item in payload.get("sources", []):
            if str(item.get("path", "")).endswith("/tasks.md"):
                item.pop("scope_task_ids", None)
                item.pop("scope_sha256", None)
        context_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        _write_prepare_artifacts(
            change_dir, state_path, root,
            tasks_md="- [x] T1: do thing\n",
            task_gates_yaml=(
                "tasks:\n"
                "  - id: T1\n"
                "    description: do thing\n"
                "    required_evidence:\n"
                "      - type: file\n"
                "        path: src/foo.py\n"
                "    completion_rule: all_evidence_present\n"
            ),
        )
        (change_dir / ".sppl" / "baseline-snapshot.yaml").write_text(
            "schema_version: 1\nkind: baseline-snapshot\nstatus: pass\nchecks: []\n",
            encoding="utf-8",
        )
        run_cmd(["set", "--state", str(state_path), "execution.isolation", "branch"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.build_mode", "executing-plans"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "execution.tdd_policy", "strict"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "change.base_ref", "abc1234"], cwd=root, check=True)
        run_cmd(["set", "--state", str(state_path), "environment.baseline_status", "pass"], cwd=root, check=True)
        record_delegation(root, state_path, "prepare", "superpowers-writing-plans", "prepare.md")
        record_delegation(root, state_path, "prepare", "build-mode-confirmation", "prepare.md")

        blocked = run_cmd(["advance", "--state", str(state_path), "--to", "build"], cwd=root)
        assert blocked.returncode != 0, "prepare->build should block stale handoff scope metadata"
        combined = blocked.stdout + blocked.stderr
        assert "scope metadata" in combined and "rerun handoff" in combined, combined


def test_go_test_json_package_only_is_not_a_passing_report() -> None:
    scripts_dir = ROOT / "skills" / "sppl" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    try:
        from _test_report import validate_test_report_file
    finally:
        sys.path.pop(0)

    with tempfile.TemporaryDirectory() as td:
        report_path = Path(td) / "go-test.json"
        report_path.write_text('{"Action":"pass","Package":"example/no-tests"}\n', encoding="utf-8")
        errors = validate_test_report_file(report_path, "go-test-json")
        assert errors, "package-level go test pass must not count as executed tests"
        assert any("no executed tests" in item for item in errors), errors


def test_schema_fallback_enforces_min_length() -> None:
    scripts_dir = ROOT / "skills" / "sppl" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    try:
        from _schema_validate import shape_validate
    finally:
        sys.path.pop(0)

    errors = shape_validate(
        {"name": ""},
        {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {"type": "string", "minLength": 1},
            },
        },
    )
    assert errors, "fallback schema validator must reject empty minLength strings"
    assert any("name" in item and "length" in item for item in errors), errors


def test_test_report_refs_normalize_windows_paths() -> None:
    scripts_dir = ROOT / "skills" / "sppl" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    try:
        from _test_report import test_report_evidence_errors

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "openspec").mkdir()
            (root / "reports").mkdir()
            (root / "reports" / "junit.xml").write_text(
                '<testsuite tests="1" failures="0" errors="0" skipped="0"></testsuite>',
                encoding="utf-8",
            )
            (root / "openspec" / "project-gates.yaml").write_text(
                "test_reports:\n"
                "  - format: junit-xml\n"
                "    path: reports\\junit.xml\n",
                encoding="utf-8",
            )
            change_dir = root / "openspec" / "changes" / "demo"
            change_dir.mkdir(parents=True)
            (change_dir / ".sppl").mkdir()
            (change_dir / ".sppl" / "task-gates.yaml").write_text(
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: verified\n"
                "        output_ref: reports/junit.xml\n",
                encoding="utf-8",
            )
            state = {
                "artifacts": {
                    "project_gates": "openspec/project-gates.yaml",
                    "task_gates": "openspec/changes/demo/.sppl/task-gates.yaml",
                }
            }
            assert test_report_evidence_errors(state, project_root=root) == []
    finally:
        sys.path.pop(0)


def test_fresh_verified_evidence_detects_report_and_head_drift() -> None:
    scripts_dir = ROOT / "skills" / "sppl" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    try:
        from _test_report import fresh_test_evidence_errors

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            change_dir = root / "openspec" / "changes" / "demo"
            report = root / "reports" / "pytest.json"
            change_dir.mkdir(parents=True)
            (change_dir / ".sppl").mkdir()
            report.parent.mkdir(parents=True)
            report.write_text(
                json.dumps({"summary": {"total": 1, "passed": 1, "failed": 0}}),
                encoding="utf-8",
            )
            run_git(["init"], cwd=root, check=True)
            run_git(["config", "user.email", "sppl@example.test"], cwd=root, check=True)
            run_git(["config", "user.name", "SPPL Test"], cwd=root, check=True)
            (root / "implementation.txt").write_text("v1\n", encoding="utf-8")
            run_git(["add", "."], cwd=root, check=True)
            run_git(["commit", "-m", "implementation"], cwd=root, check=True)
            head_ref = run_git(["rev-parse", "HEAD"], cwd=root, check=True).stdout.strip()
            report_sha = hashlib.sha256(report.read_bytes()).hexdigest()
            (change_dir / ".sppl" / "task-gates.yaml").write_text(
                "tasks:\n"
                "  - id: T1\n"
                "    description: verify\n"
                "    required_evidence:\n"
                "      - type: test\n"
                "        command: pytest\n"
                "    completion_rule: all_evidence_present\n"
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: verified\n"
                "        command: pytest\n"
                "        format: pytest-json\n"
                "        output_ref: reports/pytest.json\n"
                f"        sha256: {report_sha}\n"
                "        exit_code: 0\n"
                f"        head_ref: {head_ref}\n"
                "        collected_at: '2026-06-12T00:00:00Z'\n",
                encoding="utf-8",
            )
            state_path = change_dir / ".sppl" / "state.yaml"
            state_path.write_text("workflow: hotfix\n", encoding="utf-8")
            state = {
                "artifacts": {
                    "task_gates": "openspec/changes/demo/.sppl/task-gates.yaml",
                }
            }
            assert fresh_test_evidence_errors(
                state, state_path=state_path, project_root=root
            ) == []

            (root / "implementation.txt").write_text("dirty\n", encoding="utf-8")
            dirty = fresh_test_evidence_errors(state, state_path=state_path, project_root=root)
            assert any("implementation working tree is dirty" in item for item in dirty), dirty
            run_git(["checkout", "--", "implementation.txt"], cwd=root, check=True)

            report.write_text('{"summary":{"total":1,"failed":1}}', encoding="utf-8")
            drift = fresh_test_evidence_errors(state, state_path=state_path, project_root=root)
            assert any("sha256 mismatch" in item for item in drift), drift

            report.write_text(
                json.dumps({"summary": {"total": 1, "passed": 1, "failed": 0}}),
                encoding="utf-8",
            )
            (root / "implementation.txt").write_text("v2\n", encoding="utf-8")
            run_git(["add", "implementation.txt"], cwd=root, check=True)
            run_git(["commit", "-m", "new head"], cwd=root, check=True)
            stale = fresh_test_evidence_errors(state, state_path=state_path, project_root=root)
            assert any("head_ref is stale" in item for item in stale), stale
    finally:
        sys.path.pop(0)


def test_application_assembly_requires_verified_critical_path_test() -> None:
    scripts_dir = ROOT / "skills" / "sppl" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    try:
        from _assembly import application_assembly_errors

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            change_dir = root / "openspec" / "changes" / "demo"
            change_dir.mkdir(parents=True)
            (change_dir / ".sppl").mkdir()
            (root / "cmd").mkdir()
            (root / "cmd" / "server.go").write_text("package main\n", encoding="utf-8")
            (root / "openspec" / "project-gates.yaml").write_text(
                "application_assembly:\n"
                "  required: true\n"
                "  critical_paths:\n"
                "    - id: server-startup\n"
                "      description: start assembled server\n"
                "      composition_roots: [cmd/server.go]\n"
                "      components: [rpc, heartbeat, reporter]\n"
                "      verification_tasks: [T1]\n",
                encoding="utf-8",
            )
            task_gates = change_dir / ".sppl" / "task-gates.yaml"
            task_gates.write_text(
                "tasks:\n"
                "  - id: T1\n"
                "    description: verify startup\n"
                "    required_evidence:\n"
                "      - type: integration_test\n"
                "        command: pytest integration\n"
                "    completion_rule: all_evidence_present\n"
                "task_results:\n"
                "  - id: T1\n"
                "    status: pass\n"
                "    evidence:\n"
                "      - type: test\n"
                "        level: observed\n"
                "        command: pytest integration\n",
                encoding="utf-8",
            )
            state_path = change_dir / ".sppl" / "state.yaml"
            state_path.write_text("workflow: full\n", encoding="utf-8")
            state = {
                "artifacts": {
                    "project_gates": "openspec/project-gates.yaml",
                    "task_gates": "openspec/changes/demo/.sppl/task-gates.yaml",
                }
            }
            blocked = application_assembly_errors(state_path, state)
            assert any("verified integration_test or e2e_test" in item for item in blocked), blocked

            task_gates.write_text(
                task_gates.read_text(encoding="utf-8").replace(
                    "      - type: test\n        level: observed\n",
                    "      - type: integration_test\n        level: verified\n",
                ),
                encoding="utf-8",
            )
            assert application_assembly_errors(state_path, state) == []
    finally:
        sys.path.pop(0)


def test_pre_design_handoff_does_not_update_design_handoff_state() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        run_cmd(
            ["init", "--change-dir", "openspec/changes/demo", "--change-name", "demo", "--workflow", "full"],
            cwd=root,
            check=True,
        )
        state_path = change_dir / ".sppl" / "state.yaml"
        (change_dir / "proposal.md").write_text("# Proposal\n", encoding="utf-8")
        (change_dir / "exploration.md").write_text("# Exploration\n", encoding="utf-8")

        result = run_handoff(["--state", str(state_path), "--mode", "pre-design", "--update-state"], cwd=root)
        assert result.returncode == 0, result.stdout + result.stderr

        context_json = change_dir / ".sppl" / "handoff" / "pre-design-context.json"
        context_md = change_dir / ".sppl" / "handoff" / "pre-design-context.md"
        assert context_json.exists(), "pre-design handoff must write pre-design-context.json"
        assert context_md.exists(), "pre-design handoff must write pre-design-context.md"
        payload = json.loads(context_json.read_text(encoding="utf-8"))
        source_paths = {item["path"] for item in payload["sources"]}
        assert source_paths == {
            "openspec/changes/demo/exploration.md",
            "openspec/changes/demo/proposal.md",
        }
        state_text = state_path.read_text(encoding="utf-8")
        assert "design_context: null" in state_text
        assert "hash: null" in state_text
        assert '"type": "sppl-pre-design-handoff"' in (change_dir / ".sppl" / "trace.jsonl").read_text(encoding="utf-8")


def main() -> int:
    tests = [

        test_codebase_status_distinguishes_reuse_code_drift_and_structural_drift,
        test_codebase_status_rejects_sensitive_map_content,
        test_pattern_map_accepts_architecture_not_applicable_stub,
        test_init_declares_baseline_snapshot_artifact,
        test_init_existing_state_reports_recovery_instead_of_force_or_delete,
        test_doctor_writes_generic_baseline_snapshot_and_updates_state,
        test_set_phase_blocks_missing_required_artifacts,
        test_open_exit_requires_openspec_delegation_evidence,
        test_light_workflows_require_open_task_gates_and_intent_evidence,
        test_set_phase_force_with_reason_records_escape_hatch,

        test_advance_is_checked_set_phase_alias,

        test_design_to_prepare_requires_user_confirmation_evidence,
        test_design_to_prepare_requires_config_and_e2e_clarification_contracts,
        test_full_design_to_prepare_requires_closed_clarifications,
        test_full_design_to_prepare_requires_layered_inquiry_levels,
        test_full_design_to_prepare_accepts_layered_inquiry_in_order,
        test_design_to_prepare_requires_non_goals_in_openspec_proposal,
        test_status_reports_interrupted_build_and_requires_selection_for_multiple_changes,
        test_status_discovers_legacy_root_state_layout,
        test_full_design_to_prepare_requires_e2e_contract_clarification,
        test_full_design_to_prepare_rejects_end_to_end_mention_without_l4_e2e_item,
        test_design_snapshot_blocks_e2e_level_required_mismatch,
        test_design_snapshot_requires_architecture_review_paths,
        test_design_snapshot_rejects_invalid_architecture_paths,
        test_design_snapshot_allows_architecture_not_applicable,
        test_design_snapshot_not_applicable_requires_reason,
        test_audit_warns_undocumented_framework_package_without_blocking_verify,
        test_build_blocks_design_snapshot_lock_drift,
        test_full_design_to_prepare_blocks_layered_inquiry_out_of_order,
        test_full_design_to_prepare_blocks_layered_inquiry_skipped_level,
        test_return_to_design_requires_clarification_needed_trace,
        test_prepare_to_build_requires_pattern_map_contract,
        test_prepare_to_build_blocks_pattern_sha_drift_and_unknown_reference,
        test_prepare_to_build_requires_tasks_coverage_and_execution_fields,
        test_prepare_to_build_requires_e2e_snapshot_when_e2e_required,
        test_build_to_verify_requires_isolation_confirmation_and_command_run,
        test_build_to_verify_cross_checks_task_evidence_against_trace,
        test_build_to_verify_requires_e2e_command_and_task_evidence_when_e2e_required,
        test_guard_allows_build_exit_pending_inside_atomic_exit,
        test_build_to_verify_blocks_tasks_scope_changes_without_approval,
        test_build_to_verify_reports_deferred_task_text_without_non_goal,
        test_build_to_verify_requires_openspec_validate_when_owned_artifacts_changed,
        test_hotfix_build_to_verify_blocks_when_change_exceeds_light_scope,
        test_verify_to_archive_requires_balanced_task_failed_recovered,
        test_verify_to_archive_requires_verify_evidence_and_cross_model_contract,
        test_state_set_blocks_e2e_contract_outside_design,
        test_guard_reports_design_contract_drift_after_raw_e2e_edit,
        test_force_with_reason_requires_user_confirmed,
        test_guard_reports_empty_shell_for_open_residue,
        test_empty_shell_false_when_exploration_exists,
        test_empty_shell_false_when_proposal_exists,
        test_state_set_rejects_direct_status_mutation,
        test_trace_rejects_manual_verification_pass,
        test_verify_exit_blocks_open_p0_finding,
        test_trace_rejects_quoted_evidence_type,
        test_guard_reports_verify_ritual_for_partial_reports,
        test_guard_reports_verify_exit_pending_when_ritual_complete,
        test_guard_reports_unhandled_return_to_build_before_archive,
        test_verify_rejects_main_agent_self_review_trace,
        test_verify_rejects_subagent_trace_pointing_to_final_report,
        test_verify_to_archive_requires_openspec_validate_and_test_audit_evidence,
        test_hotfix_verify_to_archive_requires_root_cause_eliminated,
        test_tweak_verify_to_archive_requires_no_behavior_change_confirmed,
        test_summary_generates_run_summary_and_updates_state,
        test_score_generates_scorecard_and_updates_state,
        test_archive_to_done_requires_successful_openspec_archive_command_run,
        test_sppl_archive_runs_archive_rewrite_trace_and_done_in_order,
        test_sppl_archive_requires_branch_handling_before_openspec_archive,
        test_rewrite_paths_updates_artifact_paths_after_openspec_archive,
        test_handoff_generates_deterministic_context_and_updates_state,
        test_design_to_prepare_requires_design_snapshot_and_handoff_lock,
        test_design_to_prepare_blocks_invalid_design_snapshot_schema,
        test_prepare_to_build_blocks_handoff_hash_drift,
        test_prepare_to_build_allows_tasks_checkbox_only_changes,
        test_prepare_to_build_allows_adding_new_tasks_in_prepare,
        test_prepare_to_build_blocks_tasks_scope_drift,
        test_build_to_verify_requires_configured_test_reports,
        test_build_to_verify_blocks_corrupt_project_gates_test_reports,
        test_prepare_to_build_blocks_stale_handoff_tasks_scope_metadata,
        test_go_test_json_package_only_is_not_a_passing_report,
        test_schema_fallback_enforces_min_length,
        test_test_report_refs_normalize_windows_paths,
        test_audit_strict_fails_on_handoff_drift,
        test_pre_design_handoff_does_not_update_design_handoff_state,
    ]

    for test in tests:
        test()
    print("SPPL P1 state enforcement tests OK")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
