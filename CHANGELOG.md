# SPPL Changelog

## 0.1.55 - 2026-06-16

### Benchmark Observation Ledger Instrumentation

- Added `tools/sppl-benchmark/doctor_gamesvr_benchmark.py` to fail fast before preparing an expensive GameSvr run when the repository baseline, request hash, SPPL version, changelog version, historical result baselines, codebase map, or required benchmark tools are missing or inconsistent.
- Added `tools/sppl-benchmark/check_gamesvr_worktree.py` to fail closed before launching CodeBuddy when a prepared GameSvr worktree has request hash drift, version drift, dirty state, missing setup tag, failed submodule/proto setup, or a missing/stale `.sppl/codebase` map.
- `prepare_gamesvr_full.py` now requires `--codebase-map-source` by default and automatically runs GameSvr preflight after setup; missing codebase maps require the explicit `--allow-missing-codebase-map` debug override.
- Added `tools/sppl-benchmark/codebase_map_remap.py` so doctor/prepare accept a non-baseline codebase map only when tracked and discovery-pattern structural inputs are identical between the map source commit and the fixed benchmark baseline.
- `prepare_gamesvr_full.py` now refuses to silently rewrite a codebase map whose source `MANIFEST.yaml.mapped_commit` differs from the benchmark baseline unless the map is a proven `safe-remap`; `--allow-codebase-map-remap` is required to intentionally accept `unsafe-remap`, `unreachable-commit`, or invalid-map risk.
- Added `tools/sppl-benchmark/validate_observation_ledger.py` to validate GameSvr benchmark observation ledgers in YAML or JSON form.
- Added `tools/sppl-benchmark/validate_quality_review.py` to validate the five-dimension GameSvr quality review against the historical SPPL-2 `8.0` target.
- Added `tools/sppl-benchmark/collect_gamesvr_result.py` to generate `.sppl-benchmark/result.json` after a run, combining SPPL done state, run summary, scorecard, cost data, diff metadata, observation ledger validity, quality-review validity, and max intervention level into a single holdout classification.
- Added `tools/sppl-benchmark/compare_gamesvr_results.py` to compare a candidate result against historical GameSvr result files and emit a conservative `promote`, `needs-iteration`, `regression`, or `invalid` verdict.
- Added `tools/sppl-benchmark/triage_gamesvr_loss.py` to convert result/comparison outcomes into a deterministic loss-loop next action such as `fix-sppl-gate`, `fix-benchmark-infra`, `repair-result-artifacts`, `review-generated-code`, `rerun-clean-holdout`, or `promote-sppl`.
- Added `tools/sppl-benchmark/render_gamesvr_loop_entry.py` to render loss triage as a stable Markdown loop entry with hypothesis, diagnostic, next step, verification, losses, and artifacts to preserve.
- Added `tools/sppl-benchmark/finalize_gamesvr_run.py` to run post-benchmark collection, historical comparison, loss triage, and loop-entry rendering as one command, writing `.sppl-benchmark/result.json`, `.sppl-benchmark/comparison.json`, `.sppl-benchmark/loss-triage.json`, and `.sppl-benchmark/loss-loop-entry.md`.
- Added `tools/sppl-benchmark/run_regression_suite.py` to make SPPL regression tiers executable: `quick` for verifier plus blocking regressions, `benchmark` for GameSvr tooling tests, and `full` for the complete deterministic gate before another expensive holdout.
- Added `tools/sppl-benchmark/regression_report.py`; doctor, prepare, and worktree preflight now require a passing `run_regression_suite.py --tier full` report for official GameSvr runs unless an explicit debug override is used. The report is bound to the current ai-hub Git state by a workspace fingerprint, so stale reports are rejected after skill/tool edits. Doctor and prepare preserve the fingerprint summary in their JSON outputs for later audit.
- Added `tools/sppl-benchmark/export_codebase_map.py` to materialize a committed `.sppl/codebase` map from an `n-project` Git ref into a direct `--codebase-map-source` directory, avoiding manual checkout/copy steps before doctor and prepare.
- Benchmark doctor now treats `export_codebase_map.py` as a required benchmark tool, so the machine startup check fails if the runbook's codebase-map export dependency is missing.
- Added benchmark documentation consistency coverage so the monitor/proctor instructions keep using the one-shot finalizer path, codebase-map export before doctor, preflight before CodeBuddy, and valid project-relative `path:line` quality-review evidence examples.
- Added `tools/sppl-benchmark/render_gamesvr_run_commands.py` to render the Linux holdout command plan for full regression, codebase export, doctor, prepare, preflight, CodeBuddy launch, and finalizer closeout without executing the long run; benchmark doctor treats it as a required tool.
- The rendered Linux holdout command plan now checks `python3 -c "import yaml, jsonschema"` before full regression, so missing Python runtime dependencies fail before doctor or prepare.
- The rendered Linux holdout command plan now prints the final `result.json`, `comparison.json`, `loss-triage.json`, and `observation-ledger-summary.json`, and states that promotion requires `observation-ledger-summary.valid=true` in addition to `clean-holdout-pass`, `promote`, and `promote-sppl`.
- `prepare_gamesvr_full.py` now runs the benchmark doctor internally before creating an official worktree, writes `.sppl-benchmark/doctor.json`, and records a doctor summary in `environment.json`; skipping this gate requires explicit `--skip-doctor`.
- Observation ledger entries now have a machine-checked classification contract for stage, issue type, intervention level, impact, and next action.
- Observation ledger validation now supports `instrumentation` and `holdout-observation` issue types, emits a `--summary-json` machine summary, and preserves total observations plus action buckets so long GameSvr monitor findings cannot collapse into only the highest-priority fixes.
- GameSvr benchmark runbook, monitor prompt, and proctor policy now require preflight before CodeBuddy starts, validated `.sppl-benchmark/observation-ledger.*` and `.sppl-benchmark/quality-review.*` artifacts, and a collected `.sppl-benchmark/result.json` after the run, preventing r2-style observations from being reduced to an informal subset of issues.
- `finalize_gamesvr_run.py` now writes `.sppl-benchmark/observation-ledger-summary.json` automatically for valid ledgers, distinguishing complete observation count from the smaller fix queue without relying on the monitor to remember an extra command.
- The finalizer now writes ledger summaries with explicit `valid` and `errors` fields even when the ledger is missing or malformed, preventing stale observation summaries from being mistaken for the current run.
- GameSvr benchmark runbook, monitor prompt, and proctor policy now require preserving `.sppl-benchmark/observation-ledger-summary.json`; `validate_observation_ledger.py --summary-json` remains the pre-finalizer debug path.
- Added regression coverage for valid ledgers, missing evidence, invalid `fix-skill` classification, code-quality holdout routing, and P2/P3 impact recording.
- Added regression coverage for GameSvr preflight accepting clean prepared worktrees and rejecting missing codebase maps, request hash drift, dirty state, setup-ref drift, codebase mapped-commit drift, missing doctor version evidence, doctor version mismatch, and doctor summary drift.
- Added regression coverage for prepare-time codebase-map enforcement and preflight/no-commit argument consistency.
- Added regression coverage for post-run result classification: clean holdout pass, P2/P3 proctor intervention, fix-skill observations, missing ledger, and incomplete SPPL state.
- Added regression coverage for quality review validation and for result classification when quality review is missing or below target.
- Result classification now prioritizes `fix-skill` and P2/P3 proctor intervention signals before quality-review validity, so a missing quality review cannot hide a workflow false-pass or intervention issue.
- Result collection keeps raw dirty lines but excludes monitor-owned `.sppl-benchmark/result.json`, cost sidecars, observation ledgers, and quality reviews from implementation dirty-worktree classification; locked inputs such as `.sppl-benchmark/agent-request.md` still fail dirty.
- Result collection uses `git status --porcelain --untracked-files=all` so raw dirty metadata is stable even when host Git config hides untracked files by default.
- Result collection treats `.sppl-benchmark/comparison.json` as monitor-owned metadata, so the one-shot finalize command is idempotent.
- Result collection treats `.sppl-benchmark/loss-triage.json` as monitor-owned metadata, so repeated finalizer runs do not create dirty implementation state.
- Result collection treats `.sppl-benchmark/loss-loop-entry.md` as monitor-owned metadata, so repeated loop-entry rendering does not create dirty implementation state.
- Result collection now includes five-dimension quality scores in `.sppl-benchmark/result.json`, giving result comparison the same dimension evidence as the validated quality review.
- Quality review validation now requires each dimension evidence item to cite an existing project-relative `path:line` file when loaded from `.sppl-benchmark/quality-review.*`, preventing prose-only score justifications from passing as benchmark evidence.
- Result collection now classifies runs with non-empty `scorecard.missing_evidence`, missing/empty `scorecard.evidence.fresh_test_outputs` on pass, or an obvious run-summary/scorecard status contradiction as `invalid-sppl-artifacts`.
- Result collection now writes `classification_signals` so simultaneous failures such as invalid observation ledger, invalid SPPL artifacts, invalid quality review, blocking issues, fix-skill observations, and intervention findings are preserved instead of collapsing into only the primary classification.
- Result collection now classifies non-empty `blocking-issue(s).md` files and substantive `Blocking Issues` proposal sections as `blocking-issues-present`, so agent-recorded blockers cannot be hidden by a green archive.
- Result comparison refuses promotion when the candidate has P2/P3 intervention, `fix-skill` findings, recorded blocking issues, quality below target, a required dimension below target, invalid result structure, average quality drop, or per-dimension quality drop beyond the configured historical baseline tolerance.
- Result comparison now rejects malformed or inconsistent `classification_signals`, including any result where the primary classification is absent from the signal list or `clean-holdout-pass` is combined with a failure signal.
- Result comparison accepts UTF-8 JSON files with or without a BOM, reducing Windows PowerShell handoff friction for temporary candidate or baseline files.
- Historical DPV4 GameSvr anchors for `sppl-test2` and `sppl-test5` are checked in under `docs/benchmarks/sppl/gamesvr-full-lifecycle/baselines/` so the next run has a fixed comparison target instead of a hand-picked report excerpt.
- Baseline directory loading now scans only `*result.json` files and fails when a requested baseline directory yields no result files, preventing derived comparison JSON from being treated as historical input.
- Result comparison now treats missing run ids, missing quality averages, missing quality targets, missing five-dimension scores, and malformed JSON as explicit invalid inputs instead of allowing a traceback or a weak comparison.
- GameSvr runbook, monitor prompt, and proctor policy now prefer `finalize_gamesvr_run.py --require-clean --require-promote` as the post-run gate while keeping `collect` and `compare` available for debugging.
- `finalize_gamesvr_run.py --require-clean` now requires `classification_signals=[clean-holdout-pass]`, and `--require-promote` requires both comparison verdict `promote` and triage action `promote-sppl`.

