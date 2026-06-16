# SPPL skill 使用流程图

```mermaid
%%{init: {"flowchart": {"htmlLabels": true, "curve": "basis", "nodeSpacing": 50, "rankSpacing": 55}} }%%
flowchart TB
  Start(["用户触发 @sppl"]) --> Router["sppl 路由器<br/>定位 active change<br/>读取 .sppl/state.yaml / trace.jsonl"]
  Router --> Dispatch{"工作流与阶段路由"}

  Inputs["状态输入<br/>.sppl/state.yaml<br/>trace.jsonl<br/>OpenSpec artifacts"] -.-> Router
  Install["安装展开<br/>manifest.yaml<br/>生成 9 个 runtime skills"] -.-> Router

  Dispatch --> HotfixRoute
  Dispatch --> FullRoute
  Dispatch --> TweakRoute

  HotfixRoute(["workflow = hotfix"])
  FullRoute(["workflow = full"])
  TweakRoute(["workflow = tweak"])

  %% Invisible links force the three workflow entry nodes to stay left / center / right.
  HotfixRoute ~~~ FullRoute
  FullRoute ~~~ TweakRoute

  HotfixRoute --> Hotfix["sppl-hotfix<br/>复现 bug 或说明不可复现<br/>systematic-debugging<br/>轻量 task-gates"]

  FullRoute --> FullOpen["sppl-open<br/>init change shell<br/>proposal 草稿"]
  FullOpen --> FullDesign["sppl-design<br/>brainstorming helper<br/>proposal / tasks / specs<br/>design doc + 用户确认"]
  FullDesign --> FullPrepare["sppl-prepare<br/>writing-plans helper<br/>prepare / verification-guide<br/>task-gates / baseline snapshot<br/>doctor / build_mode"]

  FullPrepare --> FullBuild["sppl-build<br/>TDD / debugging / plans<br/>实现任务并写 task_results<br/>记录 command_run"]
  FullBuild --> FullVerify{"sppl-verify<br/>校验 gates 与 specs<br/>review reports"}
  FullVerify -->|"通过"| FullArchive["sppl-archive<br/>run-summary.yaml<br/>openspec archive<br/>rewrite-paths"]
  FullVerify -.->|"失败：return_to_build<br/>verify 不直接修代码"| FullBuild

  TweakRoute --> Tweak["sppl-tweak<br/>记录无行为变化意图<br/>TDD exempt-with-reason<br/>轻量 verification-report"]

  Hotfix --> Done(["done<br/>归档完成"])
  FullArchive --> Done
  Tweak --> Done

  Done --> Guard["硬规则<br/>full：prepare gate 前不写生产代码<br/>hotfix：复现/说明前不写代码<br/>tweak：记录无行为变化前不写代码<br/>禁止手改 phase / gates / trace<br/>只用 sppl_state.py 改状态"]

  classDef start fill:#d1fae5,stroke:#2E7D32,color:#374151,stroke-width:2px;
  classDef router fill:#dbeafe,stroke:#1565C0,color:#374151,stroke-width:2px;
  classDef route fill:#ffffff,stroke:#1565C0,color:#1565C0,stroke-width:2px;
  classDef decision fill:#c3fae8,stroke:#0F766E,color:#374151,stroke-width:2px;
  classDef design fill:#ede9fe,stroke:#6A1B9A,color:#374151,stroke-width:2px;
  classDef prepare fill:#fff3bf,stroke:#E65100,color:#374151,stroke-width:2px;
  classDef build fill:#d1fae5,stroke:#2E7D32,color:#374151,stroke-width:2px;
  classDef verify fill:#fee2e2,stroke:#C2185B,color:#374151,stroke-width:2px;
  classDef note fill:#f3f4f6,stroke:#374151,color:#374151,stroke-width:1px;

  class Start,Done start;
  class Router,FullOpen router;
  class Dispatch,FullVerify decision;
  class HotfixRoute,FullRoute,TweakRoute route;
  class FullDesign design;
  class FullPrepare,Hotfix prepare;
  class FullBuild,Tweak build;
  class FullArchive verify;
  class Inputs,Install,Guard note;
```
