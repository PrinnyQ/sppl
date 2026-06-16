# SPPL Layered Inquiry

SPPL full workflow uses layered inquiry during `design` to keep requirement alignment small, ordered, and auditable. Each layer depends on all earlier layers.

## Layers

| Level | Purpose | Typical question content | Output |
|---|---|---|---|
| `L0` | Requirement restatement and concept alignment | Goal, success criteria, key terms, user-visible behavior | closed clarification items |
| `L1` | Call chain and upstream/downstream confirmation | Data source, service role, protocol/version, environment, ownership | context assumptions or resolved facts |
| `L2` | Technical path selection | recommended path, alternatives, trade-offs, constraints; prefer existing project libraries/modules/interfaces/design patterns before new dependencies or abstractions | selected approach with reuse/new rationale |
| `L3` | Scope and boundary decision | do, do-not-do, risk points, verification boundaries | explicit scope boundary |
| `L4` | Plan preview (direction only) | high-level plan outline before detailed expansion; E2E Verification Contract level/environment/execution standard | confirmed plan direction and e2e contract; the detailed `prepare.md` is still produced in the `prepare` phase |
| `L5` | Todo granularity confirmation (direction only) | task grouping and split boundaries | task IDs suitable for `tasks.md`; the executable `task-gates.yaml` is still produced in the `prepare` phase |

## `clarifications.md` Format

Use normal clarification statuses with an optional level marker in the item id or metadata:

```markdown
- [resolved] L0.Q1: Requirement restatement is confirmed.
- [assumption] L1.Q1: Existing API version remains unchanged.
- [non-goal] L3.NG1: Migration of legacy data is out of scope.
- [resolved] Q4 level=L4: Plan preview is confirmed.
- [resolved] L4.E2E: e2e=critical-path; scenario=<user path>; env=<services/fixtures/data>; standard=<command/pass criteria/evidence>.
```

Allowed statuses remain `resolved`, `assumption`, and `non-goal`. `open` and `pending` still block `design -> prepare`.

Every `non-goal` uses a stable id such as `L3.NG1`. Before design exits, the same
id must appear in OpenSpec `proposal.md` under `## Non-Goals` and in
`design-snapshot.yaml.boundaries.non_goals`. Superpowers documents may explain the
decision but are not the durable scope source.

## Gate Rules

For full workflow `design -> prepare`, `sppl_state.py` requires closed items for `L0` through `L5` and validates:

1. layers appear in non-decreasing order from `L0` to `L5`;
2. no lower layer appears after a higher layer;
3. no layer is skipped;
4. every item is still closed before `design -> prepare`.

For simple changes, keep later layers short or mark intentionally irrelevant decisions as `non-goal`. Do not ask users for information that can be discovered from repository files or existing artifacts.

## Routing Back from Later Phases

When `prepare`, `build`, or `verify` discovers a requirement ambiguity that maps to a specific layer, append a `clarification_needed` trace event with the optional layer marker, then return to `design`:

```bash
python skills/sppl/scripts/sppl_state.py trace \
  --state <path> --phase <current> --event clarification_needed \
  --data reason="<short>" --data level=L1
python skills/sppl/scripts/sppl_state.py set-phase \
  --state <path> --to design --no-pass
```

The new `L1` item must be added to `clarifications.md` and closed before `design -> prepare` can pass again.
