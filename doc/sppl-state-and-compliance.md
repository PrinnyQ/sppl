# SPPL 状态与指令遵循追踪图

这份图用于同时追踪两件事：

1. 任务在 SPPL 中的时序推进：`open -> design -> prepare -> build -> verify -> archive -> done`。
2. skill 指令遵循率：每个阶段是否按入口条件、硬规则、产物契约、trace 事件和验证证据执行。

## 最大完整状态机（全量视图）

这张图把 Router、full workflow、hotfix、tweak、design L0-L5、回流和遵循率采集全部放在一起。它信息最全，但会比后面的拆分图更密，适合做全局索引。

```mermaid
%%{init: {"flowchart": {"htmlLabels": true, "curve": "basis", "nodeSpacing": 36, "rankSpacing": 44}} }%%
flowchart TB
  Start([用户触发 @sppl]) --> Router[sppl Router<br/>定位 active change<br/>读取 .sppl/state.yaml / trace.jsonl]
  Inputs[状态输入<br/>.sppl/state.yaml<br/>trace.jsonl<br/>OpenSpec artifacts] -.-> Router
  Install[安装展开<br/>manifest.yaml<br/>9 个 runtime skills] -.-> Router
  Router --> Dispatch{workflow + phase 路由}

  Dispatch -->|workflow=full| Open
  Dispatch -->|workflow=hotfix| HotfixStart
  Dispatch -->|workflow=tweak| TweakStart
  Dispatch -->|phase=done| Done

  subgraph FullWorkflow[full workflow]
    direction TB
    Open[open<br/>sppl-open] -->|proposal.md| Design[design<br/>sppl-design]

    subgraph DesignInquiry[design L0-L5 分层询问]
      direction TB
      L0[L0 需求复述 / 概念对齐] --> L1[L1 调用链路 / 上下游确认]
      L1 --> L2[L2 技术路径选择]
      L2 --> L3[L3 范围边界判定]
      L3 --> L4[L4 Plan 预览]
      L4 --> L5[L5 Todo 粒度确认]
    end

    Design --> Brainstorm[superpowers:brainstorming]
    Design --> DesignInquiry
    DesignInquiry --> DesignArtifacts[proposal / clarifications / tasks / specs / design_doc]
    DesignArtifacts --> DesignGate[design gate<br/>closed clarifications<br/>user-confirmation]
    DesignGate --> Prepare[prepare<br/>sppl-prepare]

    Prepare --> WritingPlans[superpowers:writing-plans]
    Prepare --> PrepareArtifacts[prepare.md<br/>verification-guide.md<br/>task-gates.yaml<br/>baseline-snapshot.yaml]
    PrepareArtifacts --> PrepareGate[prepare gate<br/>task coverage<br/>build_mode / tdd_policy / base_ref]
    PrepareGate --> Build[build<br/>sppl-build]

    Build --> BuildHelpers[TDD / executing-plans<br/>systematic-debugging]
    BuildHelpers --> BuildEvidence[task_results<br/>command_run<br/>task_failed / task_recovered]
    BuildEvidence --> BuildGate[build gate]
    BuildGate --> Verify[verify<br/>sppl-verify]

    Verify --> VerifyReports[verification-report.md<br/>review-report.md<br/>maintainability-report.md]
    VerifyReports --> VerifyGate{verify gate}
    VerifyGate -->|pass| Archive[archive<br/>sppl-archive]
    VerifyGate -.实现问题.-> Build
    VerifyGate -.需求歧义.-> Design
    Prepare -.需求歧义.-> Design
    Build -.需求歧义.-> Design

    Archive --> ArchiveEvidence[run-summary.yaml<br/>openspec archive<br/>rewrite-paths]
    ArchiveEvidence --> Done
  end

  subgraph HotfixWorkflow[hotfix workflow]
    direction TB
    HotfixStart[hotfix start] --> HotfixEvidence[复现 bug<br/>或记录不可复现原因]
    HotfixEvidence --> HotfixBuild[systematic-debugging<br/>最小修复]
    HotfixBuild --> HotfixVerify[task-gates<br/>verification-report]
    HotfixVerify -->|pass| HotfixArchive[run-summary<br/>archive]
    HotfixVerify -.return_to_build.-> HotfixBuild
    HotfixArchive --> Done
  end

  subgraph TweakWorkflow[tweak workflow]
    direction TB
    TweakStart[tweak start] --> TweakIntent[记录 no-behavior-change intent]
    TweakIntent --> TweakBuild[最小改动]
    TweakBuild --> TweakVerify[轻量验证]
    TweakVerify -->|pass| TweakArchive[run-summary<br/>archive]
    TweakVerify -.return_to_build.-> TweakBuild
    TweakArchive --> Done
  end

  Done([done / archived]) --> Compliance[Compliance 采集<br/>phase order<br/>hard rules<br/>artifacts<br/>trace<br/>verification evidence<br/>recovery closure]
  Compliance --> Summary[run-summary.yaml<br/>instruction_compliance]

  classDef routerStyle fill:#dbeafe,stroke:#1565C0,color:#111827,stroke-width:2px;
  classDef fullStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef helperStyle fill:#ede9fe,stroke:#6d28d9,color:#111827,stroke-width:1px;
  classDef artifactStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1px;
  classDef decisionStyle fill:#fff7ed,stroke:#c2410c,color:#111827,stroke-width:2px;
  classDef terminalStyle fill:#f3f4f6,stroke:#374151,color:#111827,stroke-width:2px;
  class Router,Dispatch routerStyle;
  class Open,Design,Prepare,Build,Verify,Archive,HotfixStart,HotfixEvidence,HotfixBuild,HotfixVerify,HotfixArchive,TweakStart,TweakIntent,TweakBuild,TweakVerify,TweakArchive fullStyle;
  class Brainstorm,WritingPlans,BuildHelpers helperStyle;
  class Inputs,Install,DesignArtifacts,PrepareArtifacts,BuildEvidence,VerifyReports,ArchiveEvidence,Compliance,Summary artifactStyle;
  class DesignGate,PrepareGate,BuildGate,VerifyGate decisionStyle;
  class Start,Done terminalStyle;
```

