#!/usr/bin/env python3
"""Fast regression tests for SPPL completion-gate false positives."""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "skills" / "sppl" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from _assembly import application_assembly_errors  # noqa: E402
from _handoff import context_hash, summarize_source, tasks_md_scope_task_ids  # noqa: E402
from _preconditions import (  # noqa: E402
    _design_snapshot_errors,
    _task_gates_errors,
    _tasks_md_completion_errors,
    handoff_lock_errors,
)
from _patterns import pattern_map_errors  # noqa: E402
from _review import collect_review_findings, review_finding_item_errors  # noqa: E402
from _request_contract import (  # noqa: E402
    request_contract_errors,
    request_contract_force_allowed,
)
from _test_report import (  # noqa: E402
    fresh_test_evidence_errors,
    required_verified_test_evidence_errors,
)
from sppl_evidence import _command_format_error, _mismatch_message  # noqa: E402
from sppl_openspec import (  # noqa: E402
    _failure_lines,
    _lint_delta_file,
    _native_openspec_invocation,
)


def _fixture(root: Path) -> tuple[Path, dict]:
    change_dir = root / "openspec" / "changes" / "demo"
    machine_dir = change_dir / ".sppl"
    machine_dir.mkdir(parents=True)
    source = machine_dir / "subagents" / "correctness-reviewer.md"
    source.parent.mkdir(parents=True)
    source.write_text("# Review\n", encoding="utf-8")
    snapshot = machine_dir / "design-snapshot.yaml"
    snapshot.write_text(
        "boundaries:\n"
        "  non_goals:\n"
        "    - '[L3.NG1] Legacy migration is outside the approved scope.'\n",
        encoding="utf-8",
    )
    task_gates = machine_dir / "task-gates.yaml"
    task_gates.write_text("tasks: []\ntask_results: []\n", encoding="utf-8")
    state = {
        "workflow": "full",
        "artifacts": {
            "design_snapshot": snapshot.as_posix(),
            "task_gates": task_gates.as_posix(),
            "project_gates": (root / "openspec" / "project-gates.yaml").as_posix(),
        },
    }
    state_path = machine_dir / "state.yaml"
    state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
    return state_path, state


def _finding(state_path: Path, *, severity: str, status: str) -> dict:
    source = state_path.parent / "subagents" / "correctness-reviewer.md"
    return {
        "id": "correctness-review-001",
        "source": ".sppl/subagents/correctness-reviewer.md",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "priority": "P2",
        "severity": severity,
        "area": "contract",
        "finding": "Required behavior is missing.",
        "status": status,
    }


def test_gap_cannot_be_accepted() -> None:
    with tempfile.TemporaryDirectory() as td:
        state_path, _ = _fixture(Path(td))
        item = _finding(state_path, severity="GAP", status="accepted")
        item["justification"] = "Known limitation"
        errors = review_finding_item_errors(state_path, [item])
        assert any("GAP cannot be accepted" in error for error in errors), errors
        non_waivable = review_finding_item_errors(
            state_path,
            [item],
            non_waivable_only=True,
        )
        assert any("GAP cannot be accepted" in error for error in non_waivable), non_waivable


def test_non_goal_requires_user_confirmation_and_locked_reference() -> None:
    with tempfile.TemporaryDirectory() as td:
        state_path, _ = _fixture(Path(td))
        item = _finding(state_path, severity="RISK", status="non-goal")

        errors = review_finding_item_errors(state_path, [item])
        assert any("user-confirmed" in error for error in errors), errors

        item["user_confirmed"] = True
        errors = review_finding_item_errors(state_path, [item])
        assert any("non_goal_ref" in error for error in errors), errors

        item["non_goal_ref"] = "L3.NG999"
        errors = review_finding_item_errors(state_path, [item])
        assert any("must match a stable id" in error for error in errors), errors

        item["non_goal_ref"] = "L3.NG1"
        assert review_finding_item_errors(state_path, [item]) == []


def test_required_tests_need_matching_verified_evidence() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        state_path, state = _fixture(root)
        task_gates = Path(state["artifacts"]["task_gates"])
        data = {
            "tasks": [
                {
                    "id": "T1",
                    "description": "run tests",
                    "required_evidence": [{"type": "test", "command": "pytest -q"}],
                    "completion_rule": "all_evidence_present",
                }
            ],
            "task_results": [
                {
                    "id": "T1",
                    "status": "pass",
                    "evidence": [
                        {
                            "type": "test",
                            "level": "observed",
                            "command": "pytest -q",
                        }
                    ],
                }
            ],
        }
        task_gates.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
        errors = required_verified_test_evidence_errors(
            state,
            state_path=state_path,
            project_root=root,
        )
        assert any("matching verified evidence" in error for error in errors), errors

        data["task_results"][0]["evidence"][0]["level"] = "verified"
        task_gates.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
        assert required_verified_test_evidence_errors(
            state,
            state_path=state_path,
            project_root=root,
        ) == []

        freshness = fresh_test_evidence_errors(
            state,
            state_path=state_path,
            project_root=root,
        )
        assert any("missing output_ref" in error for error in freshness), freshness


