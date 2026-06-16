# SPPL Orchestration Policy

SPPL separates workflow control from implementation execution without introducing a
second scheduler.

## Roles

| Role | Owns | Must not |
|---|---|---|
| Main controller | phase routing, user communication, SPPL state, trace, task gates, dispatch and evidence integration | edit implementation while subagent build mode is active; self-review in verify |
| Execution worker | one bounded task, implementation, tests, command evidence and result summary | edit `.sppl/state.yaml`, `tasks.md`, `task-gates.yaml`, design, or phase state |
| Read-only reviewer | one verify role and raw findings | modify implementation |

The main controller is the only writer of shared workflow state.

## Build Mode

Prefer `subagent-driven-development` for full workflows with at least three tasks,
cross-module work, expected duration above 20 minutes, or explicitly independent
tasks. Use Superpowers' native subagent execution; SPPL does not create another worker
agent type or nested scheduler.

Before parallel dispatch, require disjoint file ownership. A worker task package
contains the OpenSpec task, acceptance criteria, allowed paths, locked pattern
assignments, interface constraints, required tests, and quality risks. The worker
returns task id, status, changed files, commands and exit codes, evidence paths,
deviations, and unresolved risks.

If build subagents are unavailable, return to prepare before implementation, change
`execution.build_mode` to `executing-plans`, record the capability limitation and user
confirmation in `prepare.md`, then re-enter build. Never retain subagent mode while
the main controller implements.

Mapper agents may fall back to serial read-only main-controller analysis. Verify
reviewers may not fall back to main-controller self-review.

## Quality Inputs

- Readability: `CONVENTIONS.md` and role-matched analogs.
- Correctness: OpenSpec acceptance, TDD, interfaces, and data flow.
- Performance: add measurable checks when concerns or risk tags identify performance.
- Boundaries: map validation, authentication, error, rollback, and failure patterns.
- Architecture fit: codebase map, design reuse decisions, and locked pattern assignments.