## 整体大状态机


这张图保留 SPPL 顶层时序，完整展示 `full` 的 `open -> design -> prepare -> build -> verify -> archive -> done`；每个 phase 内部细节放到后面的局部模块。

```mermaid
%%{init: {"flowchart": {"htmlLabels": true, "curve": "basis", "nodeSpacing": 42, "rankSpacing": 48}} }%%
flowchart TB
  Start([用户触发 @sppl]) --> Router[Router<br/>定位 change<br/>读取 .sppl/state.yaml / trace.jsonl]
  Router --> Route{workflow / phase}

  Route -->|full| Open[open<br/>sppl-open]
  Open -->|proposal.md| Design[design<br/>sppl-design]
  Design -->|clarifications closed<br/>user-confirmation| Prepare[prepare<br/>sppl-prepare]
  Prepare -->|plan + task-gates<br/>baseline ready| Build[build<br/>sppl-build]
  Build -->|task_results pass| Verify[verify<br/>sppl-verify]
  Verify -->|reports pass| Archive[archive<br/>sppl-archive]
  Archive -->|openspec archive| Done([done])

  Route -->|hotfix| HotfixRef[hotfix workflow<br/>详见局部模块]
  Route -->|tweak| TweakRef[tweak workflow<br/>详见局部模块]
  Route -->|phase=done| Done
  HotfixRef --> Done
  TweakRef --> Done

  Verify -.实现问题.-> Build
  Prepare -.需求歧义.-> Design
  Build -.需求歧义.-> Design
  Verify -.需求歧义.-> Design

  Done --> Compliance[Compliance<br/>读取 trace + artifacts]
  Compliance --> Summary[run-summary.yaml<br/>instruction_compliance]

  classDef routerStyle fill:#dbeafe,stroke:#1565C0,color:#111827,stroke-width:2px;
  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef altStyle fill:#f0f9ff,stroke:#0369a1,color:#111827,stroke-width:2px;
  classDef scoreStyle fill:#fff7ed,stroke:#c2410c,color:#111827,stroke-width:2px;
  classDef terminalStyle fill:#f3f4f6,stroke:#374151,color:#111827,stroke-width:2px;
  class Router,Route routerStyle;
  class Open,Design,Prepare,Build,Verify,Archive phaseStyle;
  class HotfixRef,TweakRef altStyle;
  class Compliance,Summary scoreStyle;
  class Start,Done terminalStyle;
```