def test_skipped_or_blocked_scope_cannot_be_marked_complete() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        state_path, state = _fixture(root)
        tasks_md = state_path.parent.parent / "tasks.md"
        tasks_md.write_text(
            "- [x] T23: skipped etcd integration because credentials were unavailable\n"
            "- [x] T28: blocked E2E, not verified before archive\n",
            encoding="utf-8",
        )
        state["artifacts"]["tasks"] = tasks_md.as_posix()

        errors = _tasks_md_completion_errors(state)
        assert any("T23" in error and "skipped/deferred" in error for error in errors), errors
        assert any("T28" in error and "skipped/deferred" in error for error in errors), errors

        task_gates = Path(state["artifacts"]["task_gates"])
        task_gates.write_text(
            yaml.safe_dump(
                {
                    "tasks": [
                        {
                            "id": "T23",
                            "description": "etcd integration",
                            "required_evidence": [{"type": "integration_test"}],
                            "completion_rule": "all_evidence_present",
                        }
                    ],
                    "task_results": [
                        {
                            "id": "T23",
                            "status": "pass",
                            "evidence": [
                                {
                                    "type": "integration_test",
                                    "level": "observed",
                                    "result": "skipped because real etcd was unavailable",
                                }
                            ],
                        }
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )

        gate_errors = _task_gates_errors(state)
        assert any("status=pass contains skipped/deferred/blocked evidence" in error for error in gate_errors), gate_errors


def test_archive_wrapper_evidence_cannot_be_manually_traced() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        state_path, _ = _fixture(root)
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "trace",
                "--state",
                str(state_path),
                "--phase",
                "archive",
                "--event",
                "evidence_added",
                "--data",
                "type=sppl-archive-wrapper",
                "--data",
                "artifact=skills/sppl/scripts/sppl_archive.py",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert "must be emitted by <sppl> archive" in result.stderr


def test_full_workflow_project_gates_fail_closed() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        state_path, state = _fixture(root)
        errors = application_assembly_errors(state_path, state)
        assert any("requires project-gates.yaml" in error for error in errors), errors

        project_gates = Path(state["artifacts"]["project_gates"])
        project_gates.parent.mkdir(parents=True, exist_ok=True)
        project_gates.write_text(
            "application_assembly:\n  required: false\n",
            encoding="utf-8",
        )
        assert application_assembly_errors(state_path, state) == []


def test_python_runtime_contract_guard() -> None:
    review_source = (SCRIPTS / "_review.py").read_text(encoding="utf-8")
    assert ".removeprefix(" not in review_source
    compile(review_source, str(SCRIPTS / "_review.py"), "exec")
    launcher_source = (SCRIPTS / "sppl.py").read_text(encoding="utf-8")
    assert "REQUIRED = (3, 10)" in launcher_source
    runtime_contract = (
        ROOT / "skills" / "sppl" / "reference" / "runtime-contract.md"
    ).read_text(encoding="utf-8")
    assert "Python 3.10+" in runtime_contract


def test_state_init_imports_benchmark_request_and_model() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        metadata = root / ".sppl-benchmark"
        metadata.mkdir()
        request = metadata / "agent-request.md"
        request.write_text("/sppl @apps/gamesvr/gamesvr.md\n", encoding="utf-8")
        request_sha = hashlib.sha256(request.read_bytes()).hexdigest()
        (metadata / "environment.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "model": "glm-5.1",
                    "request_sha256": request_sha,
                    "sppl_version": "0.1.51",
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        change_dir = root / "openspec" / "changes" / "demo"
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "init",
                "--change-dir",
                str(change_dir),
                "--change-name",
                "demo",
                "--workflow",
                "full",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        state = yaml.safe_load((change_dir / ".sppl" / "state.yaml").read_text(encoding="utf-8"))
        locked_request = change_dir / ".sppl" / "request.md"
        assert locked_request.read_text(encoding="utf-8") == request.read_text(encoding="utf-8")
        assert state["request"]["artifact"] == locked_request.as_posix()
        assert state["request"]["sha256"] == request_sha
        assert state["change"]["primary_model"] == "glm-5.1"


def test_locked_request_contract_blocks_api_rewrite() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        state_path, state = _fixture(root)
        change_dir = state_path.parent.parent
        request_path = state_path.parent / "request.md"
        request_path.write_text(
            "Config must expose Validate() error.\n",
            encoding="utf-8",
        )
        request_sha = hashlib.sha256(request_path.read_bytes()).hexdigest()
        contract_path = state_path.parent / "request-contract.yaml"
        contract_path.write_text(
            yaml.safe_dump(
                {
                    "schema_version": 1,
                    "request_sha256": request_sha,
                    "requirements": [
                        {
                            "id": "R1",
                            "statement": "Config owns validation.",
                            "required_terms": ["Config.Validate"],
                            "required_in": ["proposal", "design_doc", "tasks", "specs"],
                        }
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        state["request"] = {
            "artifact": request_path.as_posix(),
            "sha256": request_sha,
            "contract": contract_path.as_posix(),
            "contract_sha256": hashlib.sha256(contract_path.read_bytes()).hexdigest(),
        }
        artifacts = {
            "proposal": change_dir / "proposal.md",
            "design_doc": root / "docs" / "superpowers" / "design.md",
            "tasks": change_dir / "tasks.md",
        }
        for key, path in artifacts.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            text = "[R1] Config.Validate is the required API.\n"
            if key == "design_doc":
                text = "[R1] ServerConfig.Validate replaces the wrapper API.\n"
            path.write_text(text, encoding="utf-8")
            state["artifacts"][key] = path.as_posix()
        specs = change_dir / "specs" / "config" / "spec.md"
        specs.parent.mkdir(parents=True)
        specs.write_text("[R1] Config.Validate is required.\n", encoding="utf-8")

        errors = request_contract_errors(state_path, state, check_artifacts=True)
        assert any("design.md missing required contract term 'Config.Validate'" in error for error in errors), errors

        artifacts["design_doc"].write_text(
            "[R1] Config.Validate is the required API.\n",
            encoding="utf-8",
        )
        assert request_contract_errors(state_path, state, check_artifacts=True) == []


def test_locked_request_contract_blocks_planned_and_changed_scope_expansion() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
        subprocess.run(
            ["git", "config", "user.email", "sppl@example.invalid"],
            cwd=root,
            check=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "SPPL Test"],
            cwd=root,
            check=True,
        )
        state_path, state = _fixture(root)
        change_dir = state_path.parent.parent
        request_path = state_path.parent / "request.md"
        request_path.write_text("Only change gamesvr config validation.\n", encoding="utf-8")
        request_sha = hashlib.sha256(request_path.read_bytes()).hexdigest()
        contract_path = state_path.parent / "request-contract.yaml"
        contract_path.write_text(
            yaml.safe_dump(
                {
                    "schema_version": 1,
                    "request_sha256": request_sha,
                    "allowed_paths": [
                        "apps/gamesvr/internal/conf/",
                        "openspec/",
                        "docs/superpowers/",
                    ],
                    "requirements": [
                        {
                            "id": "R1",
                            "statement": "Config owns validation.",
                            "required_terms": ["Config.Validate"],
                            "required_in": ["tasks"],
                        }
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        state["request"] = {
            "artifact": request_path.as_posix(),
            "sha256": request_sha,
            "contract": contract_path.as_posix(),
            "contract_sha256": hashlib.sha256(contract_path.read_bytes()).hexdigest(),
        }
        state["change"] = {"base_ref": "HEAD"}
        tasks = change_dir / "tasks.md"
        tasks.write_text(
            "- [ ] T1 [R1] Add Config.Validate in "
            "`apps/gamesvr/internal/conf/config.go`.\n",
            encoding="utf-8",
        )
        state["artifacts"]["tasks"] = tasks.as_posix()
        allowed_file = root / "apps" / "gamesvr" / "internal" / "conf" / "config.go"
        allowed_file.parent.mkdir(parents=True)
        allowed_file.write_text("package conf\n", encoding="utf-8")
        forbidden_file = root / "apps" / "gamesvr" / "internal" / "server" / "server.go"
        forbidden_file.parent.mkdir(parents=True)
        forbidden_file.write_text("package server\n", encoding="utf-8")
        (root / "go.mod").write_text("module example.invalid/sppl-test\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=root, check=True)
        subprocess.run(
            ["git", "commit", "-m", "baseline"],
            cwd=root,
            check=True,
            capture_output=True,
        )
        runtime_file = root / ".sppl" / "cache.txt"
        runtime_file.parent.mkdir()
        runtime_file.write_text("runtime metadata\n", encoding="utf-8")

        assert request_contract_errors(state_path, state, check_artifacts=True) == []

        tasks.write_text(
            tasks.read_text(encoding="utf-8") + "- [ ] T2 Change `go.mod`.\n",
            encoding="utf-8",
        )
        errors = request_contract_errors(state_path, state, check_artifacts=True)
        assert any(
            "scope violation" in error and "go.mod" in error
            for error in errors
        ), errors

        tasks.write_text(
            "- [ ] T1 [R1] Add Config.Validate in "
            "`apps/gamesvr/internal/conf/config.go`.\n",
            encoding="utf-8",
        )
        tasks.write_text(
            tasks.read_text(encoding="utf-8")
            + "- [ ] T2 Change `apps/gamesvr/internal/server/server.go`.\n",
            encoding="utf-8",
        )
        errors = request_contract_errors(state_path, state, check_artifacts=True)
        assert any(
            "scope violation" in error and "server/server.go" in error
            for error in errors
        ), errors

        tasks.write_text(
            "- [ ] T1 [R1] Add Config.Validate in "
            "`apps/gamesvr/internal/conf/config.go`.\n",
            encoding="utf-8",
        )
        forbidden_file.write_text(
            "package server\n\nvar changed = true\n",
            encoding="utf-8",
        )
        errors = request_contract_errors(state_path, state, check_artifacts=True)
        assert any(
            "changed-file violation" in error and "server/server.go" in error
            for error in errors
        ), errors


def test_state_init_binds_external_request_contract() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        request = root / "prompt.md"
        request.write_text("Config must expose Validate() error.\n", encoding="utf-8")
        contract = root / "contract.yaml"
        contract.write_text(
            yaml.safe_dump(
                {
                    "schema_version": 1,
                    "request_sha256": hashlib.sha256(request.read_bytes()).hexdigest(),
                    "requirements": [
                        {
                            "id": "R1",
                            "statement": "Config owns validation.",
                            "required_terms": ["Config.Validate"],
                            "required_in": ["proposal"],
                        }
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        env = os.environ.copy()
        env["SPPL_REQUEST_FILE"] = str(request)
        env["SPPL_REQUEST_CONTRACT"] = str(contract)
        change_dir = root / "openspec" / "changes" / "demo"
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "init",
                "--change-dir",
                str(change_dir),
                "--change-name",
                "demo",
                "--workflow",
                "full",
            ],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        state_path = change_dir / ".sppl" / "state.yaml"
        state = yaml.safe_load(state_path.read_text(encoding="utf-8"))
        assert Path(state["request"]["artifact"]).read_text(encoding="utf-8") == request.read_text(encoding="utf-8")
        assert Path(state["request"]["contract"]).is_file()
        assert request_contract_errors(state_path, state) == []


def test_locked_request_contract_disables_force_transition() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        request = root / "prompt.md"
        request.write_text("Do not bypass machine gates.\n", encoding="utf-8")
        contract = root / "contract.yaml"
        contract.write_text(
            yaml.safe_dump(
                {
                    "schema_version": 1,
                    "request_sha256": hashlib.sha256(request.read_bytes()).hexdigest(),
                    "force_allowed": False,
                    "requirements": [
                        {
                            "id": "R1",
                            "statement": "Machine gates are mandatory.",
                            "required_terms": ["machine gates"],
                            "required_in": ["proposal"],
                        }
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        env = os.environ.copy()
        env["SPPL_REQUEST_FILE"] = str(request)
        env["SPPL_REQUEST_CONTRACT"] = str(contract)
        change_dir = root / "openspec" / "changes" / "demo"
        initialized = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "init",
                "--change-dir",
                str(change_dir),
                "--change-name",
                "demo",
                "--workflow",
                "full",
            ],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
        )
        assert initialized.returncode == 0, initialized.stdout + initialized.stderr
        state_path = change_dir / ".sppl" / "state.yaml"
        state = yaml.safe_load(state_path.read_text(encoding="utf-8"))
        assert not request_contract_force_allowed(state_path, state)

        forced = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "set-phase",
                "--state",
                str(state_path),
                "--to",
                "design",
                "--force-with-reason",
                "agent fabricated confirmation",
                "--user-confirmed",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert forced.returncode != 0
        assert "force_allowed=false" in forced.stderr, forced.stderr

        copied_contract = Path(state["request"]["contract"])
        copied_contract.write_text(
            copied_contract.read_text(encoding="utf-8").replace(
                "force_allowed: false",
                "force_allowed: true",
            ),
            encoding="utf-8",
        )
        assert not request_contract_force_allowed(state_path, state)


def test_archive_done_cannot_be_forced() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        change_dir = root / "openspec" / "changes" / "demo"
        initialized = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "init",
                "--change-dir",
                str(change_dir),
                "--change-name",
                "demo",
                "--workflow",
                "hotfix",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert initialized.returncode == 0, initialized.stdout + initialized.stderr
        state_path = change_dir / ".sppl" / "state.yaml"
        state = yaml.safe_load(state_path.read_text(encoding="utf-8"))
        state["phase"] = "archive"
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")

        forced = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "set-phase",
                "--state",
                str(state_path),
                "--to",
                "done",
                "--force-with-reason",
                "skip failed archive",
                "--user-confirmed",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert forced.returncode != 0
        assert "non-waivable" in forced.stderr, forced.stderr


def test_openspec_failure_lines_surface_delta_issue() -> None:
    result = subprocess.CompletedProcess(
        ["openspec", "validate"],
        1,
        json.dumps(
            {
                "items": [
                    {
                        "issues": [
                            {
                                "level": "ERROR",
                                "message": "Change must have at least one delta.",
                            }
                        ]
                    }
                ]
            }
        ),
        "",
    )
    assert _failure_lines(result) == [
        "ERROR: Change must have at least one delta."
    ]


def test_prepare_handoff_lock_accepts_headings_without_false_drift() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / ".git").mkdir()
        state_path, state = _fixture(root)
        change_dir = state_path.parent.parent
        tasks = change_dir / "tasks.md"
        tasks.write_text(
            "# Work\n\n- [ ] T1 first task\n- [ ] T2: second task\n",
            encoding="utf-8",
        )
        assert tasks_md_scope_task_ids(tasks.read_text(encoding="utf-8")) == ["T1", "T2"]
        state["artifacts"]["tasks"] = tasks.as_posix()
        state["artifacts"]["design_snapshot"] = None
        trace = state_path.parent / "trace.jsonl"
        trace.write_text(
            '{"event":"evidence_added","phase":"design","type":"sppl-handoff"}\n',
            encoding="utf-8",
        )
        state["artifacts"]["trace"] = trace.as_posix()
        source = summarize_source(tasks, root, change_dir)
        assert source["scope_sha256"] != source["subset_scope_sha256"]
        handoff = state_path.parent / "handoff" / "design-context.json"
        handoff.parent.mkdir(parents=True)
        recorded = context_hash([source])
        handoff.write_text(
            json.dumps(
                {"context_hash": recorded, "sources": [source]},
                indent=2,
            ),
            encoding="utf-8",
        )
        state["handoff"] = {
            "design_context": handoff.as_posix(),
            "hash": recorded,
            "generated_at": "2026-06-14T00:00:00Z",
        }
        errors = handoff_lock_errors(
            state_path,
            state,
            tasks_scope_normalized=True,
        )
        assert errors == [], errors


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )


def test_evidence_command_records_report_and_survives_metadata_commit() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _git(root, "init")
        _git(root, "config", "user.email", "sppl@example.test")
        _git(root, "config", "user.name", "SPPL Test")
        state_path, state = _fixture(root)
        state["phase"] = "build"
        state["artifacts"]["trace"] = (state_path.parent / "trace.jsonl").as_posix()
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        (state_path.parent / "trace.jsonl").write_text("", encoding="utf-8")

        code = (
            "import json; "
            "print(json.dumps({'summary':{'total':1,'passed':1,'failed':0,'skipped':0}}))"
        )
        command = [sys.executable, "-c", code]
        command_text = shlex.join(command)
        task_gates = Path(state["artifacts"]["task_gates"])
        task_gates.write_text(
            yaml.safe_dump(
                {
                    "tasks": [
                        {
                            "id": "T1",
                            "description": "Run contract test",
                            "required_evidence": [
                                {"type": "test", "command": command_text}
                            ],
                            "completion_rule": "all_evidence_present",
                        }
                    ],
                    "task_results": [],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        _git(root, "add", ".")
        committed = _git(root, "commit", "-m", "fixture")
        assert committed.returncode == 0, committed.stderr

        output = "openspec/changes/demo/.sppl/evidence/T1.json"
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "evidence",
                "run",
                "--state",
                str(state_path),
                "--task-id",
                "T1",
                "--type",
                "test",
                "--format",
                "pytest-json",
                "--output",
                output,
                "--mark-pass",
                "--",
                *command,
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        data = yaml.safe_load(task_gates.read_text(encoding="utf-8"))
        evidence = data["task_results"][0]["evidence"][0]
        assert evidence["output_ref"] == output
        assert evidence["sha256"] == hashlib.sha256((root / output).read_bytes()).hexdigest()
        assert fresh_test_evidence_errors(
            state,
            state_path=state_path,
            project_root=root,
        ) == []

        _git(root, "add", "openspec")
        metadata_commit = _git(root, "commit", "-m", "record workflow metadata")
        assert metadata_commit.returncode == 0, metadata_commit.stderr
        assert fresh_test_evidence_errors(
            state,
            state_path=state_path,
            project_root=root,
        ) == []


def test_openspec_windows_shim_and_native_delta_format() -> None:
    invocation = _native_openspec_invocation(
        ["openspec", "validate", "demo"],
        r"C:\Tools\openspec.CMD",
        os_name="nt",
    )
    assert invocation[:4] == ["cmd.exe", "/d", "/s", "/c"], invocation
    assert "openspec.CMD" in invocation[4]
    assert "validate demo" in invocation[4]

    with tempfile.TemporaryDirectory() as td:
        spec = Path(td) / "spec.md"
        spec.write_text(
            "## ADDED Requirements\n\n"
            "### Requirement: [R1] Config validation\n\n"
            "Config MUST expose `Config.Validate() error`.\n\n"
            "#### Scenario: Invalid config\n\n"
            "- Given invalid config\n"
            "- When validation runs\n"
            "- Then an error is returned\n",
            encoding="utf-8",
        )
        assert _lint_delta_file(spec) == []


def test_go_test_json_is_rejected_before_execution_without_json_flag() -> None:
    assert _command_format_error(
        ["go", "test", "./apps/gamesvr/internal/conf/..."],
        "go-test-json",
    )
    assert _command_format_error(
        ["go", "test", "-json", "./apps/gamesvr/internal/conf/..."],
        "go-test-json",
    ) is None


def test_evidence_mismatch_lists_expected_candidates() -> None:
    message = _mismatch_message(
        "T1",
        "test",
        "command",
        "go test ./...",
        [
            {"type": "test", "command": "go test -json ./apps/gamesvr/..."},
            {"type": "file", "path": "apps/gamesvr/config.go"},
        ],
    )
    assert "expected one of" in message
    assert "go test -json ./apps/gamesvr/..." in message


def test_review_assemble_generates_reports_trace_and_is_idempotent() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _git(root, "init")
        state_path, state = _fixture(root)
        state["phase"] = "verify"
        state["artifacts"]["trace"] = (state_path.parent / "trace.jsonl").as_posix()
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        trace_path = state_path.parent / "trace.jsonl"
        trace_path.write_text(
            json.dumps(
                {
                    "ts": "2026-06-14T00:00:00Z",
                    "phase": "verify",
                    "event": "phase_enter",
                    "actor": "main",
                }
            )
            + "\n",
            encoding="utf-8",
        )
        task_gates = Path(state["artifacts"]["task_gates"])
        task_gates.write_text(
            yaml.safe_dump(
                {
                    "tasks": [
                        {
                            "id": "T1",
                            "description": "Verify behavior",
                            "required_evidence": [
                                {"type": "test", "command": "go test -json ./..."}
                            ],
                            "completion_rule": "all_evidence_present",
                        }
                    ],
                    "task_results": [
                        {
                            "id": "T1",
                            "status": "pass",
                            "evidence": [
                                {
                                    "type": "test",
                                    "level": "verified",
                                    "command": "go test -json ./...",
                                    "result": "pass",
                                    "output_ref": "result.json",
                                }
                            ],
                        }
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        raw_text = (
            "# Review\n\n"
            "| priority | severity | area | finding | evidence | required_action |\n"
            "|---|---|---|---|---|---|\n"
            "| P3 | NIT | none | no blocking finding | - | - |\n"
        )
        for relative in (
            ".sppl/subagents/openspec-conformance-checker.md",
            ".sppl/subagents/test-auditor.md",
            ".sppl/subagents/correctness-reviewer.md",
            ".sppl/subagents/maintainability-reviewer.md",
        ):
            path = state_path.parent.parent / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(raw_text, encoding="utf-8")

        command = [
            sys.executable,
            str(SCRIPTS / "sppl.py"),
            "review",
            "assemble",
            "--state",
            str(state_path),
        ]
        first = subprocess.run(command, cwd=root, capture_output=True, text=True)
        assert first.returncode == 0, first.stdout + first.stderr
        second = subprocess.run(command, cwd=root, capture_output=True, text=True)
        assert second.returncode == 0, second.stdout + second.stderr

        updated_state = yaml.safe_load(state_path.read_text(encoding="utf-8"))
        for key in (
            "verification_report",
            "review_report",
            "maintainability_report",
        ):
            assert updated_state["artifacts"][key]
            assert (root / updated_state["artifacts"][key]).is_file()
        verification = (state_path.parent.parent / "verification-report.md").read_text(
            encoding="utf-8"
        )
        assert "## Testing Summary" in verification
        assert "## Verify Decision" in verification
        assert "go test -json ./..." in verification

        events = [
            json.loads(line)
            for line in trace_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert sum(event.get("type") == "spec-conformance" for event in events) == 1
        assert sum(event.get("type") == "test-audit" for event in events) == 1
        assert sum(event.get("type") == "correctness-review" for event in events) == 1
        assert sum(event.get("type") == "maintainability-review" for event in events) == 1
        correctness_loop = next(
            index
            for index, event in enumerate(events)
            if event.get("event") == "review_loop"
            and event.get("kind") == "correctness"
        )
        correctness_evidence = next(
            index
            for index, event in enumerate(events)
            if event.get("type") == "correctness-review"
        )
        assert correctness_loop < correctness_evidence


def test_review_collect_ignores_positive_observations_mislabeled_as_findings() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        state_path, state = _fixture(root)
        source = state_path.parent / "subagents" / "correctness-reviewer.md"
        source.write_text(
            "# Review\n\n"
            "| priority | severity | area | finding | evidence | required_action |\n"
            "|---|---|---|---|---|---|\n"
            "| P0 | BLOCKER | load | Load validates correctly | code is correct | Fixed |\n"
            "| P1 | GAP | convention | No glossary violations found | N/A | No action required - accepted |\n"
            "| P1 | GAP | coverage | Invalid config path is untested | missing test | Add invalid-path test |\n",
            encoding="utf-8",
        )

        findings = collect_review_findings(state_path, state)
        assert len(findings) == 1, findings
        assert findings[0]["finding"] == "Invalid config path is untested"
        assert findings[0]["priority"] == "P1"
        assert findings[0]["severity"] == "GAP"


def test_observed_evidence_command_records_file_diff_and_command() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _git(root, "init")
        _git(root, "config", "user.email", "sppl@example.test")
        _git(root, "config", "user.name", "SPPL Test")
        state_path, state = _fixture(root)
        state["phase"] = "build"
        state["artifacts"]["trace"] = (state_path.parent / "trace.jsonl").as_posix()
        state["change"] = {"base_ref": None}
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        (state_path.parent / "trace.jsonl").write_text("", encoding="utf-8")

        implementation = root / "src" / "config.txt"
        implementation.parent.mkdir(parents=True)
        implementation.write_text("before\n", encoding="utf-8")
        task_gates = Path(state["artifacts"]["task_gates"])
        command = [sys.executable, "-c", "print('ok')"]
        command_text = shlex.join(command)
        task_gates.write_text(
            yaml.safe_dump(
                {
                    "tasks": [
                        {
                            "id": "T1",
                            "description": "Observe file",
                            "required_evidence": [{"type": "file", "path": "src/config.txt"}],
                            "completion_rule": "all_evidence_present",
                        },
                        {
                            "id": "T2",
                            "description": "Observe diff",
                            "required_evidence": [{"type": "diff", "path": "src/config.txt"}],
                            "completion_rule": "all_evidence_present",
                        },
                        {
                            "id": "T3",
                            "description": "Observe command",
                            "required_evidence": [{"type": "command", "command": command_text}],
                            "completion_rule": "all_evidence_present",
                        },
                    ],
                    "task_results": [],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        _git(root, "add", ".")
        assert _git(root, "commit", "-m", "baseline").returncode == 0
        base_ref = _git(root, "rev-parse", "HEAD").stdout.strip()
        state["change"]["base_ref"] = base_ref
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        _git(root, "add", "openspec")
        assert _git(root, "commit", "-m", "record base ref").returncode == 0

        implementation.write_text("after\n", encoding="utf-8")
        _git(root, "add", "src/config.txt")
        assert _git(root, "commit", "-m", "implementation").returncode == 0

        common = [
            sys.executable,
            str(SCRIPTS / "sppl.py"),
            "evidence",
            "observe",
            "--state",
            str(state_path),
        ]
        commands = [
            [*common, "--task-id", "T1", "--type", "file", "--path", "src/config.txt", "--mark-pass"],
            [*common, "--task-id", "T2", "--type", "diff", "--path", "src/config.txt", "--mark-pass"],
            [*common, "--task-id", "T3", "--type", "command", "--mark-pass", "--", *command],
        ]
        for observe_command in commands:
            result = subprocess.run(
                observe_command,
                cwd=root,
                capture_output=True,
                text=True,
            )
            assert result.returncode == 0, result.stdout + result.stderr

        data = yaml.safe_load(task_gates.read_text(encoding="utf-8"))
        assert [item["status"] for item in data["task_results"]] == ["pass", "pass", "pass"]
        evidence = {
            item["id"]: item["evidence"][0]
            for item in data["task_results"]
        }
        assert evidence["T1"]["command"] == "git show HEAD:src/config.txt"
        assert evidence["T2"]["command"] == f"git diff {base_ref}..HEAD -- src/config.txt"
        assert evidence["T3"]["command"] == command_text
        trace = (state_path.parent / "trace.jsonl").read_text(encoding="utf-8")
        assert trace.count('"event": "command_run"') == 3


def test_observed_evidence_supports_submodule_file_and_diff() -> None:
    with tempfile.TemporaryDirectory() as td:
        workspace = Path(td)
        source = workspace / "proto-source"
        root = workspace / "super"
        source.mkdir()
        root.mkdir()

        _git(source, "init")
        _git(source, "config", "user.email", "sppl@example.test")
        _git(source, "config", "user.name", "SPPL Test")
        proto = source / "proto" / "ss_gamesvr.proto"
        proto.parent.mkdir(parents=True)
        proto.write_text("syntax = \"proto3\";\nmessage Before {}\n", encoding="utf-8")
        _git(source, "add", ".")
        assert _git(source, "commit", "-m", "proto baseline").returncode == 0

        _git(root, "init")
        _git(root, "config", "user.email", "sppl@example.test")
        _git(root, "config", "user.name", "SPPL Test")
        added = subprocess.run(
            [
                "git",
                "-c",
                "protocol.file.allow=always",
                "submodule",
                "add",
                str(source),
                "shared/SAProto",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert added.returncode == 0, added.stdout + added.stderr

        state_path, state = _fixture(root)
        state["phase"] = "build"
        state["artifacts"]["trace"] = (state_path.parent / "trace.jsonl").as_posix()
        state["change"] = {"base_ref": None}
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        (state_path.parent / "trace.jsonl").write_text("", encoding="utf-8")

        evidence_path = "shared/SAProto/proto/ss_gamesvr.proto"
        task_gates = Path(state["artifacts"]["task_gates"])
        task_gates.write_text(
            yaml.safe_dump(
                {
                    "tasks": [
                        {
                            "id": "T1",
                            "description": "Observe submodule file",
                            "required_evidence": [{"type": "file", "path": evidence_path}],
                            "completion_rule": "all_evidence_present",
                        },
                        {
                            "id": "T2",
                            "description": "Observe submodule diff",
                            "required_evidence": [{"type": "diff", "path": evidence_path}],
                            "completion_rule": "all_evidence_present",
                        },
                    ],
                    "task_results": [],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        _git(root, "add", ".")
        assert _git(root, "commit", "-m", "super baseline").returncode == 0
        base_ref = _git(root, "rev-parse", "HEAD").stdout.strip()
        base_gitlink = _git(root, "rev-parse", "HEAD:shared/SAProto").stdout.strip()
        state["change"]["base_ref"] = base_ref
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")
        _git(root, "add", "openspec")
        assert _git(root, "commit", "-m", "record base ref").returncode == 0

        submodule = root / "shared" / "SAProto"
        _git(submodule, "config", "user.email", "sppl@example.test")
        _git(submodule, "config", "user.name", "SPPL Test")
        (submodule / "proto" / "ss_gamesvr.proto").write_text(
            "syntax = \"proto3\";\nmessage After {}\n",
            encoding="utf-8",
        )
        _git(submodule, "add", ".")
        assert _git(submodule, "commit", "-m", "proto update").returncode == 0
        head_gitlink = _git(submodule, "rev-parse", "HEAD").stdout.strip()
        _git(root, "add", "shared/SAProto")
        assert _git(root, "commit", "-m", "update proto submodule").returncode == 0

        common = [
            sys.executable,
            str(SCRIPTS / "sppl.py"),
            "evidence",
            "observe",
            "--state",
            str(state_path),
        ]
        for task_id, evidence_type in (("T1", "file"), ("T2", "diff")):
            result = subprocess.run(
                [
                    *common,
                    "--task-id",
                    task_id,
                    "--type",
                    evidence_type,
                    "--path",
                    evidence_path,
                    "--mark-pass",
                ],
                cwd=root,
                capture_output=True,
                text=True,
            )
            assert result.returncode == 0, result.stdout + result.stderr

        data = yaml.safe_load(task_gates.read_text(encoding="utf-8"))
        evidence = {
            item["id"]: item["evidence"][0]
            for item in data["task_results"]
        }
        assert evidence["T1"]["command"] == (
            f"git -C shared/SAProto show {head_gitlink}:proto/ss_gamesvr.proto"
        )
        assert evidence["T1"]["submodule"] == "shared/SAProto"
        assert evidence["T1"]["submodule_head_ref"] == head_gitlink
        assert evidence["T2"]["command"] == (
            f"git -C shared/SAProto diff {base_gitlink}..{head_gitlink} -- proto/ss_gamesvr.proto"
        )
        assert evidence["T2"]["submodule_base_ref"] == base_gitlink
        assert evidence["T2"]["submodule_head_ref"] == head_gitlink


def test_state_validate_reports_schema_errors_without_traceback() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        invalid = root / "task-gates.yaml"
        invalid.write_text(
            yaml.safe_dump(
                {
                    "tasks": [
                        {
                            "id": "T1",
                            "description": "missing evidence contract",
                            "required_evidence": [],
                            "completion_rule": "all_evidence_present",
                        }
                    ]
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "validate",
                "--file",
                str(invalid),
                "--schema",
                str(ROOT / "skills" / "sppl" / "schemas" / "task-gates-yaml.schema.json"),
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        combined = result.stdout + result.stderr
        assert result.returncode != 0
        assert "validate FAILED" in combined
        assert "$.tasks[0].required_evidence" in combined
        assert "Traceback" not in combined


def test_artifact_scaffold_outputs_schema_valid_drafts_but_gates_todos() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _git(root, "init")
        _git(root, "config", "user.email", "sppl@example.test")
        _git(root, "config", "user.name", "SPPL Test")
        state_path, state = _fixture(root)
        state["change"] = {"name": "demo"}
        state["configuration"] = {"status": "confirmed"}
        state["verification"] = {"e2e": {"required": False, "reason": "No external E2E for scaffold test"}}
        state_path.write_text(yaml.safe_dump(state, sort_keys=False), encoding="utf-8")

        design = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "artifact",
                "design-snapshot",
                "--state",
                str(state_path),
                "--update-state",
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert design.returncode == 0, design.stdout + design.stderr
        updated = yaml.safe_load(state_path.read_text(encoding="utf-8"))
        snapshot = root / updated["artifacts"]["design_snapshot"]
        assert snapshot.is_file()

        validate_snapshot = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "validate",
                "--file",
                str(snapshot),
                "--schema",
                str(ROOT / "skills" / "sppl" / "schemas" / "design-snapshot-yaml.schema.json"),
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert validate_snapshot.returncode == 0, validate_snapshot.stdout + validate_snapshot.stderr
        design_errors = _design_snapshot_errors(state_path, updated)
        assert any("SPPL_TODO" in error for error in design_errors), design_errors

        task_gates = Path(updated["artifacts"]["task_gates"])
        task_gates.write_text(
            yaml.safe_dump(
                {
                    "tasks": [
                        {
                            "id": "T1",
                            "description": "Implement demo",
                            "required_evidence": [{"type": "file", "path": "src/demo.go"}],
                            "completion_rule": "all_evidence_present",
                        }
                    ],
                    "task_results": [],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        patterns = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "artifact",
                "patterns",
                "--state",
                str(state_path),
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert patterns.returncode == 0, patterns.stdout + patterns.stderr
        validate_task_gates = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "sppl.py"),
                "state",
                "validate",
                "--file",
                str(task_gates),
                "--schema",
                str(ROOT / "skills" / "sppl" / "schemas" / "task-gates-yaml.schema.json"),
            ],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert validate_task_gates.returncode == 0, validate_task_gates.stdout + validate_task_gates.stderr
        pattern_errors = pattern_map_errors(state_path, updated)
        assert any("SPPL_TODO" in error for error in pattern_errors), pattern_errors


def main() -> int:
    tests = [
        test_gap_cannot_be_accepted,
        test_non_goal_requires_user_confirmation_and_locked_reference,
        test_required_tests_need_matching_verified_evidence,
        test_full_workflow_project_gates_fail_closed,
        test_python_runtime_contract_guard,
        test_state_init_imports_benchmark_request_and_model,
        test_locked_request_contract_blocks_api_rewrite,
        test_locked_request_contract_blocks_planned_and_changed_scope_expansion,
        test_state_init_binds_external_request_contract,
        test_locked_request_contract_disables_force_transition,
        test_archive_done_cannot_be_forced,
        test_openspec_failure_lines_surface_delta_issue,
        test_prepare_handoff_lock_accepts_headings_without_false_drift,
        test_evidence_command_records_report_and_survives_metadata_commit,
        test_openspec_windows_shim_and_native_delta_format,
        test_go_test_json_is_rejected_before_execution_without_json_flag,
        test_evidence_mismatch_lists_expected_candidates,
        test_review_assemble_generates_reports_trace_and_is_idempotent,
        test_review_collect_ignores_positive_observations_mislabeled_as_findings,
        test_observed_evidence_command_records_file_diff_and_command,
        test_observed_evidence_supports_submodule_file_and_diff,
        test_state_validate_reports_schema_errors_without_traceback,
        test_artifact_scaffold_outputs_schema_valid_drafts_but_gates_todos,
    ]
    for test in tests:
        test()
    print(f"SPPL blocking regressions OK ({len(tests)} tests)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