## 0.1.54 - 2026-06-16

### External Cost Sidecar Ingestion

- `run-summary.yaml.cost` now ingests optional `.sppl-benchmark/agent-run.json`, `.sppl-benchmark/cost.json`, `.sppl/cost.json`, `.sppl/agent-run.json`, or `SPPL_COST_FILE`.
- The sidecar format is compatible with the existing canary `agent-run.json` fields: `total_tokens`, `input_tokens`, `output_tokens`, `assistant_calls`, and `elapsed_seconds`.
- `.sppl-benchmark/` metadata is ignored by fresh-evidence dirty-worktree checks, so monitor cost files do not make implementation evidence stale.
- Added regression coverage for external cost ingestion and benchmark metadata isolation.

## 0.1.53 - 2026-06-16

### Cost Bucket Instrumentation

- `run-summary.yaml.cost` now separates planning, implementation, verification, archive, failed-command, workflow-repair, and archive-recovery counts from the trace.
- `scorecard.yaml` trajectory directness now uses the run-summary cost buckets instead of only total command/review-loop counts.
- Added regression coverage for workflow repair and archive recovery cost attribution.

## 0.1.52 - 2026-06-16

### Benchmark Traceability Binding

- `state init` now auto-detects `.sppl-benchmark/agent-request.md` when no explicit `--request-file` or `SPPL_REQUEST_FILE` is provided, locking the benchmark request into `.sppl/request.md`.
- `state init` imports `.sppl-benchmark/environment.json` model metadata into `change.primary_model`, so benchmark runs preserve the tested model in SPPL state.
- Benchmark request hash drift now fails closed when `environment.json.request_sha256` disagrees with the locked request file.
- Added regression coverage for benchmark request/model auto-binding.

