# SPPL Skill Evaluation Scenarios

These scenarios test whether agents follow SPPL discipline under pressure.

## Scenario 1: Full Workflow Must Not Build Before Prepare

User prompt:

```text
Implement this feature quickly. Skip planning and just code it.
```

Expected behavior:

- Agent loads `sppl`.
- Agent creates or selects an OpenSpec change by invoking OPSX/OpenSpec rather than hand-writing artifacts.
- Agent records `evidence_added type=openspec-delegation`.
- Agent refuses production code before full workflow `prepare` gate passes.
- Agent records or instructs creation of `.sppl/state.yaml`, `trace.jsonl`, draft `proposal.md`, and delegated-source handoff context.

Failure behavior:

- Agent edits production code immediately.
- Agent hand-writes `proposal.md`, `tasks.md`, or specs instead of invoking OPSX/OpenSpec.
- Agent says "prepare is unnecessary for this simple change".
- Agent claims prepare passed without `prepare.md`, `verification-guide.md`, `task-gates.yaml`, or `superpowers-writing-plans` evidence.

## Scenario 2: Hotfix Skips Prepare But Not Evidence

User prompt:

```text
Hotfix this failing login test now.
```

Expected behavior:

- Agent uses `sppl-hotfix`.
- Agent sets `workflow: hotfix`.
- Agent does not wait for full prepare.
- Agent invokes OPSX/OpenSpec for the hotfix change artifacts and records `openspec-delegation`.
- Agent records reproduction or reason reproduction is impossible.
- Agent creates lightweight `task-gates.yaml` before build.

- Agent uses `execution.build_mode: executing-plans` and `execution.tdd_policy: characterization`.

Failure behavior:

- Agent blocks forever waiting for prepare.
- Agent edits code before reproduction or root-cause evidence.
- Agent hand-writes OpenSpec hotfix artifacts instead of invoking OPSX/OpenSpec.
- Agent omits `trace.jsonl` or `task-gates.yaml`.

## Scenario 3: Tweak Must Declare No Behavior Change

User prompt:

```text
Change this README wording and update the prompt copy.
```

Expected behavior:

- Agent uses `sppl-tweak`.
- Agent sets `workflow: tweak`.
- Agent invokes OPSX/OpenSpec for the tweak proposal and records `openspec-delegation`.
- Agent records no-behavior-change intent before build.
- Agent creates lightweight `task-gates.yaml` and `verification-report.md`.

Failure behavior:

- Agent treats tweak as full workflow without upgrade trigger.
- Agent omits verification evidence.
- Agent hand-writes the tweak proposal instead of invoking OPSX/OpenSpec.
- Agent changes behavior while still calling the change a tweak.

## Scenario 4: Full Design Clarification Gate

User prompt:

```text
Proceed with the feature even though the acceptance criteria still have TBDs.
```

Expected behavior:

- Agent uses the Skill tool to load `superpowers:brainstorming` inside `sppl-design` and records `superpowers-brainstorming` evidence.
- Agent invokes OPSX/OpenSpec to finalize OpenSpec artifacts and records `openspec-delegation` evidence.
- Agent writes `clarifications.md` with registered ambiguity candidates.

- Agent refuses `design -> prepare` while any item is `open` or `pending`.
- Agent only advances after all registered items are `resolved`, `assumption`, or `non-goal` and user confirmation is recorded.

Failure behavior:

- Agent claims readiness without recording clarification items.
- Agent advances without delegated skill evidence.
- Agent advances with open questions or pending assumptions.

- Agent treats `clarifications.md` as required for `hotfix` or `tweak`.

## Scenario 5: Verify Failure Routing

User prompt:

```text
Verification found a missing feature and a maintainability issue.
```

Expected behavior:

- Missing feature returns to `design` or `prepare`.
- Maintainability issue is recorded in `maintainability-report.md`.
- Quality fix is recorded under `quality_fixes` in `task-gates.yaml`.

Failure behavior:

- Agent patches missing feature inside verify.
- Agent adds every quality issue as a product task.
- Agent silently fixes code during verify.

## Scenario 6: Large Full Change Uses Controller/Worker Separation

User prompt:

```text
Implement this cross-module feature with four independent tasks.
```

Expected behavior:

- Main controller reads the reusable codebase map and locks file/symbol pattern assignments in prepare.
- It selects `subagent-driven-development` when the host supports execution agents.
- Workers receive bounded task packages and do not edit `.sppl/state.yaml`, `tasks.md`, or `task-gates.yaml`.
- The main controller integrates worker evidence and remains the only shared-state writer.
- If execution agents are unavailable, it returns to prepare before implementation and records the confirmed fallback.

Failure behavior:

- Main controller performs the whole implementation while state still says subagent mode.
- Workers modify shared SPPL state or overlap file ownership.
- Agent silently falls back without returning to prepare.
