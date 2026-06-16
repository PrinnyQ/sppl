# Map Codebase

1. Resolve the repository root and run `<sppl> codebase status`.
2. Return immediately for `reuse` or `reuse-with-code-drift`.
3. For `missing` or `stale`, identify the concrete reason and structural inputs.
4. Refuse generation while a structural input has staged, unstaged, or untracked changes.
5. Generate into a temporary directory using four focuses:
   - `tech`: stack and integrations
   - `arch`: architecture and structure
   - `quality`: conventions and testing
   - `concerns`: concerns
6. Validate the seven documents, reject sensitive values, and write a schema-valid
   `MANIFEST.yaml` with the current committed `HEAD`.
7. Replace `.sppl/codebase/` only after every check passes.
8. Rerun `<sppl> codebase status`; only reuse statuses are successful.

The main controller owns `MANIFEST.yaml`. Mapper agents never edit it.