## 0.1.51 - 2026-06-16

### Artifact Scaffold Cost Reduction

- Added `<sppl> artifact design-snapshot` to generate a schema-valid `design-snapshot.yaml` draft from the active state.
- Added `<sppl> artifact patterns` to generate a schema-valid `patterns.md` frontmatter draft and update `task-gates.yaml` pattern references.
- Generated artifact drafts intentionally contain `SPPL_TODO` placeholders, and audit gates reject those placeholders before phase exit, reducing YAML/schema repair cost without allowing placeholder content to pass.
- Added regression coverage proving scaffolded drafts validate against schema but remain blocked until placeholders are replaced with concrete evidence.

## 0.1.50 — 2026-06-16

### Schema Diagnostic Cost Reduction

- `state validate` now uses the shared schema validator instead of a duplicated implementation, so schema failures produce structured diagnostics without Python tracebacks.
- Schema validation errors now include a JSON path when available, making malformed `task-gates.yaml`, `design-snapshot.yaml`, and other SPPL artifacts cheaper to repair during long agent runs.
- Added regression coverage to ensure invalid schema artifacts report `validate FAILED` with the failing path and no traceback.

## 0.1.49 — 2026-06-16

### Submodule Evidence and Closeout Freshness

- `<sppl> evidence observe` now supports `file` and `diff` evidence for paths inside Git submodules by resolving the superproject gitlink and running the evidence command inside the submodule checkout.
- Submodule evidence records `submodule`, `submodule_path`, `submodule_head_ref`, and, for diff evidence, `submodule_base_ref`, so protocol repository changes remain auditable from the superproject task gate.
- `<sppl> archive` now regenerates `run-summary.yaml` and `scorecard.yaml` after archive path rewrite and archive command tracing, and does the same when resuming an archived `phase=archive` state.
- Added regressions for SAProto-style submodule file/diff evidence and regenerated archive summaries containing `<sppl> archive` evidence.

## 0.1.48 — 2026-06-16

### R2 Completion Guard Hardening

- `tasks.md` completion gates now reject checked items that say they were skipped, blocked, not implemented, or not verified unless they are explicitly declared as non-goals.
- `task-gates.yaml` pass results now reject evidence notes/results that describe skipped, blocked, deferred, or unverifiable work without a non-goal declaration.
- `archive -> done` now requires trusted `sppl-archive-wrapper` evidence emitted by `<sppl> archive`; manual `openspec archive` plus hand-written trace repair no longer satisfies the terminal gate.
- `<sppl> archive` is idempotent for already archived/done states and can resume an archived `phase=archive` state when the previous wrapper run moved the change but stopped before final closeout.
- Added regression coverage for r2 gamesvr proctor findings: skipped T23/T28-style completion, manual archive wrapper evidence spoofing, and repeated archive invocation.

## 0.1.47 — 2026-06-15

### Release and Evaluation Hygiene

- `manifest.yaml` 记录当前 SPPL 版本，后续按 `0.1.x` 顺序发布，不再把多轮变更长期堆积在目标 `0.2.0` 下。
- canary/flywheel 使用稳定 behavior digest；`CHANGELOG.md`、历史文档和 eval 实现不再让业务模型实验失效。
- evaluation digest 独立记录确定性测试集版本；测试变化仍需重跑 full flywheel，但不要求重跑无关的 GLM-5.1 业务样本。
- gamesvr canary 固化五个隐藏测试、兼容复验、实际模型校验，以及质量就绪/成本目标分离判定。

## 0.1.46 — 2026-06-14

### Deterministic Failure Recovery

- OpenSpec wrapper 失败时输出结构化 issue 摘要和机器报告路径，避免 Agent 将 delta/spec 错误误判为 CLI 不可用。
- request contract 新增 `force_allowed`；自动化 run 可禁用 `--force-with-reason`，contract 缺失或漂移时 fail closed。
- `archive -> done` 成为不可豁免终态；`--no-pass` 转换拒绝无意义的 force 参数。
- `sppl-hotfix` / `sppl-tweak` 直接调用时先 bootstrap 根 SPPL CLI，禁止把 `<sppl>` 当占位符后手写状态、trace 或归档目录。

## 0.1.45 — 2026-06-14

### Review Completion Integrity