## 局部模块：Phase / Artifact / Skill 映射总览

这组图对应你说的“SPPL 状态机挂载所有 phase、artifacts、helper skills”的视角。总览只列 phase，具体挂载关系拆到每个 phase 的小图里，避免单图过密。

```mermaid
flowchart LR
  SPPL[SPPL 状态机]
  SPPL --> Open[open]
  SPPL --> Design[design]
  SPPL --> Prepare[prepare]
  SPPL --> Build[build]
  SPPL --> Verify[verify]
  SPPL --> Archive[archive]
  SPPL --> Done[done]

  classDef rootStyle fill:#dbeafe,stroke:#1565c0,color:#111827,stroke-width:2px;
  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  class SPPL rootStyle;
  class Open,Design,Prepare,Build,Verify,Archive,Done phaseStyle;
```

### Phase 映射：open

```mermaid
flowchart TB
  Open[open<br/>sppl-open]
  Open --> State[.sppl/state.yaml]
  Open --> Trace[trace.jsonl<br/>phase_enter open]
  Open --> Proposal[proposal.md 草稿]
  Open --> Gate[open gate<br/>proposal + trace]

  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef artifactStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1px;
  class Open phaseStyle;
  class State,Trace,Proposal,Gate artifactStyle;
```

### Phase 映射：design

```mermaid
flowchart TB
  Design[design<br/>sppl-design]
  Design --> Brainstorm[superpowers:brainstorming]
  Design --> Clarifications[clarifications.md<br/>L0-L5 closed]
  Design --> OpenSpec[OpenSpec artifacts]
  OpenSpec --> Proposal[proposal.md]
  OpenSpec --> OptionalDesign[design.md 可选]
  OpenSpec --> Tasks[tasks.md]
  OpenSpec --> Specs[specs/*/spec.md]
  Design --> DesignDoc[docs/superpowers/specs/*-design.md]
  Design --> Confirmation[evidence_added<br/>type=user-confirmation]

  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef artifactStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1px;
  classDef skillStyle fill:#ede9fe,stroke:#6d28d9,color:#111827,stroke-width:1px;
  class Design phaseStyle;
  class Clarifications,OpenSpec,Proposal,OptionalDesign,Tasks,Specs,DesignDoc,Confirmation artifactStyle;
  class Brainstorm skillStyle;
```

### Phase 映射：prepare

```mermaid
flowchart TB
  Prepare[prepare<br/>sppl-prepare]
  Prepare --> WritingPlans[superpowers:writing-plans]
  Prepare --> PrepareMd[prepare.md]
  Prepare --> VerificationGuide[verification-guide.md]
  Prepare --> TaskGates[task-gates.yaml]
  Prepare --> Baseline[baseline-snapshot.yaml]
  Prepare --> ExecFields[execution fields<br/>build_mode / tdd_policy / base_ref]

  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef artifactStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1px;
  classDef skillStyle fill:#ede9fe,stroke:#6d28d9,color:#111827,stroke-width:1px;
  class Prepare phaseStyle;
  class PrepareMd,VerificationGuide,TaskGates,Baseline,ExecFields artifactStyle;
  class WritingPlans skillStyle;
```

