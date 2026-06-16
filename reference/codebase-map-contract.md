# Codebase Map Contract

SPPL stores reusable project knowledge in the repository-root `.sppl/codebase/`.

## Required Files

`MANIFEST.yaml` is the freshness source of truth. The seven mapped documents are
`STACK.md`, `INTEGRATIONS.md`, `ARCHITECTURE.md`, `STRUCTURE.md`,
`CONVENTIONS.md`, `TESTING.md`, and `CONCERNS.md`.

## Status

Run:

```bash
<sppl> codebase status --root <project-root>
```

| Status | Exit | Meaning |
|---|---:|---|
| `reuse` | 0 | Map is structurally current and no later code drift is detected. |
| `reuse-with-code-drift` | 0 | Structural inputs are current; implementation files changed. |
| `missing` | 1 | Manifest or a required document is absent. |
| `stale` | 1 | A tracked/discovered structural input changed or the mapped commit is not an ancestor of `HEAD`. |
| `error` | 2 | Manifest, schema, Git state, path, or sensitive-content validation failed. |

`mapped_commit` identifies the committed source of the map. Structural inputs must
be clean before generation. Non-structural dirty files are allowed only when
`generated_from_dirty_worktree: true`.

## Structural Inputs

Track concrete dependency manifests, module descriptors, entrypoints, test
configuration, integration configuration, and build configuration. Do not track an
entire source directory. Keep `discovery_patterns` stack-specific and narrow enough
that unrelated `*config.*` files do not stale the map.

## Generation

When subagents are available, dispatch the four mapper focuses in parallel. Each
mapper writes only its assigned documents. Without subagents, the main controller may
run the same four read-only analyses serially. The controller validates all files,
scans for sensitive values, writes `MANIFEST.yaml` last, then atomically replaces the
old map.

Never ask the user whether an existing map should be reused. Use `status`; refresh
only for `missing`, `stale`, explicit user request, or validation error repair.