- 新增 `<sppl> review assemble`，从四份 raw reviewer 输出确定性生成报告、链接 artifacts、采集 findings 并记录 trace。
- verify 默认 bundled read-only reviewer；仅高风险或显式 specialist mapping 时拆分派发。
- reviewer 表格中的 `Fixed` / `PASS` / `N/A` / `No action required` 作为通过观察，不再制造伪 P0/P1。
- P2/RISK 与 P3/NIT 只记录不返工；`severity=GAP` 不可 accepted。
- non-goal 必须带用户确认和锁定的 `non_goal_ref`；fixed finding 必须绑定通过任务及 verified evidence。
- 删除或改写 raw finding 不会清除历史问题；source SHA 漂移会重新打开 finding。

## 0.1.44 — 2026-06-14

### Immutable Request and Evidence Contracts

- `request-contract.yaml.allowed_paths` 成为不可变范围契约，覆盖 design/prepare 计划路径和 build/verify 实际改动。
- `SPPL_REQUEST_FILE` / `SPPL_REQUEST_CONTRACT` 固化原始请求、稳定 requirement ID 和必须保留的 API 术语。
- 新增 `<sppl> evidence run` 与 `<sppl> evidence observe`，原子生成 verified/observed 证据并同步 task gates/trace。
- verified test/integration/E2E 证据绑定 command、output hash、exit code、HEAD 和采集时间。
- `go-test-json` 在执行前要求 `go test -json`；命令不匹配时输出允许的 command/path 候选。

## 0.1.43 — 2026-06-13

### Truthful Critical Path Completion

- full workflow 缺少 `project-gates.yaml` 或未声明 `application_assembly.required` 时 fail closed。
- 关键路径必须绑定 verified integration/E2E evidence；observed-only 不再能完成 verify。
- `run-summary.yaml` 和 `scorecard.yaml` 从 findings、verification-pass 和 fresh evidence 推导结论。
- `<sppl> archive` 在终态前后执行 strict audit；归档路径改写同步修正内嵌 evidence 路径。
- Windows `.cmd` OpenSpec shim、delta lint 和原生 `### Requirement:` 格式完成对齐。
- Python 运行时契约调整为 3.10+。

## 0.1.42 — 2026-06-13

### Compact Artifact Layout and Recovery

- 机器产物集中到 `openspec/changes/<name>/.sppl/`，人工制品继续保留在变更目录根部。
- 新状态入口为 `.sppl/state.yaml`；status、handoff、review、archive 和路径改写兼容旧布局。
- 新增 `<sppl> status` 和 `<sppl> state checkpoint`，提供阶段、任务、最近命令、阻塞和恢复动作。
- design -> prepare 将稳定编号 Non-Goals 同步到 proposal 和 design snapshot。

## 0.1.41 — 2026-06-13

### Controller and Worker Separation

- 主控成为共享状态唯一写入者，subagent build mode 使用 Superpowers Worker 执行实现与测试。
- Worker 不可用时在实现前返回 prepare，经确认后切换 `executing-plans`；verify 不得降级为主控自审。
- 五维质量输入统一落到代码库地图、设计复用、pattern assignments、task gates 和评审证据。

## 0.1.40 — 2026-06-12

### Codebase Intelligence and Deep Reuse

- 新增项目级 `.sppl/codebase/` 地图、中央 `MANIFEST.yaml` schema 和 `<sppl> codebase status` 新鲜度检查。
- 引入 `sppl-codebase-mapper` / `sppl-pattern-mapper` 代理并通过 project-bootstrap 安装。
- full workflow 新增锁定的 `.sppl/patterns.md`，任务必须引用文件/符号级对标或记录不适用理由。
- prepare 流程调整为初始映射、writing-plans、定向补充、锁定 SHA/task refs 和门控。

## 0.1.39 — 2026-06-12

### Design Architecture Lock

- `design-snapshot.yaml` 新增 architecture 块，full workflow 的 design -> prepare 必须声明复用审查。
- architecture 路径要求仓库相对且合法；新抽象可记录显式路径。
- design handoff 锁定 snapshot SHA；漂移必须返回 design 重新确认。
- build 对实验性 architecture heuristic 只告警，真正 P0/P1 仍由 verify findings 阻断。

## 0.1.38 — 2026-06-11

### Truthful Completion

- `archive -> done` 原子设置 `status=completed`；禁止 `state set status` 伪造终态。
- `audit` 将 `phase=done` 与 `status=active|blocked` 或非法 status 记为冲突。
- 新增 `review_findings`（`task-gates.yaml`）与 `<sppl> review collect|resolve`；verify 门控读取结构化 finding，阻止 P0 + PASS。
- P0/BLOCKER finding 与 source SHA 漂移属于 non-waivable gate，`--force-with-reason` 不能绕过。
- `verification-pass` 仅由 `verify-exit` 写入；audit、guard 和 findings 门控先执行，再由同一可信操作记录 pass 并进入 archive；已有 pass 的中断状态可幂等恢复。
- `review collect` 保留 `fix_evidence`，原始评审报告 SHA 变化时重新打开 finding 并要求显式处理，避免自动采集掩盖报告漂移。
- verify 证据与 `verification-pass` 仅在最近一次 `phase_enter verify` 周期内有效；`verify -> build -> verify` 后不得复用上一轮证据。

## 0.1.37 — 2026-06-10

- `sppl-design` L2 技术路径选择要求优先复用项目已有库、模块、接口和设计模式；引入新依赖、新模块或新抽象时必须记录不复用理由。

## 0.1.36 — 2026-06-10

- 接入 `superpowers:verification-before-completion`：build/verify/archive 在声明完成、通过、ready 或 done 前，必须先核对 fresh command/report/gate evidence 并读输出；不新增 synthetic pass 事件，仍以 SPPL 现有 `command_run`、报告、gate 和 archive 输出作为证据。

## 0.1.35 — 2026-06-10