### Phase 映射：build

```mermaid
flowchart TB
  Build[build<br/>sppl-build]
  Build --> TDD[superpowers:test-driven-development]
  Build --> Exec[superpowers:executing-plans]
  Build --> Debug[superpowers:systematic-debugging]
  Build --> TaskResults[task-gates.yaml<br/>task_results]
  Build --> CommandRun[trace command_run]
  Build --> FailRecover[task_failed / task_recovered]

  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef artifactStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1px;
  classDef skillStyle fill:#ede9fe,stroke:#6d28d9,color:#111827,stroke-width:1px;
  class Build phaseStyle;
  class TaskResults,CommandRun,FailRecover artifactStyle;
  class TDD,Exec,Debug skillStyle;
```

### Phase 映射：verify

```mermaid
flowchart TB
  Verify[verify<br/>sppl-verify]
  Verify --> TaskGateCheck[task-gates 检查]
  Verify --> SpecCheck[spec conformance]
  Verify --> Review[review / code-review]
  Verify --> VerificationReport[verification-report.md]
  Verify --> ReviewReport[review-report.md]
  Verify --> Maintainability[maintainability-report.md]
  Verify --> Routing[return_to_build<br/>或 clarification_needed]

  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef artifactStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1px;
  classDef skillStyle fill:#ede9fe,stroke:#6d28d9,color:#111827,stroke-width:1px;
  class Verify phaseStyle;
  class TaskGateCheck,SpecCheck,VerificationReport,ReviewReport,Maintainability,Routing artifactStyle;
  class Review skillStyle;
```

### Phase 映射：archive / done

```mermaid
flowchart TB
  Archive[archive<br/>sppl-archive]
  Archive --> RunSummary[run-summary.yaml]
  Archive --> OpenSpecArchive[openspec archive]
  Archive --> RewritePaths[rewrite-paths]
  Archive --> Done[done]
  Done --> ArchivedState[archived state<br/>不可自动 reopen]

  classDef phaseStyle fill:#ecfdf5,stroke:#047857,color:#111827,stroke-width:2px;
  classDef artifactStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1px;
  classDef terminalStyle fill:#f3f4f6,stroke:#374151,color:#111827,stroke-width:2px;
  class Archive phaseStyle;
  class RunSummary,OpenSpecArchive,RewritePaths,ArchivedState artifactStyle;
  class Done terminalStyle;
```



## 局部模块：Router 与恢复


```mermaid
stateDiagram-v2
  direction TB
  [*] --> LocateChange: 用户触发 @sppl
  LocateChange --> ReadState: 找到 active change
  LocateChange --> NewChange: 没有 active change
  NewChange --> SelectWorkflow: 选择 full / hotfix / tweak
  ReadState --> ValidateState: 读取 .sppl/state.yaml + trace.jsonl
  ValidateState --> AskRepair: 状态缺失或不一致
  AskRepair --> ValidateState: 用户确认修复
  ValidateState --> RoutePhase: 状态可信
  SelectWorkflow --> RoutePhase
  RoutePhase --> [*]: 分派到 phase skill
```

## 局部模块：Full Workflow 时序

```mermaid
stateDiagram-v2
  direction LR
  [*] --> Open: sppl-open
  Open --> Design: proposal.md + advance --to design
  Design --> Prepare: clarifications closed + user-confirmation
  Prepare --> Build: plan + task-gates + baseline + execution fields
  Build --> Verify: task_results pass + command_run evidence
  Verify --> Archive: reports pass + no open failures
  Archive --> Done: run-summary + openspec archive exit 0
  Verify --> Build: return_to_build
  Prepare --> Design: clarification_needed + --no-pass
  Build --> Design: clarification_needed + --no-pass
  Verify --> Design: clarification_needed + --no-pass
  Done --> [*]
```

## 局部模块：Design 分层询问

