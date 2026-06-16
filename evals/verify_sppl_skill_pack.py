#!/usr/bin/env python3
"""Verify SPPL skill pack structure."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

REQUIRED_SKILLS = [
    "sppl",
    "sppl-open",
    "sppl-design",
    "sppl-prepare",
    "sppl-build",
    "sppl-verify",
    "sppl-archive",
    "sppl-hotfix",
    "sppl-tweak",
]

REQUIRED_REFERENCE_DOCS = [
    "state-schema.md",
    "evidence-contract.md",
    "review-policy.md",
    "trace-events.md",
    "layered-inquiry.md",
    "delegation-policy.md",
    "verify-agent-mapping.md",
    "codebase-map-contract.md",
    "map-codebase.md",
    "pattern-map-contract.md",
    "orchestration-policy.md",
]

REQUIRED_SCHEMAS = [
    "sppl-yaml.schema.json",
    "design-snapshot-yaml.schema.json",
    "task-gates-yaml.schema.json",
    "project-gates-yaml.schema.json",
    "baseline-snapshot-yaml.schema.json",
    "run-summary-yaml.schema.json",
    "scorecard-yaml.schema.json",
    "codebase-manifest-yaml.schema.json",
    "build-checkpoint-yaml.schema.json",
    "request-contract-yaml.schema.json",
]

REQUIRED_SCRIPTS = [
    "_yaml_io.py",
    "_handoff.py",
    "_schema_validate.py",
    "_test_report.py",
    "_request_contract.py",
    "_preconditions.py",
    "_architecture.py",
    "_assembly.py",
    "_review.py",
    "_patterns.py",
    "sppl.py",
    "sppl_state.py",
    "sppl_guard.py",
    "sppl_build_exit.py",
    "sppl_verify_exit.py",
    "sppl_review.py",
    "sppl_evidence.py",
    "sppl_doctor.py",
    "sppl_handoff.py",
    "sppl_audit.py",
    "sppl_summary.py",
    "sppl_score.py",
    "sppl_artifact.py",
    "sppl_codebase.py",
    "sppl_status.py",
]

REQUIRED_AGENTS = [
    "sppl-codebase-mapper.md",
    "sppl-pattern-mapper.md",
]

REQUIRED_TEMPLATES = [
    "patterns.md",
    "codebase/STACK.md",
    "codebase/INTEGRATIONS.md",
    "codebase/ARCHITECTURE.md",
    "codebase/STRUCTURE.md",
    "codebase/CONVENTIONS.md",
    "codebase/TESTING.md",
    "codebase/CONCERNS.md",
]


def assert_contains(path: Path, token: str) -> None:
    text = path.read_text(encoding="utf-8")
    if token not in text:
        raise AssertionError(f"{path} missing {token!r}")


def contains_any(text: str, tokens: tuple[str, ...]) -> bool:
    return any(token in text for token in tokens)


def main() -> int:
    for skill in REQUIRED_SKILLS:
        if skill == "sppl":
            path = Path("skills") / "sppl" / "SKILL.md"
        else:
            path = Path("skills") / "sppl" / "phases" / skill / "SKILL.md"
        if not path.exists():
            raise AssertionError(f"missing {path}")
        text = path.read_text(encoding="utf-8")
        if not text.startswith(f"---\nname: {skill}\n"):
            raise AssertionError(f"bad frontmatter: {path}")
        if not contains_any(text, ("description: Use when", "description: 当", "description: 在")):
            raise AssertionError(f"description must declare trigger conditions: {path}")
        if skill != "sppl" and "SPPL" not in text:
            raise AssertionError(
                f"{path}: subskill description must declare SPPL phase/workflow context"
            )
        if not contains_any(text, ("Red Flags", "危险信号", "停止条件")):
            raise AssertionError(f"missing risk/stop section: {path}")
        if skill != "sppl" and not contains_any(text, ("Common Mistakes", "常见错误", "停止条件")):
            raise AssertionError(f"missing mistake/stop section: {path}")
        # P0-3: subskills describe what to do; pass/fail checks live in guard/set-phase.
        if skill != "sppl" and not contains_any(text, ("## 退出", "## 契约", "## 连续执行")):
            raise AssertionError(f"missing phase closeout or workflow contract section: {path}")
        # P0-2: shared resources must be referenced by absolute repo paths;
        # bare `reference/...`, `schemas/...`, `scripts/...` in backticks are
        # ambiguous outside of skills/sppl/.
        for ambiguous in ("`reference/", "`schemas/", "`scripts/"):
            if ambiguous in text:
                raise AssertionError(
                    f"{path}: ambiguous shared path {ambiguous!r}; "
                    f"use 'skills/sppl/...' absolute path instead"
                )

    # P0-1: router must declare composition rules so other skills know they
    # are helpers, not workflow controllers.
    router = Path("skills/sppl/SKILL.md").read_text(encoding="utf-8")
    if not contains_any(router, ("## Skill Composition Rules", "### 技能组合", "## 技能组合")):
        raise AssertionError(
            "skills/sppl/SKILL.md: missing skill composition rules section"
        )

    # CHANGELOG must exist and be non-empty so agents and reviewers can trace
    # contract changes across versions.
    changelog = Path("skills/sppl/CHANGELOG.md")
    if not changelog.exists():
        raise AssertionError(f"missing {changelog}")
    changelog_text = changelog.read_text(encoding="utf-8")
    if "# SPPL Changelog" not in changelog_text:
        raise AssertionError(f"{changelog}: missing '# SPPL Changelog' heading")
    if "## [0.1.0]" not in changelog_text:
        raise AssertionError(f"{changelog}: must record the 0.1.0 baseline release")
    if "Unreleased (target 0.2.0)" in changelog_text:
        raise AssertionError(
            f"{changelog}: do not accumulate incremental releases under target 0.2.0"
        )
    release_versions = re.findall(
        r"^## \[?(\d+\.\d+\.\d+)\]?",
        changelog_text,
        flags=re.MULTILINE,
    )
    manifest = yaml.safe_load(
        Path("skills/sppl/manifest.yaml").read_text(encoding="utf-8")
    )
    if not release_versions or manifest.get("version") != release_versions[0]:
        raise AssertionError(
            "skills/sppl/manifest.yaml version must match the latest CHANGELOG release"
        )

    p1_tests = Path("skills/sppl/evals/test_sppl_state_p1.py")
    if not p1_tests.exists():
        raise AssertionError(f"missing {p1_tests}")
    e2e_tests = Path("skills/sppl/evals/test_sppl_workflows_e2e.py")
    if not e2e_tests.exists():
        raise AssertionError(f"missing {e2e_tests}")

    for name in REQUIRED_REFERENCE_DOCS:
        path = Path("skills/sppl/reference") / name
        if not path.exists():
            raise AssertionError(f"missing {path}")

    for name in REQUIRED_SCHEMAS:
        path = Path("skills/sppl/schemas") / name
        if not path.exists():
            raise AssertionError(f"missing {path}")
        schema = json.loads(path.read_text(encoding="utf-8"))
        if "$schema" not in schema or "title" not in schema:
            raise AssertionError(f"schema missing required metadata: {path}")

    for name in REQUIRED_SCRIPTS:
        path = Path("skills/sppl/scripts") / name
        if not path.exists():
            raise AssertionError(f"missing {path}")

    for name in REQUIRED_AGENTS:
        path = Path("skills/sppl/agents") / name
        if not path.is_file():
            raise AssertionError(f"missing {path}")
        if not path.read_text(encoding="utf-8").startswith("---\nname: sppl-"):
            raise AssertionError(f"bad agent frontmatter: {path}")
    if list(Path("skills/sppl/agents").rglob("SKILL.md")):
        raise AssertionError("SPPL agents must be flat .md files, not nested skills")

    for name in REQUIRED_TEMPLATES:
        path = Path("skills/sppl/templates") / name
        if not path.is_file():
            raise AssertionError(f"missing {path}")
    assert_contains(Path("skills/sppl/THIRD_PARTY_NOTICES.md"), "GSD Core")

    assert_contains(Path("skills/sppl/reference/state-schema.md"), "workflow: full")
    assert_contains(Path("skills/sppl/reference/state-schema.md"), "clarifications")
    assert_contains(Path("skills/sppl/reference/evidence-contract.md"), "task_results")
    assert_contains(Path("skills/sppl/reference/review-policy.md"), "Failure Routing")
    assert_contains(Path("skills/sppl/reference/trace-events.md"), "task_recovered")
    assert_contains(Path("skills/sppl/reference/trace-events.md"), "clarification_needed")
    assert_contains(Path("skills/sppl/reference/layered-inquiry.md"), "L0")
    assert_contains(Path("skills/sppl/reference/layered-inquiry.md"), "L5")
    assert_contains(Path("skills/sppl/reference/layered-inquiry.md"), "requires closed items for `L0` through `L5`")
    assert_contains(Path("skills/sppl/reference/delegation-policy.md"), "MUST delegate")
    assert_contains(Path("skills/sppl/reference/delegation-policy.md"), "MUST NOT hand-write")
    assert_contains(Path("skills/sppl/reference/delegation-policy.md"), "Hard Gates")
    assert_contains(Path("skills/sppl/reference/delegation-policy.md"), "sppl-handoff")
    assert_contains(Path("skills/sppl/reference/orchestration-policy.md"), "only writer")
    assert_contains(Path("skills/sppl/reference/pattern-map-contract.md"), "pattern_map.sha256")
    assert_contains(Path("skills/sppl/reference/codebase-map-contract.md"), "reuse-with-code-drift")
    assert_contains(Path("skills/sppl/SKILL.md"), "skills/sppl/scripts/sppl.py")
    assert_contains(Path("skills/sppl/SKILL.md"), "返回 Workflow 选择")
    assert_contains(Path("skills/sppl/SKILL.md"), "`hotfix` 调用 `sppl-hotfix`")
    assert_contains(Path("skills/sppl/SKILL.md"), "`tweak` 调用 `sppl-tweak`")
    if not contains_any(router, ("Runtime Requirement", "运行时契约", "工具契约")):
        raise AssertionError("skills/sppl/SKILL.md: missing runtime/tool contract section")
    assert_contains(Path("skills/sppl/scripts/sppl.py"), "REQUIRED = (3, 10)")
    assert_contains(Path("skills/sppl/scripts/sppl.py"), "SPPL_PYTHON")
    assert_contains(Path("skills/sppl/scripts/_yaml_io.py"), "TRACE_EVENTS")

    assert_contains(Path("skills/sppl/scripts/_yaml_io.py"), "task_failed")
    assert_contains(Path("skills/sppl/scripts/_yaml_io.py"), "clarification_needed")

    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "set-phase")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "def cmd_init")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "advance")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "--force-with-reason")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "--user-confirmed")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "force_allowed=false")
    assert_contains(Path("skills/sppl/schemas/request-contract-yaml.schema.json"), "force_allowed")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "handoff_drift")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "build_exit_pending")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "verify_exit_pending")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "verify_ritual")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "verify_ritual_incomplete_warnings")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "VERIFY_SUBAGENT_ACTORS")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "_verify_subagent_actor_errors")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "VERIFY_SUBAGENT_ARTIFACTS")
    assert_contains(Path("skills/sppl/reference/verify-agent-mapping.md"), ".sppl/subagents/correctness-reviewer.md")
    assert_contains(Path("skills/sppl/reference/verify-agent-mapping.md"), "subagent:openspec-conformance-checker")
    assert_contains(Path("skills/sppl/phases/sppl-verify/SKILL.md"), "主 agent 不得自审")
    assert_contains(Path("skills/sppl/phases/sppl-verify/SKILL.md"), "verify-agent-mapping.md")
    assert_contains(Path("skills/sppl/phases/sppl-verify/SKILL.md"), "review-policy.md")
    assert_contains(Path("skills/sppl/reference/verify-agent-mapping.md"), "verify-agents.yaml")
    assert_contains(Path("skills/sppl/reference/verify-agent-mapping.md"), "TeamList")
    assert_contains(Path("skills/sppl/reference/verify-agent-mapping.md"), "AgentList")
    assert_contains(Path("skills/sppl/reference/verify-agent-mapping.md"), "Trace Recording")
    assert_contains(Path("skills/sppl/reference/review-policy.md"), "Report Templates")
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"verify-exit"')
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"review": "sppl_review.py"')
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "complete_verify_transition")
    assert_contains(Path("skills/sppl/scripts/sppl_review.py"), "review_finding_item_errors")
    assert_contains(Path("skills/sppl/schemas/task-gates-yaml.schema.json"), "review_findings")
    assert_contains(Path("skills/sppl/phases/sppl-verify/SKILL.md"), "verify-exit")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "design_contract_drift")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "design_snapshot_contract_drift_errors")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "DESIGN_CONTRACT_KEYS")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "e2e_snapshot_status=blocked")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "build_exit_pending_assessment")
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"build-exit"')
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "build-exit")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "handoff_drift_details")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "premature_main_spec_warnings")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "openspec_path")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "openspec/changes/<name>/specs/")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "handoff --mode design")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "openspec_path:")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "handoff_drift")
    assert_contains(Path("skills/sppl/SKILL.md"), "--force-with-reason")
    assert_contains(Path("skills/sppl/SKILL.md"), "--user-confirmed")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "rewrite-paths")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "_archive_command_errors")
    assert_contains(Path("skills/sppl/scripts/sppl_archive.py"), "openspec archive")
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"summary": "sppl_summary.py"')
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"artifact": "sppl_artifact.py"')
    assert_contains(Path("skills/sppl/SKILL.md"), "artifact design-snapshot")
    assert_contains(Path("skills/sppl/SKILL.md"), "artifact patterns")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "SPPL_TODO")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "SPPL_TODO")
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"archive": "sppl_archive.py"')
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"openspec": "sppl_openspec.py"')
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"codebase": "sppl_codebase.py"')
    assert_contains(Path("skills/sppl/scripts/sppl.py"), '"status": "sppl_status.py"')
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "def cmd_checkpoint")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "state checkpoint")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "<sppl> status")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "_non_goal_sync_errors")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "## Non-Goals")
    assert_contains(Path("skills/sppl/scripts/sppl_openspec.py"), "def cmd_validate")
    assert_contains(Path("skills/sppl/scripts/sppl_openspec.py"), "OpenSpec command failed with exit code")
    assert_contains(Path("skills/sppl/scripts/_hardening.py"), "tasks.md scope changed")
    assert_contains(Path("skills/sppl/scripts/_hardening.py"), "observed command")
    assert_contains(Path("skills/sppl/schemas/task-gates-yaml.schema.json"), "e2e_test")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "_clarification_errors")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "return_to_design_errors")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "openspec-delegation")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "handoff_lock_errors")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "_design_snapshot_errors")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "_is_closed_e2e_contract_item")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "L4.E2E")
    assert_contains(Path("skills/sppl/scripts/_schema_validate.py"), "shape_validate")
    assert_contains(Path("skills/sppl/scripts/_handoff.py"), "scope_sha256")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "E2E Verification Contract")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "项目已有的库、模块、接口和设计模式")
    assert_contains(Path("skills/sppl/reference/layered-inquiry.md"), "prefer existing project libraries")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "design-snapshot.yaml.e2e")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "type: e2e_test")
    assert_contains(Path("skills/sppl/schemas/design-snapshot-yaml.schema.json"), "execution_standard")
    assert_contains(Path("skills/sppl/schemas/design-snapshot-yaml.schema.json"), "architecture")
    assert_contains(Path("skills/sppl/scripts/sppl_audit.py"), "architecture_build_warnings")
    assert_contains(Path("skills/sppl/scripts/sppl_audit.py"), "pattern_map_errors")
    assert_contains(Path("skills/sppl/reference/architecture-reuse-contract.md"), "existing_patterns_reviewed")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "architecture-reuse-contract.md")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "design-snapshot.yaml")
    assert_contains(Path("skills/sppl/SKILL.md"), "superpowers:verification-before-completion")
    assert_contains(Path("skills/sppl/reference/delegation-policy.md"), "superpowers:verification-before-completion")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "verification-before-completion")
    assert_contains(Path("skills/sppl/phases/sppl-verify/SKILL.md"), "verification-before-completion")
    assert_contains(Path("skills/sppl/phases/sppl-archive/SKILL.md"), "verification-before-completion")
    assert_contains(Path("skills/sppl/scripts/_test_report.py"), "pytest-json")
    assert_contains(Path("skills/sppl/scripts/_test_report.py"), "must be referenced by a pass task")
    assert_contains(Path("skills/sppl/scripts/_test_report.py"), "head_ref is stale")
    assert_contains(Path("skills/sppl/scripts/_test_report.py"), ".sppl-benchmark/")
    assert_contains(Path("skills/sppl/scripts/_assembly.py"), "verified integration_test or e2e_test")
    assert_contains(Path("skills/sppl/scripts/sppl_archive.py"), "_run_strict_audit")
    assert_contains(Path("skills/sppl/scripts/sppl_audit.py"), "--strict")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "design-snapshot.yaml")
    assert_contains(Path("skills/sppl/scripts/sppl_state.py"), "Do not delete it or retry init with --force")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "from _yaml_io import")
    assert_contains(Path("skills/sppl/scripts/sppl_guard.py"), "empty_shell_assessment")
    assert_contains(Path("skills/sppl/scripts/_preconditions.py"), "empty_shell_assessment")
    assert_contains(Path("skills/sppl/scripts/sppl_handoff.py"), "design-context.json")
    assert_contains(Path("skills/sppl/scripts/sppl_handoff.py"), "context_hash")
    assert_contains(Path("skills/sppl/scripts/sppl_handoff.py"), "sppl-handoff")

    assert_contains(Path("skills/sppl/scripts/sppl_doctor.py"), "--check-forbidden")

    assert_contains(Path("skills/sppl/scripts/sppl_doctor.py"), "project-gates")
    assert_contains(Path("skills/sppl/scripts/sppl_score.py"), "sppl-scorecard")
    assert_contains(Path("skills/sppl/scripts/sppl_summary.py"), "run-summary.yaml")
    assert_contains(Path("skills/sppl/scripts/sppl_summary.py"), "workflow_repair_events")
    assert_contains(Path("skills/sppl/scripts/sppl_summary.py"), "archive_recovery_commands")
    assert_contains(Path("skills/sppl/scripts/sppl_summary.py"), ".sppl-benchmark")
    assert_contains(Path("skills/sppl/scripts/sppl_summary.py"), "total_tokens")
    assert_contains(Path("skills/sppl/scripts/sppl_score.py"), "cost.workflow_repair_events")
    assert_contains(Path("skills/sppl/scripts/sppl_score.py"), "cost.total_tokens")
    assert_contains(Path("skills/sppl/schemas/run-summary-yaml.schema.json"), "implementation_commands")
    assert_contains(Path("skills/sppl/schemas/run-summary-yaml.schema.json"), "workflow_repair_events")
    assert_contains(Path("skills/sppl/schemas/run-summary-yaml.schema.json"), "cost_source")
    assert_contains(Path("skills/sppl/schemas/run-summary-yaml.schema.json"), "total_tokens")
    assert_contains(Path("tools/sppl-benchmark/validate_observation_ledger.py"), "validate_entries")
    assert_contains(Path("tools/sppl-benchmark/validate_quality_review.py"), "gamesvr-quality-review")
    assert_contains(Path("tools/sppl-benchmark/doctor_gamesvr_benchmark.py"), "gamesvr-benchmark-doctor")
    assert_contains(Path("tools/sppl-benchmark/doctor_gamesvr_benchmark.py"), "allow-codebase-map-remap")
    assert_contains(Path("tools/sppl-benchmark/doctor_gamesvr_benchmark.py"), "codebase_map_remap.py")
    assert_contains(Path("tools/sppl-benchmark/prepare_gamesvr_full.py"), "run_prepare_doctor")
    assert_contains(Path("tools/sppl-benchmark/prepare_gamesvr_full.py"), "doctor_report")
    assert_contains(Path("tools/sppl-benchmark/check_gamesvr_worktree.py"), "doctor.json")
    assert_contains(Path("tools/sppl-benchmark/codebase_map_remap.py"), "safe-remap")
    assert_contains(Path("tools/sppl-benchmark/codebase_map_remap.py"), "unsafe-remap")
    assert_contains(Path("tools/sppl-benchmark/prepare_gamesvr_full.py"), "safe-remap")
    assert_contains(Path("tools/sppl-benchmark/check_gamesvr_worktree.py"), "validate_worktree")
    assert_contains(Path("tools/sppl-benchmark/collect_gamesvr_result.py"), "clean-holdout-pass")
    assert_contains(Path("tools/sppl-benchmark/collect_gamesvr_result.py"), "invalid-sppl-artifacts")
    assert_contains(Path("tools/sppl-benchmark/collect_gamesvr_result.py"), "scorecard missing_evidence")
    assert_contains(Path("tools/sppl-benchmark/collect_gamesvr_result.py"), "loss-triage.json")
    assert_contains(Path("tools/sppl-benchmark/collect_gamesvr_result.py"), "loss-loop-entry.md")
    assert_contains(Path("tools/sppl-benchmark/collect_gamesvr_result.py"), "quality_dimension_scores")
    assert_contains(Path("tools/sppl-benchmark/finalize_gamesvr_run.py"), "comparison.json")
    assert_contains(Path("tools/sppl-benchmark/finalize_gamesvr_run.py"), "loss-triage.json")
    assert_contains(Path("tools/sppl-benchmark/finalize_gamesvr_run.py"), "loss-loop-entry.md")
    assert_contains(Path("tools/sppl-benchmark/triage_gamesvr_loss.py"), "gamesvr-loss-triage")
    assert_contains(Path("tools/sppl-benchmark/triage_gamesvr_loss.py"), "recommended_next_action")
    assert_contains(Path("tools/sppl-benchmark/triage_gamesvr_loss.py"), "fix-sppl-gate")
    assert_contains(Path("tools/sppl-benchmark/render_gamesvr_loop_entry.py"), "GameSvr SPPL Loss Loop Entry")
    assert_contains(Path("tools/sppl-benchmark/render_gamesvr_loop_entry.py"), "Hypothesis")
    assert_contains(Path("tools/sppl-benchmark/render_gamesvr_loop_entry.py"), "Verification")
    assert_contains(Path("tools/sppl-benchmark/finalize_gamesvr_run.py"), "require-promote")
    assert_contains(Path("tools/sppl-benchmark/run_regression_suite.py"), "sppl-regression-suite")
    assert_contains(Path("tools/sppl-benchmark/run_regression_suite.py"), '"quick"')
    assert_contains(Path("tools/sppl-benchmark/run_regression_suite.py"), '"full"')
    assert_contains(Path("tools/sppl-benchmark/regression_report.py"), "FULL_REQUIRED_STEPS")
    assert_contains(Path("tools/sppl-benchmark/regression_report.py"), "returncode=0")
    assert_contains(Path("tools/sppl-benchmark/regression_report.py"), "workspace_fingerprint")
    assert_contains(Path("tools/sppl-benchmark/regression_report.py"), "fingerprint does not match")
    assert_contains(Path("tools/sppl-benchmark/regression_report.py"), "regression_report_summary")
    assert_contains(Path("tools/sppl-benchmark/prepare_gamesvr_full.py"), "regression_report_summary")
    assert_contains(Path("tools/sppl-benchmark/run_regression_suite.py"), "workspace_fingerprint")
    assert_contains(Path("tools/sppl-benchmark/check_gamesvr_worktree.py"), "regression-report.json")
    assert_contains(Path("tools/sppl-benchmark/prepare_gamesvr_full.py"), "allow-codebase-map-remap")
    assert_contains(Path("tools/sppl-benchmark/compare_gamesvr_results.py"), "gamesvr-benchmark-comparison")
    assert_contains(Path("tools/sppl-benchmark/compare_gamesvr_results.py"), "--baseline-dir")
    assert_contains(Path("tools/sppl-benchmark/compare_gamesvr_results.py"), "*result.json")
    assert_contains(Path("tools/sppl-benchmark/compare_gamesvr_results.py"), "minimum_dimensions")
    assert_contains(Path("tools/sppl-benchmark/compare_gamesvr_results.py"), "quality dimension")
    assert_contains(Path("tools/sppl-benchmark/compare_gamesvr_results.py"), "quality_review.dimensions missing scores")
    assert_contains(Path("tools/sppl-benchmark/compare_gamesvr_results.py"), "invalid JSON")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/baselines/sppl-test2-dpv4-result.json"), "sppl-test2-dpv4")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/baselines/sppl-test5-dpv4-result.json"), "sppl-test5-dpv4")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/proctor-policy.md"), "validate_observation_ledger.py")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/proctor-policy.md"), "check_gamesvr_worktree.py")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/proctor-policy.md"), "collect_gamesvr_result.py")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/proctor-policy.md"), "compare_gamesvr_results.py")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/proctor-policy.md"), "finalize_gamesvr_run.py")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/proctor-policy.md"), "validate_quality_review.py")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/RUNBOOK.md"), "observation-ledger")
    assert_contains(Path("docs/benchmarks/sppl/gamesvr-full-lifecycle/RUNBOOK.md"), "quality-review")
    assert_contains(Path("skills/sppl/schemas/scorecard-yaml.schema.json"), "sppl-scorecard")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "OPSX")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "/opsx:explore")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "openspec new change")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "openspec-delegation")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "已有状态")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "不要 `state init`")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "不要 `--force`")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "不要删除")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "state get")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "guard --state")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "--workflow full")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "跳过步骤 1 和 3")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "部分变更恢复")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "openspec instructions")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "already exists")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "empty_shell: true")
    assert_contains(Path("skills/sppl/SKILL.md"), "empty_shell: true")
    assert_contains(Path("skills/sppl/phases/sppl-open/SKILL.md"), "立即停止本 skill")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "root-cause-eliminated")
    for light_skill in (
        Path("skills/sppl/phases/sppl-hotfix/SKILL.md"),
        Path("skills/sppl/phases/sppl-tweak/SKILL.md"),
    ):
        assert_contains(light_skill, "SPPL_SCRIPT")
        assert_contains(light_skill, ".codebuddy/skills/sppl/scripts/sppl.py")
        assert_contains(light_skill, "不得创建")
        assert_contains(light_skill, "trace.yaml")
        assert_contains(light_skill, "不要 `state init`")
        assert_contains(light_skill, "不要 `--force`")
        assert_contains(light_skill, "不要删除状态文件")
        assert_contains(light_skill, "立即停止本 skill")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "clarifications.md")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "pending")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "brainstorming")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "不要")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "L0")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "每层至少一项")
    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "- [resolved] L0.Q1")

    assert_contains(Path("skills/sppl/phases/sppl-design/SKILL.md"), "L5")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "writing-plans")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "sppl-pattern-mapper")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "clarification_needed")
    assert_contains(Path("skills/sppl/phases/sppl-prepare/SKILL.md"), "立即调用 `sppl-build`，不要停在 prepare")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "tasks.md")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "clarification_needed")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "build_exit_pending")
    assert_contains(Path("skills/sppl/phases/sppl-build/SKILL.md"), "不要停在 build")
    assert_contains(Path("skills/sppl/phases/sppl-verify/SKILL.md"), "clarification_needed")

    assert_contains(Path("skills/sppl/phases/sppl-hotfix/SKILL.md"), "--workflow hotfix")
    assert_contains(Path("skills/sppl/phases/sppl-hotfix/SKILL.md"), "bug-reproduction")
    assert_contains(Path("skills/sppl/phases/sppl-tweak/SKILL.md"), "--workflow tweak")
    assert_contains(Path("skills/sppl/phases/sppl-tweak/SKILL.md"), "no-behavior-change-intent")

    print("SPPL skill pack verification OK")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