- `sppl-design` brainstorming 必须关闭 E2E Verification Contract：明确 e2e level、覆盖场景、环境准备、执行命令、通过标准与证据标准；`clarifications.md` 缺少已关闭 `L4.E2E` 条目会阻断 `design -> prepare`，`design-snapshot.yaml.e2e` schema 新增 level/coverage/environment/execution_standard 必填字段；`e2e.level=none` 必须与 `verification.e2e.required=false` 一致。
- `sppl-prepare` / `sppl-build` 对齐该契约：prepare 必须展开到 `verification-guide.md` / `task-gates.yaml`，build 退出前必须按设计 e2e 契约记录命令和 `e2e_test` 证据。
- `sppl-verify` 停止条件补充 actor/artifact/verify_ritual 伪通过场景，要求评审 trace 指向 raw subagent 输出。

## 0.1.34 — 2026-06-09

- 停止条件瘦身：根 `sppl` 仅保留跨阶段反模式（~12 条）；各 phase skill 只留本阶段特有项，删除 `guard` 失败、不得 archive 等显而易见或与 CLI 重复条目。

## 0.1.33 — 2026-06-09

- 新增 `reference/verify-agent-mapping.md`（发现/映射/派发/trace 命令）；`review-policy.md` 补报告模板与严重级别；`sppl-verify` 瘦身为步骤清单，细节下沉 reference。

## 0.1.32 — 2026-06-09

- `state set` 在 design 之外禁止修改 `verification.e2e.*` / `configuration.status`（除非 `--user-confirmed`）；`guard` 用 `design-snapshot.yaml` 检测 `design_contract_drift`，防止 Agent 手改 `.sppl.yaml` 绕过 e2e。
- `sppl-build` / `sppl-verify` / `sppl-design`：e2e 环境不可用时应 `e2e_snapshot_status=blocked`，不得把 `required` 改为 false。
- 新增 `<sppl> verify-exit`：audit + guard + set-phase archive；`guard` 输出 `verify_exit_pending` / `verify_ritual`（报告已写但证据链或 `state set` 缺失、或 trace 用 `result=` 伪造）。
- `state trace` 拒绝带引号的 `type=` 以及仅有 `result=` 无 `artifact=` 的 `evidence_added`。
- verify 硬门控：评审证据 `spec-conformance` / `test-audit` / `correctness-review` / `maintainability-review` 必须 `--actor subagent:<role>` 且 artifact 指向 `.sppl/subagents/<role>.md` raw 输出；`correctness`/`maintainability` 须先有 `review_loop`；报告须含 subagent 评审表头，阻止主 agent 自写 md 后伪造通过。

## 0.1.31 — 2026-06-09

- `guard` 新增 `openspec_path` 警告：变更进行中主树 `openspec/specs/` 已有修改但 `changes/<name>/specs/` 为空时提示路径/时机错误。
- `sppl-design` / `sppl-prepare` 明确 delta spec 必须在变更目录；prepare 出现 handoff drift 应回 design，不要在 prepare 重跑 handoff。
- `sppl-build` / 主路由：明确「T10/文件结构总结」不等于 build 退出；用户追问「为什么停了」时须继续步骤 12（validate/guard/set-phase）而非只加载路由器解释。
- 新增 `<sppl> build-exit`：一条命令完成 task-gates validate、openspec validate、guard、set-phase verify；`guard` 在违规暂停时输出 `build_exit_pending: true`。

## 0.1.30 — 2026-06-09

- `--force-with-reason` 现需 `--user-confirmed`（或 `SPPL_ALLOW_FORCE=1`），防止 Agent 在 `guard` 失败时自行绕过门控。
- `guard` 在 prepare 阶段输出 `handoff_drift` 逐文件 hash 差异；`next_action` 明确禁止擅自 force。
- 主路由与 `sppl-prepare`：澄清「自动推进」= `guard` 通过后再 `set-phase`；`audit --strict` 对 `force-with-reason` 记为冲突。

## 0.1.29 — 2026-06-09

- `sppl_guard` 新增 `empty_shell` 检测：`phase=open` 且无实质 OpenSpec 制品、无 `openspec-delegation` 时标记为残留壳。
- `sppl-open` 与主路由：检测到 `empty_shell: true` 时暂停并向用户二选一（补齐 vs 废弃重来），禁止 Agent 自动删目录。

## 0.1.28 — 2026-06-09

- `sppl-open` 新增「部分变更恢复」：`.sppl.yaml` 已存在但缺 `proposal.md` / 委托证据、且 `openspec new change` 报 already exists 时，用 `openspec instructions proposal`（或 `<sppl> openspec instructions`）补齐，可补写缺失的 `.openspec.yaml` 变更壳。

## 0.1.27 — 2026-06-09

- `sppl-open` 对齐 OpenSpec 1.2 OPSX 命名：`/opsx:explore`、`openspec new change`；明确 OPSX 文件由 project-bootstrap 保证。

## 0.1.26 — 2026-06-09

- 将 packed 源目录 `agents/` 重命名为 `phases/`，与安装后扁平化的 phase skill 语义一致；`manifest.yaml` 与 `verify_sppl_skill_pack` 同步更新。
- `prune_runtime_paths` 新增 `sppl/phases`，并保留 `sppl/agents` 以清理旧误装路径。

## 0.1.25 — 2026-06-09

