# SPPL Delegation Policy

SPPL is a workflow wrapper. It owns orchestration, state, gates, trace, evidence, and harness metrics. It does not own OpenSpec artifacts or Superpowers execution methods.

## Hard Rules

- SPPL MUST delegate durable change artifacts to OPSX/OpenSpec.
- SPPL MUST delegate execution discipline to Superpowers skills.
- SPPL MUST NOT hand-write `proposal.md`, `design.md`, `tasks.md`, or delta specs as a substitute for OPSX/OpenSpec.
- SPPL MUST NOT replace `superpowers:brainstorming`, `superpowers:writing-plans`, `superpowers:test-driven-development`, `superpowers:systematic-debugging`, `superpowers:executing-plans`, `superpowers:subagent-driven-development`, or `superpowers:verification-before-completion` with ordinary conversation.
- If the required delegated skill or OPSX/OpenSpec command is unavailable, stop and ask the user to initialize or enable it. Do not fabricate compatible-looking artifacts.

## Ownership Matrix

| Artifact or capability | Owner | SPPL action |
|---|---|---|
| `proposal.md` | OPSX/OpenSpec | invoke, verify existence, record `evidence_added type=openspec-delegation` |
| `design.md` | OPSX/OpenSpec | invoke, verify existence when present, record `evidence_added type=openspec-delegation` |
| `tasks.md` | OPSX/OpenSpec | invoke, verify existence, map ids into `task-gates.yaml` |
| `specs/<capability>/spec.md` | OPSX/OpenSpec | invoke, verify existence, include in handoff hash |
| `docs/superpowers/specs/*-design.md` | Superpowers brainstorming | invoke, record `evidence_added type=superpowers-brainstorming` |
| `design-review.md` | SPPL design review | main agent by default; use subagent for high-risk changes when available |
| `prepare.md` / implementation plan | Superpowers writing-plans + SPPL prepare gate | invoke, adapt into SPPL prepare artifacts, record `evidence_added type=superpowers-writing-plans` |
| TDD, debugging, execution mode | Superpowers | invoke the selected skill, collect command/task evidence |
| completion claims before build/verify/archive exits | Superpowers verification-before-completion + SPPL gates | invoke before claiming pass/done/ready; rely on fresh `command_run`, report, and gate output evidence rather than synthetic pass events |
| final OpenSpec validation | OpenSpec CLI | run `openspec validate <change-name> --strict --json`, record `evidence_added type=openspec-validate-pass` |
| verify subagent review | SPPL | discover project agents first (`verify-agents.yaml`, `project.yaml`, `.codebuddy/agents/`); then capability match; then dynamic read-only `Task`/`explore`; see `verify-agent-mapping.md` |
| `.sppl/state.yaml` | SPPL | own via `sppl_state.py`; never hand-edit phase or gates |
| `trace.jsonl` | SPPL | own via `sppl_state.py trace`; only whitelist events |
| `task-gates.yaml` | SPPL | own as task/evidence state derived from OpenSpec `tasks.md` |
| `.sppl/codebase/` | SPPL mapper + main controller | mapper writes focus documents; main validates and writes `MANIFEST.yaml` |
| `.sppl/patterns.md` | SPPL pattern mapper + main controller | mapper writes analysis; main locks SHA and writes task references |
| `run-summary.yaml` | SPPL | own as harness summary derived from trace and reports |

OpenSpec `proposal.md` is the durable owner of Non-Goals. Every
`clarifications.md` item with status `non-goal` must have a stable id and the same
id must appear under proposal `## Non-Goals` and in
`design-snapshot.yaml.boundaries.non_goals` before `design -> prepare`.

Build task execution follows `orchestration-policy.md`. The main controller is the
only writer of `.sppl/state.yaml`, `tasks.md`, `task-gates.yaml`, and trace integration.
Workers return evidence; they do not update shared workflow state.

## Required Trace Evidence

Use `sppl_state.py trace --event evidence_added` to record delegation:

