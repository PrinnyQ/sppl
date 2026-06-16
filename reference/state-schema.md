# SPPL State Schema

State lives at `openspec/changes/<name>/.sppl/state.yaml`.

## Workflow Values

- `full`
- `hotfix`
- `tweak`

## Phase Values

Full workflow:

```text
open -> design -> prepare -> build -> verify -> archive -> done
```

Hotfix and tweak:

```text
open -> build -> verify -> archive -> done
```

`done` is terminal and has no gate entry. `gates.archive` is marked `passed` during the `archive -> done` transition.

## Status Values

- `active` — workflow in progress
- `blocked` — paused on a gate or conflict
- `abandoned` — user cancelled
- `merged` — legacy terminal status (implementation branch merged into main)
- `completed` — normal terminal status set atomically on `archive -> done`

`phase=done` may only coexist with `status=completed` or `status=merged`. Use `set-phase`, not `state set`, to mutate `status`.

## Required Top-Level Fields

```yaml
workflow: full
phase: open
status: active
change:
  name: example-change
  created_at: 2026-05-26
  base_ref: null
  primary_model: null
  reviewer_model: null
request:
  artifact: null
  sha256: null
  contract: null
  contract_sha256: null
artifacts:
  proposal: openspec/changes/example-change/proposal.md
  design: openspec/changes/example-change/design.md
  clarifications: openspec/changes/example-change/clarifications.md
  tasks: openspec/changes/example-change/tasks.md

  project_gates: openspec/project-gates.yaml
  design_doc: null
  design_snapshot: openspec/changes/example-change/.sppl/design-snapshot.yaml
  design_review: openspec/changes/example-change/design-review.md
  prepare: null
  verification_guide: null
  task_gates: openspec/changes/example-change/.sppl/task-gates.yaml
  baseline_snapshot: openspec/changes/example-change/.sppl/baseline-snapshot.yaml
  trace: openspec/changes/example-change/.sppl/trace.jsonl
  verification_report: null

  review_report: null
  maintainability_report: null
  run_summary: null
  scorecard: openspec/changes/example-change/.sppl/scorecard.yaml
environment:
  package_manager: null
  build_command: null
  test_command: null
  lint_command: null
  required_services: []
  missing_dependencies: []
  baseline_status: pending
  e2e_snapshot_status: pending
configuration:
  status: pending
  notes: null
verification:
  e2e:
    required: null
    command: null
    reason: null
execution:
  isolation: null
  build_mode: null
  tdd_policy: null
handoff:
  design_context: null
  hash: null
  generated_at: null
review:

  design:
    coverage: pending
    adversarial: pending
    blockers: pending
    reviewer: null
  correctness: required
  maintainability: required
  adversarial: v1.1
  simplification: maintainability-section
  cross_model:
    enabled: false
    reviewer_model: null
gates:
  open: pending
  design: pending
  prepare: pending
  build: pending
  verify: pending
  archive: pending
```

## Artifact Layout

Human-reviewable artifacts remain directly under the change directory:
`proposal.md`, `clarifications.md`, `tasks.md`, `specs/`, `design-review.md`,
`prepare.md`, `verification-guide.md`, and the three final review reports.

SPPL-owned runtime and machine evidence live under
`openspec/changes/<name>/.sppl/`: `state.yaml`, `trace.jsonl`,
`request.md`, `request-contract.yaml`,
`design-snapshot.yaml`, `baseline-snapshot.yaml`, `task-gates.yaml`,
`patterns.md`, `build-checkpoint.yaml`, `handoff/`, `subagents/`,
`openspec/`, `run-summary.yaml`, and `scorecard.yaml`.

Legacy changes with a root `.sppl.yaml` and root machine artifacts remain
readable. New changes must use the compact `.sppl/` layout.

## Delegation and Handoff

OpenSpec/OPSX owns `proposal.md`, `design.md`, `tasks.md`, and delta specs. Superpowers owns brainstorming and plan/execution discipline. SPPL owns state, gates, trace, evidence, `task-gates.yaml`, and run summaries. See `skills/sppl/reference/delegation-policy.md`.

Normal phase advancement requires trace evidence for delegated work:

- When `request.artifact` is configured, every transition verifies its SHA. When
  `request.contract` is configured, design and later transitions also require
  every declared stable requirement ID and `required_terms` to remain present in
  the contract-selected proposal, design document, tasks, and delta specs. An
  optional `allowed_paths` list is immutable with the same contract: design and
  plan artifacts may not reference repository paths outside it, and changed or
  untracked files outside it fail the stage gate. Repository-level `.sppl/`
  runtime artifacts are implicitly allowed. Automated or otherwise
  non-interactive runs set `force_allowed: false`; this machine-disables
  `--force-with-reason` even when an agent supplies `--user-confirmed`.