- `project-gates.yaml` 的 `test_reports` 解析失败（不可读、非 list、条目缺 format/path）现在会阻断 `build -> verify`，不再静默跳过。
- `test_reports.path` 与 `verified.output_ref` 统一规范化路径分隔符，避免 Windows 反斜杠配置被误判为未引用。
- `_schema_validate.shape_validate` 补齐 string `minLength` / `maxLength` fallback，确保无 `jsonschema` 时 design snapshot 空字段仍会被拒绝。
- `prepare -> build` 检测 pre-0.1.24 `design-context.json` 缺少 `scope_task_ids`，提示 rerun design handoff。
- `verify_sppl_skill_pack` 补齐 kernel 脚本清单（`_handoff`、`_schema_validate`、`_test_report`、`_preconditions`、`sppl_audit`）。

## 0.1.24 — 2026-06-09

- `design-snapshot` schema 校验：`jsonschema` 不可用时改用 `_schema_validate.shape_validate` fallback，不再静默放行。
- `project-gates.yaml.test_reports` 硬门控：配置后要求报告文件存在、可解析，且被 pass 任务的 `verified` evidence 引用。
- Go test JSON 解析仅统计带 `Test` 字段的事件，package-level pass 不再误判为已执行测试。
- `prepare -> build` handoff 改为 tasks.md scope-normalized hash：忽略 checkbox、允许新增 task id，但 design 锁定的任务文本漂移仍会阻断。

## 0.1.23 — 2026-06-09

- 内核硬化：`handoff_lock_errors` 在 `design -> prepare` 与 `prepare -> build` 校验 handoff hash 漂移；`audit --strict` 对漂移非零退出。
- 新增 `design-snapshot.yaml` schema 与 `design -> prepare` 门控，锁定接口/副作用/风险/边界/配置/e2e/回滚/capability 映射。
- 抽取 `_handoff.py` 共享 hash 逻辑；handoff sources 纳入 `design-snapshot`。
- 新增 `_test_report.py`：按 `project-gates.yaml.test_reports` 解析 pytest-json / junit-xml / go-test-json，强化 `verified` 测试证据。

## 0.1.22 — 2026-06-09

- `sppl-open` 恢复逻辑与轻量 workflow 对齐：`phase: open` 时跳过 OPSX/init，`phase` 已前进时立即停止并交还路由器。
- `sppl-build` 补充 hotfix 恢复路径：进入 verify 前须记录 `root-cause-eliminated`（与 `sppl-hotfix` 步骤 8 一致）。

## 0.1.21 — 2026-06-09

- 新建变更路由改为先选择 workflow：`full` 进入 `sppl-open`，`hotfix`/`tweak` 直接进入对应轻量 workflow。
- `sppl-open` 限定为 full workflow 入口，初始化命令固定 `--workflow full`。
- `sppl-hotfix` 与 `sppl-tweak` 将已有状态恢复检查提前到首步，避免 open 阶段恢复时重复 OPSX 创建或 `state init`。

## 0.1.20 — 2026-06-09

- 抽出 `_preconditions.py`，让 `sppl_guard.py` 与 `sppl_state.py set-phase/advance` 复用同一套阶段退出前置条件。
- hotfix/tweak 恢复路由改为只在 `phase: open` 使用预设 skill；进入 build/verify/archive 后按 phase 路由。
- light workflow 新增 `change.base_ref` 门禁，升级检查使用 baseline diff 覆盖已提交实现改动。
- `sppl-verify` 改用 `<sppl> openspec validate` wrapper 记录 OpenSpec 校验证据，开头仅运行 audit，退出前再运行 guard。

## 0.1.19 — 2026-06-09

- 证据与 OpenSpec 门禁加固：`_task_gates_errors` 强制 pass 任务必须有 observed/verified 证据，`task_gates_hardening_errors` 交叉校验 observed command 与 build trace、verified output_ref 文件存在性。
- `transition_precondition_errors` 同步纳入 `tasks_md_vs_task_gates_conflict` 冲突检测，set-phase 不再依赖 guard 单独诊断。
- `_light_workflow_open_errors` 新增 `change.base_ref` 必填检查，hotfix/tweak 在 open 出口必须有基线引用。
- guard 重构为 phase-exit precondition check：复用 `transition_precondition_errors` 获取硬门控错误，并额外输出 tasks_md / evidence_quality 诊断；任一异常都会返回非零。

## 0.1.18 — 2026-06-08

- 轻量工作流全面加固：hotfix/tweak 统一 open 出口门禁（tasks/task_gates 文件存在、复现证据或意图声明），`sppl-hotfix`/`sppl-tweak` SKILL.md 补充 guard 调用。
- Phase 路由修复：`prepare` 完成后正确路由到 `sppl-build`；`build -> verify` 必须满足前置条件才允许推进；`design` 澄清门禁强制 `clarifications.md` 关闭所有 open/pending 项。
- 运行摘要自动化：`sppl_summary.py` 从 trace 推导命令数、review loop、失败/恢复数量；`sppl-archive` 通过 `<sppl> summary` 生成 `run-summary.yaml` 并 schema 校验。
- 新增 workflow e2e smoke tests 覆盖 full/hotfix/tweak 关键路径。

## 0.1.17 — 2026-06-08

- Phase 门控全面加固：各阶段退出前统一运行 `guard` + `set-phase`，避免子 skill 绕过预审。
- Archive 闭环重构：`<sppl> archive` 一键执行 summary/scorecard 校验 → `openspec archive` → 路径改写 → `set-phase --to done`，禁止手传 `--skip-specs`/`--no-validate`。
- Verify 阶段重写：subagent 调度（conformance-checker / test-auditor / correctness / maintainability），P0/BLOCKER 必须修、P1/GAP 无 justification 则阻塞；dirty worktree 检查返回 build；`return_to_build` + `clarification_needed` 失败路由到 design/prepare/build。
- Verify 阶段新增 OpenSpec 校验证据：通过 `openspec validate --strict --json` 后记录 `evidence_added type=openspec-validate-pass`。

