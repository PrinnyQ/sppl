# SPPL Trace Events

Trace lives at `openspec/changes/<name>/.sppl/trace.jsonl`. Each line is one JSON object.

## Whitelist

Only these event names are accepted in `trace.jsonl`:

- `phase_enter`
- `phase_exit`
- `gate_pass`

- `gate_fail`
- `command_run`
- `evidence_added`
- `review_loop`
- `return_to_build`
- `clarification_needed`
- `task_failed`
- `task_recovered`

`phase_enter` and `phase_exit` are emitted automatically by `sppl_state.py set-phase`. The `trace` subcommand rejects them. Skills must not write them directly.



## Common Fields

Every event has:

```json
{"ts": "2026-05-26T14:00:00Z", "phase": "<phase>", "event": "<name>", "actor": "<who>"}
```

`actor` defaults to `main`. Use `subagent:executor` for build implementation/test
commands produced by execution workers and `subagent:<review-role>` for verify agents.
When `execution.build_mode=subagent-driven-development`, implementation command traces
must not be attributed to `main`.

## Per-Event Payload

| Event | Required extra fields | Notes |
|---|---|---|
| `phase_enter` | none | written by `set-phase` |
| `phase_exit` | none | written by `set-phase` |
| `gate_pass` | `gate` | one of `open\|design\|prepare\|build\|verify\|archive` |
| `gate_fail` | `gate`, `reason` | reason is one short sentence |
| `command_run` | `command`, `exit_code` | record build/test/lint runs; build exit requires at least one `exit_code=0` |
| `evidence_added` | `type`, `artifact` | examples: `user-confirmation`, `workspace-isolation-confirmed`, `root-cause-eliminated`, `no-behavior-change-confirmed`, `implementation-branch-handled`, `openspec-validate-pass`, `test-audit`, `verification-pass`; optional `level` field (see below). `verification-pass` is reserved for `<sppl> verify-exit` and MUST NOT be written with `state trace`. In `phase=verify`, review types `spec-conformance`, `test-audit`, `correctness-review`, `maintainability-review` MUST use `actor=subagent:<role>` and artifact `.sppl/subagents/<role>.md` raw output — `actor=main` or final-report artifacts are rejected |
| `review_loop` | `kind` | one of `correctness\|maintainability\|cross_model` |
| `return_to_build` | `reason` | written when verify routes back to build |
| `clarification_needed` | `reason` | latest event required before `set-phase --to design --no-pass`; may include optional `level=L0` through `level=L5` when routing back to a layered inquiry point |
| `task_failed` | `task_id`, `reason` | one record per task failure during build or verify |
| `task_recovered` | `task_id` | written when a previously failed task passes again |

## Evidence Levels (P0.4)

The `evidence_added` event supports an optional `level` field to classify evidence confidence:

| Level | Meaning | Gate eligibility |
|---|---|---|
| `claimed` | Agent declares it happened; no system verification | Advisory only; cannot satisfy hard gates alone |
| `observed` | System observed a command invocation or skill load | Satisfies soft gates |
| `verified` | Exit code + artifact hash + test result all confirmed | Satisfies hard gates |

When `level` is absent, evidence defaults to `claimed`. Build hard gates require at least one `observed` or `verified` evidence item per task in `task-gates.yaml`. Before `verify → archive`, every declared test-class requirement must have command-matching `verified` evidence.

## Derived Metrics

`run-summary.yaml` derives `robustness` fields from the trace:

- `robustness.failures` = count of `task_failed` events.
- `robustness.recovered_failures` = count of `task_recovered` events whose `task_id` matches an earlier `task_failed`.
- `robustness.blocked_failures` = `failures - recovered_failures`.
- `cost.review_loops` = count of `review_loop` events.
- `cost.commands` = count of `command_run` events.

These rules are the contract for V1.1 automatic scoring. V1 may compute them by hand when assembling `run-summary.yaml`.
