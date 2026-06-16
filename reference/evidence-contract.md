# SPPL Evidence Contract

Task evidence lives in `openspec/changes/<name>/.sppl/task-gates.yaml`.

## Evidence Levels

Every evidence item MUST include a `level` field (P0.4):

| Level | Meaning | Example |
|---|---|---|
| `claimed` | Agent declares it happened | `{type: test, level: claimed, command: "npm test"}` |
| `observed` | System observed the command or skill invocation | `{type: test, level: observed, command: "npm test", exit_code: 0}` |
| `verified` | Parsed machine report + artifact hash + exit code + commit identity all confirmed | `{type: test, level: verified, command: "pytest", format: pytest-json, exit_code: 0, output_ref: "...", sha256: "...", head_ref: "...", collected_at: "..."}` |

Build hard-gate rule: `task_results[].status = pass` requires at least one `observed` or `verified` evidence item. Pure `claimed` evidence cannot satisfy phase transitions. Before `verify → archive`, every declared `test`, `integration_test`, and `e2e_test` requirement must have command-matching `verified` evidence.

## Schema

```yaml
pattern_map:
  path: openspec/changes/example/.sppl/patterns.md
  sha256: 0f4c...
  required: true

tasks:
  - id: T1
    source: openspec/changes/example/tasks.md#1
    description: Implement pipeline state initialization
    pattern_refs: [PM-001]
    required_evidence:
      - type: test
        command: npm test -- pipeline-state
      - type: file
        path: src/pipeline/state.ts
      - type: diff
        scope: implementation
    completion_rule: all_evidence_present

task_results:
  - id: T1
    status: pass
    evidence:
      - type: test
        level: verified
        command: npm test -- pipeline-state
        format: junit-xml
        exit_code: 0
        result: pass
        output_ref: docs/sppl/runs/example/T1-test.log
        sha256: 0f4c...
        head_ref: def456
        collected_at: "2026-06-12T00:00:00Z"
      - type: diff
        level: observed
        command: git diff abc123..HEAD -- src/pipeline/state.ts
        path: src/pipeline/state.ts
        result: pass
        exit_code: 0
        head_ref: def456
        collected_at: "2026-06-12T00:00:00Z"
      - type: commit
        level: verified
        sha: def456

quality_fixes:
  - source: maintainability-report.md#L42
    description: Extract duplicate logic in src/foo.ts
    commit: def789
    verified_by: maintainability review re-run
```

## Rules

- `.sppl/state.yaml` stores phase-level state only.
- `task-gates.yaml` stores task requirements, task results, and quality fixes.
- Full workflow `task-gates.yaml` also locks `patterns.md`; every task must reference
  a valid assignment or provide `pattern_not_applicable_reason`.
- Pattern map SHA drift blocks prepare/build/verify exits and must be repaired in prepare.
- `trace.jsonl` stores phase, gate, command, evidence, review loop, clarification-needed, and return events.
- `task_results[].evidence` MUST NOT be empty when `status = pass` (P2.3).
- At least one evidence item per task MUST be `level: observed` or `level: verified` (P0.4).
- `observed` evidence must include `command` and match a successful build-phase `command_run` event (P2.3).
- Before archive, each required `test`, `integration_test`, and `e2e_test` contract must have matching `verified` evidence; an observed command alone cannot prove completion.
- Create verified test evidence with `<sppl> evidence run`; do not hand-author
  `output_ref`, `sha256`, `head_ref`, or `collected_at`.
- Create observed file/diff/command evidence with `<sppl> evidence observe`; it records
  the matching successful command and task result atomically. Diff evidence compares
  `change.base_ref..HEAD`.
- Verified `test`, `e2e_test`, and `integration_test` evidence requires `command`, supported machine-report `format`, `output_ref`, `sha256`, `exit_code=0`, current git `head_ref`, and ISO-8601 `collected_at`.
- The output file must exist and match `sha256`; changing the report, changing
  implementation files after the recorded commit, or leaving implementation
  paths dirty makes the evidence stale. Metadata-only commits under `openspec/`,
  `docs/superpowers/`, or `.sppl-canary/` do not invalidate an otherwise fresh
  report.
- `file` evidence must verify the file exists; `sha256` field is recommended (P2.3).
- `test` evidence must reference a test function/command and include the result (P2.3).
- `commit` evidence must reference a commit that contains relevant diff (P2.3).

- `verification-report.md`, `review-report.md`, and `maintainability-report.md` store human-readable verification detail.
- `review_findings` in `task-gates.yaml` stores machine-checkable review outcomes imported from raw subagent tables via `<sppl> review collect`; source SHA changes reopen the finding and require explicit resolution.
- Removing or rewriting a raw finding does not erase it. The prior finding remains open until explicitly resolved against the changed source.
- `fixed.resolution_task` must reference a passing task with verified evidence; `fixed.fix_evidence` must match verified evidence or an existing git commit.
- A finding with `severity=GAP` cannot use `status=accepted`; it must be fixed or converted to a user-confirmed non-goal.
- Every `status=non-goal` requires `user_confirmed=true` and `non_goal_ref` matching a stable id in the locked `design-snapshot.yaml.boundaries.non_goals`.
- `verification-pass` is created only by `<sppl> verify-exit` after machine-checkable gates pass. It is non-waivable and cannot be fabricated with `state trace` or skipped with `--force-with-reason`.
- Verify evidence is scoped to events after the latest `phase_enter` for `verify`; returning to build and re-entering verify requires fresh validation and review evidence.

## Application Assembly

Every full workflow must provide `openspec/project-gates.yaml` and explicitly declare
`application_assembly.required=true|false`. When true, each critical path lists composition
roots, components, and verification task IDs. Those tasks must pass with verified
`integration_test` or `e2e_test` evidence; component files without critical-path execution
evidence cannot satisfy completion.

## tasks.md as Primary Fact Source (P0.3)

OpenSpec `tasks.md` is the single source of truth for task completion:

- `build → verify`: ALL tasks in tasks.md must be `- [x]`.
- `verify → archive`: Re-checked.
- `archive → done`: Final check.
- If `task-gates.yaml` shows all pass but `tasks.md` has incomplete items, the workflow MUST fail.
- `task-gates.yaml` is supplementary verified evidence, NOT a replacement for tasks.md.
- Items containing "延后补充/deferred/后续/暂不实现" marked as `[x]` must either:
  - Be rewritten as explicit `non-goal` in the task text, or
  - Be split into a new change, or
  - Have verified evidence proving capability exists.
- During build, task text/scope must not change from `change.base_ref` unless `trace.jsonl` records `evidence_added type=tasks-scope-change-approved`.