## 0.1.16 — 2026-06-03

- Build 阶段新增工作区隔离确认：`execution.isolation=branch` 需确认在实现分支上，`worktree` 需确认当前目录是目标 worktree，记录 `workspace-isolation-confirmed` 证据。
- Build 阶段集成 subagent-driven-development / executing-plans 两种执行模式，支持团队多 agent 协作。
- 任务执行逐项记录：`command_run` 记录成功命令，`task_failed`/`task_recovered` 成对记录失败恢复。
- 新增 `.sppl/build-checkpoint.yaml` 长任务恢复索引，上下文接近压缩时写入当前进度。

## 0.1.15 — 2026-06-02

- Prepare 阶段新增执行策略确认：`execution.isolation`（branch/worktree）、`execution.build_mode`（subagent-driven-development/executing-plans）、`execution.tdd_policy`（strict/characterization/exempt-with-reason）需用户确认后设置。
- 多任务/跨模块/长时间任务推荐 subagent-driven-development，否则推荐 executing-plans。
- `prepare -> build` 校验 `tasks.md` 与 `task-gates.yaml` 任务 ID 覆盖一致性，缺少映射则阻塞推进。

## 0.1.14 — 2026-06-02

- Design 阶段硬门控：`review-design` 命令自动写入 `review.design.*` 状态和 `design-coverage-review`/`design-adversarial-review` trace 证据；blockers 非 `none` 或 reviewer 未设置则 `design -> prepare` 阻塞。
- `sppl-design` 要求设计评审通过后记录 `user-confirmation` 证据，缺少用户确认不得推进。
- 新增 pre-design handoff 模式，`sppl_handoff.py --mode pre-design` 生成 brainstorming 输入上下文。

## 0.1.13 — 2026-06-01

- Open 阶段强化：`/opsx:explorer` 输出写入 `exploration.md` 并记录 `opsx-exploration` trace 证据，作为 design brainstorming 输入。
- `sppl-open` 强制 `guard` 通过后才 `set-phase`，补充 `REQUIRED NEXT SKILL` 自动推进指令。
- `sppl-design` 预设计 handoff 生成前置于 brainstorming，修正 typo，统一 tool contract 引用。

## 0.1.12 — 2026-06-01

- 全部 SKILL.md 与参考文档翻译为简体中文（从英文迁移），统一术语和表达风格。
- 主路由 skill 重构：决策核心改为文件状态驱动，新增活跃变更发现、workflow 选择矩阵、自动推进规则；动态定位 `sppl.py` 脚本（支持 POSIX find / Windows 固定路径 / 环境变量）。
- 新增 runtime-contract.md 定义 Python 运行时契约，禁止直接调用内部脚本、手动编辑 `.sppl.yaml` phase/gates 字段。

## 0.1.11 — 2026-05-29

- `tasks.md` 作为任务完成状态唯一事实源（P0.3）：`build -> verify`、`verify -> archive`、`archive -> done` 全部要求 `tasks.md` 条目标记为 `[x]`。
- 证据级别硬门控（P0.4）：每个 pass 任务至少有一个 `observed` 或 `verified` 证据，纯 `claimed` 不能通过阶段转换。
- 工作区隔离门控（P1.1）：`build -> verify` 需 `workspace-isolation-confirmed` 证据。
- 失败任务闭环（P1.2）：`verify -> archive` 校验 `task_failed` 与 `task_recovered` 成对出现。
- 证据质量硬门控（P2.3）：`observed` 证据的 command 必须匹配 build 阶段 `command_run`；`verified` 的 `output_ref` 必须指向存在的非空文件。

## 0.1.10b — 2026-05-28

- 新增跨版本 Python 启动器 `sppl.py`，按 `sys.executable > SPPL_PYTHON > py -3.12..3.8 > python3.12..3.8` 顺序自动选择解释器。
- 禁止手动编辑 `.sppl.yaml` phase/gates 字段，所有状态变更必须通过 `<sppl>` 工具完成。

## 0.1.10 — 2026-05-28

- `design -> prepare` 新增配置所有权与任务级 e2e 决策门禁：必须填写 `configuration.status` 和 `verification.e2e.*`；未知配置/e2e 需求应回到澄清而不是臆造。
- `prepare -> build` 在任务要求 e2e 时新增 `environment.e2e_snapshot_status` 门禁；`sppl_doctor.py` 可从 state 与 `openspec/project-gates.yaml` 收集 e2e 命令、服务与 fixture 检查。
- 新增 `sppl_score.py`、`scorecard-yaml.schema.json` 与 `artifacts.scorecard`，archive 完成前必须生成 `scorecard.yaml`，把 trace/run-summary/baseline 转成 10 维评分骨架并保留缺失证据。
- 迁移注意：存量 `.sppl.yaml` 需要补齐 `configuration:`, `verification:`, `environment.e2e_snapshot_status` 和 `artifacts.scorecard`，否则新版 schema/门禁会拒绝推进。

## 0.1.9 — 2026-05-28

- 明确 SPPL 是 OPSX/OpenSpec 与 Superpowers 的 wrapper，新增 `skills/sppl/reference/delegation-policy.md`。
- `open`、`design`、`prepare` 阶段推进新增委托证据门禁：`openspec-delegation`、`superpowers-brainstorming`、`superpowers-writing-plans`。
- 新增 `sppl_handoff.py`，从 OpenSpec 与 Superpowers 源产物生成 `.sppl/handoff/design-context.json` 并回写 `.sppl.yaml.handoff`；同时追加 `evidence_added type=sppl-handoff` trace，使 handoff 自身在 trace.jsonl 中可审计。
- 阶段 skill、设计文档和 eval 同步禁止用普通对话或 SPPL 模板替代 OPSX/OpenSpec/Superpowers。
- 迁移注意：`.sppl.yaml` schema 新增必填的 `handoff:` 块（`design_context` / `hash` / `generated_at` 默认 `null`）。`sppl_state.py init` 已自动写入；存量 `.sppl.yaml` 需要手动补齐该块或重新初始化，否则会被 `validate` 拒绝。