- `open` exit: `evidence_added type=openspec-delegation` in phase `open`; hotfix/tweak also require `tasks.md` and `task-gates.yaml` before entering build. Hotfix requires `bug-reproduction` or `reproduction-impossible` in phase `open`; tweak requires `no-behavior-change-intent` in phase `open`.
- `design -> prepare`: `evidence_added type=openspec-delegation`, `type=superpowers-brainstorming`, `type=design-coverage-review`, and `type=design-adversarial-review`; plus `configuration.status` resolved, `verification.e2e.required` explicitly set from a closed E2E Verification Contract, `design-snapshot.yaml.e2e` containing level/coverage/environment/execution_standard, `review.design.*` set to `passed/passed/none`, and `review.design.reviewer` recorded.
- `prepare -> build`: `evidence_added type=superpowers-writing-plans` and `type=build-mode-confirmation`; `execution.isolation`, `execution.build_mode`, `execution.tdd_policy`, and `change.base_ref` must be set. Full workflow also requires a schema-valid locked `patterns.md`, matching `pattern_map.sha256`, and valid task assignment references. If e2e is required, `environment.e2e_snapshot_status` must be `pass` or explicitly `blocked`.
- `build -> verify`: full workflow requires `evidence_added type=workspace-isolation-confirmed` in phase `build`, an unchanged pattern-map lock, and `openspec/project-gates.yaml` with explicit `application_assembly.required: true|false`; all workflows require completed `tasks.md`, passing task gates with observed/verified evidence, and at least one successful `command_run` in phase `build` after the latest build entry.
- `verify -> archive`: every declared `test`, `integration_test`, and `e2e_test` requirement needs command-matching verified evidence with a valid machine report, hash, exit code, current HEAD, and timestamp. Full workflow also requires an unchanged pattern-map lock; all workflows require `openspec-validate-pass`, `test-audit`, `verification-pass`, `spec-conformance`, `correctness-review`, and `maintainability-review` in phase `verify`; `verification-pass` is created only by `<sppl> verify-exit` after structured review findings pass. Hotfix also requires `root-cause-eliminated` in phase `build`; tweak also requires `no-behavior-change-confirmed` in phase `verify`; if cross-model is enabled, also requires `review.cross_model.reviewer_model` and `cross-model-review` in phase `verify`.
- `archive -> done`: requires `run-summary.yaml`, `scorecard.yaml`, successful `openspec archive <name> -y`, archived state path under `openspec/changes/archive/`, no stale pre-archive artifact paths, no `--skip-specs` / `--no-validate`, and `implementation-branch-handled` when `execution.isolation` is set.

`handoff.design_context` points to `.sppl/handoff/design-context.json`, generated by `skills/sppl/scripts/sppl_handoff.py`. `handoff.hash` is derived from source paths and SHA256 hashes, so it is stable when source artifacts do not change.

## Clarifications and Layered Inquiry

`artifacts.clarifications` points to `openspec/changes/<name>/clarifications.md`. Full workflow `design -> prepare` requires at least one closed item and no `open` / `pending` items. Each `non-goal` clarification must use a stable id such as `L3.NG1`; the same id must be present in OpenSpec `proposal.md` under `## Non-Goals` and in `design-snapshot.yaml.boundaries.non_goals`.

Layered inquiry items may use ids such as `L0.Q1` or metadata such as `level=L0`. When any layered item is present, levels must progress in order from `L0` to `L5` without skipping prerequisite layers before the highest recorded layer. The layer definitions live in `skills/sppl/reference/layered-inquiry.md`.

## Project Gates

Project gates live at `openspec/project-gates.yaml`:

Full workflows must provide this file and explicitly choose whether application assembly
verification is required. Missing files or omitted `application_assembly` declarations fail
closed.

```yaml
tdd:
  legacy_paths: []
build:
  build_command: null
  test_command: null
  lint_command: null
  required_services: []
e2e:
  required: null
  command: null
  required_services: []
  fixtures: []
config_ownership:
  - pattern: "**/*"
    owner: unknown
    allowed_actions: []
    forbidden_actions: ["invent"]
    required_evidence: []
verify:
  forbidden_files: []
application_assembly:
  required: false
archive:
  push_to_remote: false
```

## Recovery

Run `<sppl> status --root .` after interruption. It discovers active changes and,
when exactly one exists, reports phase, task progress, checkpoint, latest command,
guard blockers, worktree changes, and `next_action`. Multiple active changes require
an explicit `--state <path>` selection.

During build, write `.sppl/build-checkpoint.yaml` only through:

```bash
<sppl> state checkpoint --state <path> --task-id <id> --status <in-progress|blocked|completed>
```

The checkpoint identifies task-internal progress but never overrides `tasks.md`,
`task-gates.yaml`, trace evidence, or phase gates.
