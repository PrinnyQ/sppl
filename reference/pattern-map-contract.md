# Pattern Map Contract

Full workflow pattern mapping lives at
`openspec/changes/<name>/.sppl/patterns.md`.

## Trigger

- `design-snapshot.yaml.architecture.review_status=reviewed`: `required: true`
  and at least one assignment.
- `review_status=not-applicable`: create a lightweight map with
  `required: false`, copy the design reason, and use no assignments.
- Hotfix and tweak do not require a pattern map. Upgrade to full for architecture work.

## Assignment

Each assignment requires a stable id, task ids, target path, role, data flow, and
status. `reuse` and `adapt` require an existing `analog`; `no-analog` requires
`reason` and `search_scope`. Paths must be repository-relative and must not contain
`.` or `..` segments.

`task-gates.yaml.pattern_map.sha256` locks the final markdown bytes after supplemental
mapping. Each full-workflow task must contain either non-empty `pattern_refs` or a
non-empty `pattern_not_applicable_reason`, never both. Every reference must resolve to
an assignment whose `task_ids` contains that task.

## Prepare Order

```text
base_ref
  -> initial mapper
  -> superpowers:writing-plans
  -> supplemental mapper for planned targets
  -> lock SHA and add task pattern references
  -> verification guide and baseline
  -> compliance check
  -> build mode
  -> guard
```

Changing the locked map during build or verify requires returning to prepare. Changing
the underlying architecture decision requires returning to design.
