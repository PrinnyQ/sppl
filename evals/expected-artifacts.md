# SPPL Expected Artifacts

## Full Workflow

Required:

- `.sppl/codebase/MANIFEST.yaml` and seven codebase map documents
- `openspec/changes/<name>/.sppl/state.yaml`
- `openspec/changes/<name>/.sppl/trace.jsonl`
- `openspec/changes/<name>/.sppl/build-checkpoint.yaml` while a build task is active or blocked
- `openspec/changes/<name>/proposal.md`
- `openspec/changes/<name>/clarifications.md`
- `openspec/changes/<name>/tasks.md`
- `openspec/changes/<name>/specs/`

- `docs/superpowers/specs/<date>-<name>-design.md`
- `openspec/changes/<name>/.sppl/handoff/pre-design-context.json`
- `openspec/changes/<name>/design-review.md`
- `openspec/changes/<name>/.sppl/handoff/design-context.json`
- `openspec/changes/<name>/prepare.md`
- `openspec/changes/<name>/.sppl/patterns.md`

- `openspec/changes/<name>/verification-guide.md`
- `openspec/changes/<name>/.sppl/task-gates.yaml`
- `openspec/changes/<name>/.sppl/baseline-snapshot.yaml`
- `openspec/changes/<name>/.sppl/design-snapshot.yaml`
- `openspec/project-gates.yaml` with explicit `application_assembly.required: true|false`
- `openspec/changes/<name>/.sppl/openspec/validate.json`
- `openspec/changes/<name>/verification-report.md`
- `openspec/changes/<name>/review-report.md`
- `openspec/changes/<name>/maintainability-report.md`
- `openspec/changes/<name>/.sppl/run-summary.yaml`
- `openspec/changes/<name>/.sppl/scorecard.yaml`
- `.sppl/state.yaml` has `configuration.status` and `verification.e2e.*` populated during design
- `design-snapshot.yaml.e2e` contains level, coverage, environment, and execution_standard from the brainstorming E2E Verification Contract
- `task-gates.yaml.pattern_map` locks `patterns.md` and every task has pattern references or an explicit not-applicable reason
- every required `test`, `integration_test`, and `e2e_test` has matching verified evidence before archive
- `.sppl/state.yaml` has `review.design.*` populated as `passed/passed/none` with reviewer during design
- `trace.jsonl` evidence for `openspec-delegation`, `superpowers-brainstorming`, `design-coverage-review`, `design-adversarial-review`, `superpowers-writing-plans`, `build-mode-confirmation`, `workspace-isolation-confirmed`, `openspec-validate-pass`, `test-audit`, `verification-pass`, `spec-conformance`, `correctness-review`, `maintainability-review`, `implementation-branch-handled`, and `user-confirmation`; plus successful build/test/lint `command_run`

## Hotfix

Required:

- `.sppl/state.yaml` with `workflow: hotfix`
- `.sppl/trace.jsonl`
- `proposal.md`
- `tasks.md`
- lightweight `.sppl/task-gates.yaml`
- `.sppl/openspec/validate.json`
- `verification-report.md`
- `.sppl/run-summary.yaml`
- `.sppl/scorecard.yaml`
- `trace.jsonl` evidence for `openspec-delegation`, `root-cause-eliminated`, `openspec-validate-pass`, `test-audit`, `verification-pass`, `spec-conformance`, `correctness-review`, `maintainability-review`, and `implementation-branch-handled`

## Tweak

Required:

- `.sppl/state.yaml` with `workflow: tweak`
- `.sppl/trace.jsonl`
- one-paragraph `proposal.md`
- lightweight `.sppl/task-gates.yaml`
- `.sppl/openspec/validate.json`
- `verification-report.md`
- `review-report.md`
- `maintainability-report.md`
- `.sppl/run-summary.yaml`
- `.sppl/scorecard.yaml`
- `trace.jsonl` evidence for `openspec-delegation`, `no-behavior-change-confirmed`, `openspec-validate-pass`, `test-audit`, `verification-pass`, `spec-conformance`, `correctness-review`, `maintainability-review`, and `implementation-branch-handled`
