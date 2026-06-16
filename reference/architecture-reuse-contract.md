# Architecture Reuse Contract

Machine contract lives in `openspec/changes/<name>/.sppl/design-snapshot.yaml` under `architecture`.

## Required Shape

```yaml
architecture:
  review_status: reviewed   # or not-applicable
  reason: null              # required when review_status=not-applicable
  existing_patterns_reviewed:
    - src/services/order
    - apps/api/internal/handler
  reuse_decisions:
    - capability: order lifecycle
      reuse: src/services/order
  new_abstractions:
    - name: GameActorManager
      path: internal/game/actor_manager
      reason: no existing lifecycle owner for game actors
```

Paths are **project-defined repository-relative paths**. They must be non-empty, must not be
absolute, and must not contain empty, `.` or `..` path segments. SPPL does not hardcode
`framework/pkg/actor` or any repository layout, and paths do not need to exist yet when they
describe a new abstraction.

## Design Gate (hard)

- Full workflow must include an `architecture` block before `design -> prepare`.
- `review_status=reviewed` requires at least one `existing_patterns_reviewed` path.
- `review_status=not-applicable` requires a non-empty `reason`.
- Every `new_abstractions[]` entry requires `name` and `reason`; optional `path` documents the intended location explicitly.
- The design handoff records the snapshot SHA. After entering build, changing the snapshot
  blocks `build -> verify` and `verify -> archive`; return to design and record a new handoff.

## Build Gate (soft / audit-only)

Build **does not** hard-block on architecture heuristics today.

During `build` / `verify`, `sppl audit` may emit **WARN** lines when implementation diffs touch watched package roots (default prefixes: `framework/`, `pkg/`, `libs/`, `lib/`) that are not covered by the locked snapshot. This is experimental and may false-positive; use it to steer maintainability review, not as a pass/fail gate.

Future hard gates, if enabled, must:

- compare against **new** directories relative to `change.base_ref`, not every touched file;
- use explicit snapshot paths, not abstraction name substring matching;
- include untracked files in the diff surface.

## Reviewer Expectations

Maintainability review must compare raw findings against the locked snapshot:

- duplicate packages or protocol layers not covered by reuse decisions;
- new framework-level directories without a documented `new_abstractions` reason or `path`;
- implementations that ignore listed reuse paths.
- implementations that ignore or silently replace the locked `patterns.md`
  assignment for a task.

Findings import into `task-gates.yaml` via `<sppl> review collect`; open P0/BLOCKER findings block `verify-exit`.