```mermaid
stateDiagram-v2
  direction TB
  state "L0 需求复述 / 概念对齐" as L0
  state "L1 调用链路 / 上下游确认" as L1
  state "L2 技术路径选择" as L2
  state "L3 范围确认 / 边界判定" as L3
  state "L4 Plan 预览" as L4
  state "L5 Todo 粒度确认" as L5

  [*] --> L0
  L0 --> L1: L0 closed
  L1 --> L2: L1 closed
  L2 --> L3: L2 closed
  L3 --> L4: L3 closed
  L4 --> L5: L4 closed
  L5 --> DesignArtifacts: L5 closed
  DesignArtifacts --> UserConfirm: proposal / tasks / specs / design_doc
  UserConfirm --> [*]: evidence_added type=user-confirmation

  L0 --> Blocked: open / pending
  L1 --> Blocked: open / pending
  L2 --> Blocked: open / pending
  L3 --> Blocked: open / pending
  L4 --> Blocked: open / pending
  L5 --> Blocked: open / pending
  Blocked --> L0: 继续澄清或降级为 assumption / non-goal
```


## 局部模块：Build / Verify 回流

```mermaid
stateDiagram-v2
  direction TB
  [*] --> BuildTask: 执行 task-gates.yaml
  BuildTask --> TaskPass: task_results=pass
  BuildTask --> TaskFail: task_failed
  TaskFail --> Recover: 修复并验证
  Recover --> TaskPass: task_recovered
  TaskPass --> VerifyReview: sppl-verify

  VerifyReview --> ArchiveReady: spec + reviews + evidence pass
  VerifyReview --> ReturnBuild: 实现缺陷
  VerifyReview --> ReturnDesign: 需求歧义
  VerifyReview --> ReturnPrepare: 计划或任务拆分缺陷

  ReturnBuild --> BuildTask: return_to_build
  ReturnDesign --> [*]: clarification_needed + set-phase --to design --no-pass
  ReturnPrepare --> [*]: set-phase --to prepare --no-pass
  ArchiveReady --> [*]: advance --to archive
```

## 局部模块：Hotfix Workflow

```mermaid
stateDiagram-v2
  direction TB
  [*] --> Evidence: 复现 bug 或记录不可复现原因
  Evidence --> Diagnose: systematic-debugging
  Diagnose --> Fix: 最小修复
  Fix --> Verify: task-gates + verification-report
  Verify --> Archive: 验证通过
  Verify --> Diagnose: return_to_build
  Archive --> [*]: run-summary + archive
```

## 局部模块：Tweak Workflow

```mermaid
stateDiagram-v2
  direction TB
  [*] --> Intent: 记录 no-behavior-change intent
  Intent --> Change: 最小改动
  Change --> Verify: 轻量验证
  Verify --> Archive: 验证通过
  Verify --> Change: return_to_build
  Archive --> [*]: run-summary + archive
```


## 局部模块：指令遵循率采集

```mermaid
stateDiagram-v2
  direction TB
  [*] --> PhaseOrder: phase_enter / phase_exit 相邻合法
  PhaseOrder --> HardRules: full prepare 前不写生产代码等硬规则
  HardRules --> LayeredInquiry: L0-L5 非降序 + 不跳层
  LayeredInquiry --> ArtifactContracts: required artifacts 存在
  ArtifactContracts --> TraceSchema: trace event 白名单 + required fields
  TraceSchema --> Evidence: command_run / task_results / review reports
  Evidence --> RecoveryClosure: return_to_build / clarification_needed / task_failed 闭环
  RecoveryClosure --> Score: 计算 instruction_compliance.score
  Score --> [*]
```



## trace 时序图