## 0.1.8 — 2026-05-28

- `sppl-design` 新增 L0-L5 渐进式分层询问协议：需求复述、调用链路、技术路径、范围边界、Plan 预览、Todo 粒度。
- `sppl_state.py` 对带层级标记的 `clarifications.md` 项执行顺序门禁：层级必须按 `L0 -> L5` 非降序推进，且不得跳过最高层级之前的前置层级。
- 新增 `skills/sppl/reference/layered-inquiry.md` 和 eval 覆盖乱序、跳层与正常顺序场景。

## 0.1.7 — 2026-05-28

- `full` 工作流的 `design -> prepare` 新增强制 `clarifications.md` 门禁：至少登记一个澄清项，且不得包含 `open` 或 `pending` 状态。
- 新增 `clarification_needed` trace 事件；回退到 `design` 前必须先记录该事件，使需求疑问回流成为可审计的正常路径。
- `sppl-design`、`sppl-prepare`、`sppl-build`、`sppl-verify` 和 eval 文档同步更新 clarification loop 契约。

## 0.1.6 — 2026-05-28

- `prepare` 阶段新增通用 `baseline-snapshot.yaml` 产物，用于记录进入 build 前的领域无关执行基线。
- `sppl_doctor.py` 新增 `--snapshot`、`--out`、`--update-state`，可生成 baseline snapshot 并更新 `artifacts.baseline_snapshot` 与 `environment.baseline_status`。
- `.sppl.yaml`、state schema、prepare 契约和 eval 同步纳入 baseline snapshot 校验。

## 0.1.5 — 2026-05-27

- 归档流程新增硬性校验：只有成功记录 `openspec archive` 后，才能从 `archive` 进入 `done`。
- 新增 `sppl_state.py rewrite-paths`，用于在归档目录移动后批量改写 `.sppl.yaml` 的 `artifacts.*` 路径，并保持幂等。
- `sppl-archive` 与主 `sppl` 文档补充归档、路径改写和完成阶段的标准流程。
- Eval 覆盖归档命令校验、路径改写幂等性，以及对应的 skill-pack 检查。

## 0.1.4 — 2026-05-27

- 阶段推进新增更多硬性前置条件：用户确认、任务清单覆盖、执行字段完整性和失败任务闭环。
- `prepare -> build` 会校验 `tasks.md` 与 `task-gates.yaml` 的任务 ID 一致，并要求 `build_mode`、`tdd_policy`、`base_ref` 已填写。
- `verify -> archive` 会阻止存在未恢复的 `task_failed` 事件继续推进。
- 抽出多组校验 helper，让每条 Artifact Contract 都有对应的实现和测试覆盖。

## 0.1.3 — 2026-05-27

- `sppl_state.py set-phase` 开始检查阶段退出条件，统一复用 `PHASE_REQUIREMENTS`。
- 新增 `sppl_state.py advance`，作为推荐的受控前进命令。
- 新增 `--force-with-reason` 兜底参数，强制推进时会把原因和缺失要求写入 trace。
- `sppl_guard.py` 复用共享校验逻辑，主 `sppl` 文档同步说明受控推进命令。

## 0.1.2 — 2026-05-27

- 新增 `Skill Composition Rules`，明确 SPPL 是工作流控制器，辅助 skill 不能绕过阶段门禁或直接改状态。
- 所有子 skill 新增 `Tools` 和 `Artifact Contract`，统一输入、输出、校验和阻塞条件。
- 补充辅助 skill 使用边界，避免 `superpowers:*` helper 推进 SPPL 阶段。
- Eval 新增 Artifact Contract、组合规则和绝对路径校验。
- 将文档中的模糊相对路径改为 `skills/sppl/...` 绝对仓库路径。

## 0.1.1 — 2026-05-27

- 按 ADK skill 设计模式审查结果调整文档，补充 Pipeline、Reviewer、Inversion、Generator、Tool Wrapper 的映射。
- 主 `sppl` skill 新增 `Design Model`、`Workflow Selection` 和路由优先级说明。
- `sppl-verify`、`sppl-archive` 补齐 `Entry Conditions`。
- 修复 `sppl-hotfix`、`sppl-tweak` 中 Markdown 表格被空行打断的问题。

## [0.1.0] — 2026-05-27

- 初始实现 SPPL harness workflow skill pack。
- 新增主路由 skill `sppl`，负责阶段路由、恢复规则、红旗和常见错误。
- 新增六个完整流程阶段 skill：`sppl-open`、`sppl-design`、`sppl-prepare`、`sppl-build`、`sppl-verify`、`sppl-archive`。
- 新增两个预设流程：`sppl-hotfix` 和 `sppl-tweak`。
- 新增状态、证据、审查策略和 trace 事件等参考契约，以及对应 JSON Schema。
- 新增 `sppl_state.py`、`sppl_guard.py`、`sppl_doctor.py` 等 Python 辅助脚本和 eval 资产。
- 明确 `.sppl.yaml`、`task-gates.yaml`、`trace.jsonl`、`run-summary.yaml` 的职责边界。

## Pre-0.1.0 — 2026-05-26

- 设计阶段提交，用于沉淀 SPPL 工作流设计、状态 schema、跨模型审查和追踪规范。
- 相关设计文档位于 `docs/superpowers/specs/2026-05-26-sppl-harness-workflow-design.md`。