```bash
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=openspec-delegation --data artifact=proposal.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase design --event evidence_added --data type=superpowers-brainstorming --data artifact=docs/superpowers/specs/<date>-<name>-design.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase design --event evidence_added --data type=openspec-delegation --data artifact=proposal.md,tasks.md,specs
python skills/sppl/scripts/sppl_state.py review-design --state openspec/changes/<name>/.sppl/state.yaml --artifact openspec/changes/<name>/design-review.md --coverage <passed|blocked> --adversarial <passed|blocked> --blockers <none|blocked> --reviewer <main|subagent>

The `review-design` command writes `review.design.*` state and automatically appends `evidence_added type=design-coverage-review` and `evidence_added type=design-adversarial-review`; do not add duplicate manual trace events for those two evidence types.

python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase prepare --event evidence_added --data type=superpowers-writing-plans --data artifact=prepare.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase prepare --event evidence_added --data type=build-mode-confirmation --data artifact=prepare.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=bug-reproduction --data artifact=proposal.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=reproduction-impossible --data artifact=proposal.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase open --event evidence_added --data type=no-behavior-change-intent --data artifact=proposal.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event evidence_added --data type=openspec-validate-pass --data artifact=.sppl/openspec/validate.json
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event evidence_added --actor subagent:test-auditor --data type=test-audit --data artifact=.sppl/subagents/test-auditor.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase build --event evidence_added --data type=root-cause-eliminated --data artifact=verification-report.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase verify --event evidence_added --data type=no-behavior-change-confirmed --data artifact=verification-report.md
python skills/sppl/scripts/sppl_state.py trace --state openspec/changes/<name>/.sppl/state.yaml --phase archive --event evidence_added --data type=implementation-branch-handled --data artifact=run-summary.yaml --data outcome=<merged|pr-created|kept-with-reason|worktree-removed>
```

These evidence events are gate inputs. Missing delegation evidence blocks normal phase advancement unless the user explicitly performs recovery with `--force-with-reason "<reason>" --user-confirmed` (or `SPPL_ALLOW_FORCE=1` for migration scripts). Agents must not use `--force-with-reason` on their own when `guard` fails.

### Hard Gates

The following transitions are hard-enforced by `sppl_state.py advance` / `set-phase` (see `transition_precondition_errors` and `sppl_guard.py`). Without the listed `evidence_added` events the transition is rejected. Waivable requirements may use `set-phase --force-with-reason "<reason>" --user-confirmed` only when the user explicitly authorizes it in the same session; that records an `evidence_added type=force-with-reason` escape-hatch event. `verification-pass`, the structured review gate, and review source integrity are non-waivable.

| Transition | Required `evidence_added` types | Applies to |
|---|---|---|
| `open` exit | `openspec-delegation`; hotfix also requires `tasks.md`, `task-gates.yaml`, and `bug-reproduction` or `reproduction-impossible`; tweak also requires `tasks.md`, `task-gates.yaml`, and `no-behavior-change-intent` | full, hotfix, tweak |
| `design -> prepare` | `openspec-delegation`, `superpowers-brainstorming`, `design-coverage-review`, `design-adversarial-review`, `user-confirmation` | full |
| `prepare -> build` | `superpowers-writing-plans`, `build-mode-confirmation` | full |
| `build -> verify` | `workspace-isolation-confirmed` | full |
| `verify -> archive` | `openspec-validate-pass`, `test-audit`, `verification-pass`, `spec-conformance`, `correctness-review`, `maintainability-review`; `verification-pass` MUST be created by `<sppl> verify-exit`; review evidence MUST use `actor=subagent:<role>` and artifact `.sppl/subagents/<role>.md` raw output; `correctness`/`maintainability` must be preceded by `review_loop`; final reports MUST contain subagent review tables; hotfix also requires `root-cause-eliminated`; tweak also requires `no-behavior-change-confirmed` | full, hotfix, tweak |
| `archive -> done` | successful `openspec archive`, archived state path, rewritten artifact paths, `implementation-branch-handled` when isolation is set | full, hotfix, tweak |

Notes:

- `hotfix` and `tweak` skip `design` and `prepare`, so they are only gated by `openspec-delegation` at `open` exit. They MUST still invoke OPSX/OpenSpec; they MUST NOT be advanced by hand-written proposals.
- `full` keeps all three gates. Skipping any of them is a workflow violation, not a style issue.
- The legacy `user-confirmation` evidence (recorded by `sppl-design`) is preserved as an additional gate input; it is not replaced by the delegation events.

## Handoff

Before brainstorming, generate a pre-design handoff from the minimal OPSX intake context:

```bash
python skills/sppl/scripts/sppl_handoff.py --state openspec/changes/<name>/.sppl/state.yaml --mode pre-design
```

After OpenSpec artifacts and Superpowers design context exist, generate the design handoff:

```bash
python skills/sppl/scripts/sppl_handoff.py --state openspec/changes/<name>/.sppl/state.yaml --mode design --update-state
```

Both handoff files are deterministic by source content hash and live under `openspec/changes/<name>/.sppl/handoff/`. The pre-design handoff is input for brainstorming. The design handoff is context for later Superpowers execution; neither replaces source artifacts.

`sppl_handoff.py` appends `evidence_added type=sppl-pre-design-handoff` for `pre-design-context.json` and `evidence_added type=sppl-handoff` for `design-context.json`. The design handoff hash is also written to `.sppl/state.yaml.handoff.hash`.