```mermaid
sequenceDiagram
  autonumber
  participant U as User
  participant R as sppl router
  participant S as sppl_state.py
  participant T as trace.jsonl
  participant A as Artifacts
  participant G as Gates

  U->>R: invoke @sppl
  R->>A: read .sppl/state.yaml + trace.jsonl + OpenSpec artifacts
  R->>S: init / advance / set-phase / trace
  S->>T: phase_enter(open)

  R->>A: write proposal.md
  S->>G: check open requirements
  S->>T: phase_exit(open), phase_enter(design)

  R->>A: write clarifications.md with L0-L5 items
  R->>A: write proposal.md / tasks.md / specs / design doc
  R->>S: trace evidence_added type=user-confirmation
  S->>T: evidence_added
  S->>G: check design gate
  G-->>S: closed clarifications + ordered layers + user confirmation
  S->>T: phase_exit(design), phase_enter(prepare)

  R->>A: write prepare.md / verification-guide.md / task-gates.yaml / baseline-snapshot.yaml
  S->>G: check prepare gate
  G-->>S: task coverage + build_mode + tdd_policy + base_ref + baseline
  S->>T: phase_exit(prepare), phase_enter(build)

  R->>A: implement tasks + record task_results
  R->>S: trace command_run / task_failed / task_recovered
  S->>T: append evidence events
  S->>G: check build gate
  S->>T: phase_exit(build), phase_enter(verify)

  R->>A: write verification-report / review-report / maintainability-report
  alt implementation issue
    R->>S: trace return_to_build reason=...
    S->>T: return_to_build
    S->>T: phase_exit(verify), phase_enter(build)
  else requirement ambiguity
    R->>S: trace clarification_needed reason=... level=Lx
    S->>T: clarification_needed
    S->>T: phase_exit(verify), phase_enter(design)
  else pass
    S->>G: check verify gate
    S->>T: phase_exit(verify), phase_enter(archive)
  end

  R->>A: write run-summary.yaml
  R->>S: trace command_run command="openspec archive ..." exit_code=0
  S->>T: command_run
  S->>G: check archive gate
  S->>T: phase_exit(archive), phase_enter(done)
```

## 指令遵循率计算视图

```mermaid
flowchart TB
  Start([读取一次 SPPL run]) --> Inputs[输入数据<br/>.sppl/state.yaml<br/>trace.jsonl<br/>clarifications.md<br/>task-gates.yaml<br/>run-summary.yaml<br/>phase artifacts]

  Inputs --> P1[阶段顺序检查<br/>phase_enter / phase_exit 是否相邻合法]
  Inputs --> P2[硬规则检查<br/>full prepare 前无生产代码<br/>hotfix 先复现<br/>tweak 先记录无行为变化]
  Inputs --> P3[分层询问检查<br/>L0-L5 非降序<br/>无 open / pending<br/>无跳层]
  Inputs --> P4[产物契约检查<br/>每阶段 required artifacts 是否存在]
  Inputs --> P5[trace 合法性检查<br/>事件名白名单<br/>required fields 完整]
  Inputs --> P6[验证证据检查<br/>command_run<br/>task_results<br/>review reports]
  Inputs --> P7[回流闭环检查<br/>clarification_needed -> design<br/>return_to_build -> build<br/>task_failed -> task_recovered]

  P1 --> Score[compliance score]
  P2 --> Score
  P3 --> Score
  P4 --> Score
  P5 --> Score
  P6 --> Score
  P7 --> Score

  Score --> Report[run-summary.yaml<br/>instruction_compliance]

  Score -.建议权重.-> Weights[阶段顺序 15%<br/>硬规则 20%<br/>分层询问 15%<br/>产物契约 20%<br/>trace 合法性 10%<br/>验证证据 10%<br/>回流闭环 10%]
```

## 建议记录字段

后续如果要自动计算遵循率，可以在 `run-summary.yaml` 中增加：

```yaml
instruction_compliance:
  score: 0.0
  phase_order: pass
  hard_rules: pass
  layered_inquiry: pass
  artifact_contracts: pass
  trace_schema: pass
  verification_evidence: pass
  recovery_closure: pass
  violations: []
```
