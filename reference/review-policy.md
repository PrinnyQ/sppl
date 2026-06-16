# SPPL Review Policy

Review is part of `sppl-verify`; there is no separate review phase.

## Order

1. Task gate verification. Hard failure short-circuits later checks.
2. Spec conformance verification. Hard failure short-circuits review.
3. Correctness review. Failure is recorded, then verification continues.
4. Maintainability review. Failure is recorded, then verification continues.
5. Cross-model review if enabled. Failure is recorded, then verification continues.
6. Assemble reports.
7. If any required step failed, append `return_to_build` to `trace.jsonl` and return to `build`.

## Simplification

Simplification is a section inside `maintainability-report.md`.

Trigger it when:

- a single file changes by more than 200 lines;
- equivalent logic repeats 3 or more times;
- the change adds more than 2 abstraction layers;
- review finds "works but too complex";
- implementation used a temporary workaround.

## Severity

| priority | rule |
|---|---|
| P0/BLOCKER | must fix before archive |
| P1/GAP | must fix unless converted to a user-confirmed locked non-goal |
| P2/RISK | record risk; does not block |
| P3/NIT | does not block |

P2/RISK and P3/NIT findings are recorded but MUST NOT trigger implementation edits,
new tests, or `return_to_build` during the current verify cycle. Optional cleanup
belongs in a separate follow-up change unless the user explicitly requested polish
as part of the current scope.

Any P0 or un justified P1 → `return_to_build` before archive.

Structured findings live in `task-gates.yaml` under `review_findings`. Import raw subagent tables with `<sppl> review collect --state <path>`. Resolve blockers with `<sppl> review resolve --state <path> --id <id> --status fixed|accepted|non-goal` plus required evidence. Open P0/BLOCKER findings cannot be bypassed with `--force-with-reason`.

Maintainability review must cross-check implementation against `design-snapshot.yaml.architecture` (see `architecture-reuse-contract.md`): duplicate packages, ignored reuse paths, and undocumented framework-level directories are P0/P1 candidates.

`review collect` records the raw report SHA-256. If a source report changes after a finding
was resolved, the finding is reopened, prior resolution evidence is cleared, and
`source_changed_from_sha256` blocks verify until the updated finding is explicitly resolved.
Deleting or rewriting a table row does not erase the prior finding. `fixed.resolution_task`
must reference a passing task with verified evidence; `fixed.fix_evidence` must match verified
task evidence or an existing git commit. P1 `accepted` requires a justification;
P0/BLOCKER and every `severity=GAP` finding cannot be accepted. Every `non-goal`
resolution requires `user_confirmed=true` plus `non_goal_ref` matching a stable id in
`design-snapshot.yaml.boundaries.non_goals`.

## Report Templates

Subagent raw output (`.sppl/subagents/<role>.md`) and assembled reports must include:

```markdown
| priority | severity | area | finding | evidence | required_action |
|---|---|---|---|---|---|
```

The findings table contains defects, risks, and actionable nits only. Passing checks
belong in prose or a separate summary, never as P0/P1 rows. The collector ignores rows
whose `required_action` is `Fixed`, `PASS`, `N/A`, or starts with `No action required`;
these are observations, not unresolved findings.

`verification-report.md` must also include:

```markdown
## Testing Summary
| task_id | expected verification | trace evidence | status |
|---|---|---|---|

## Verify Decision
| item | priority | severity | decision | reason |
|---|---|---|---|---|
```

## Failure Routing

- Bug found during verify: add `fix: <description>` to `tasks.md`, add a matching task gate, then return to `build`.
- Missing feature or changed scope: return to `design` or `prepare`.
- P0/P1 maintainability issue: record it in `maintainability-report.md`, return to `build`, and record the fix under `quality_fixes`.
- P2/P3 maintainability issue: record it and continue verification without modifying implementation.
