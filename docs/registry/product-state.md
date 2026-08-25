# TriDev 产品状态

## Registry 职责

- 本文件是 `TriDevProductRegistry` 的产品事实工作层。
- 本文件受 `business-state.md` 约束，不替代中央 `BusinessStrategy` 或 TriDev business registry 做边界裁决。

## 产品定位

- `TriDev` 的产品方向是产品开发全链执行自动化软件，当前边界覆盖 `Discovery -> Delivery`。
- 公司级集成产品开发流程（IPD 流程）由 TriCompany 承载，当前采用 `TriCompany IPD 双线闭环`：IPD 市场雷达线发现机会，CEO / CEOChiefOfStaff 决策后进入 IPD 主动交付线，再由 CMO 市场调研 -> COO 运营预案 -> CFO 预算护栏 -> CPO PRD / 项目计划 -> CTO 技术路线 -> TriDev 承接 Discovery 到 Delivery 的统一执行引擎。

## 当前产品状态

- 已启动 `super-dev` 吸收链，用于拆解宿主教练系统、流程治理、设计约束、质量门禁、审计产物、交付标准和多宿主接入经验。
- 当前已落地 TriDev 自有 Copilot-host 本地 workflow engine 可靠性切片，并补齐 typed artifact 协议、`tridev.config.json` 配置策略、engine policy、顺序 gate、artifact digest 校验、run validate、审计事件流、delivery manifest、release bundle、resume 恢复点、failure / rollback / resolve 闭环、run index、engine plan / engine step、plan digest 防陈旧执行、step ledger、engine state、step-id 幂等、schema version、基础运行锁、release 完整性校验、`knowledge-bundle.json`、`host-prompt-context.json`、task artifact scope guard、changed-file / diff digest evidence、显式 verify command hook、failure-budget retry queue 和 CI 验证入口。
- 当前已新增 Copilot-first 产品入口：`.github/copilot-instructions.md`、`.github/skills/tridev-core/SKILL.md`、`.github/agents/tridev.agent.md`，并把 host usage profile / runtime probe 升级成 install / surface / runtime 三层 parity 检查，用于验证 Copilot CLI / Chat 是否真的会按 TriDev 协议工作。
- 当前已建立 TriDev 最小发布纪律：source 真源继续留在 `TriDev/`；动态 run / host-onboard 产物进入 `..\TriMetaverse\TriDev-copilot-host-assets` support root；binding 由 `tridev.config.json` 与 `TriDev/.github/manifests/tridev-host-publish-manifest.json` 声明；模块内 `.github/agents/` 只保留 registry / 代码文档维护智能体，其中 `tridev.agent.md` 留在模块内。
- 当前 active 口径下，`QA` 是 release readiness gate，需形成 candidate delivery manifest / report；`Delivery` 负责 final manifest / report。Deployment 执行由独立模块 `TriDeployment` 承接，Assurance / Testing 执行由独立模块 `TriTest` 承接；TriDev 通过 CLI contract 调用二者，不持有其实现能力。TriTest 与 TriDeployment 为独立治理、独立版本号的模块，不属于 TriDev 子域。
- 未来测试 / 部署执行将优先收敛为 `tester-xxx` / `deployer-xxx` 员工 adapter；在员工未入职前，由 CTO 作为 acting owner 代行。
- 当前仍未完成完整岗位联动自动开发 adapter、自动任务调度、版本签发协议、完整多宿主 parity、运行 UI 或生产级交付平台。
- 当前不承接公司级端到端经营 / 研发流程，也不替代 COO / CFO 的持续运营和预算监控。
- 当前吸收目标是先形成可复用的最小闭环，不机械复刻上游全部能力。

## 产品吸收优先级

1. 项目级知识初始化、reference evidence 和上游快照可追踪性。
2. 需求、设计、编码、验证、交付之间的确认门和质量门禁。
3. 可审计、可恢复、可复盘的结构化产物。
4. 命令化治理、阶段推进和失败回流规则。
5. typed artifact、配置策略、engine state、step ledger 和 CI 验证入口。
6. slash / command grammar、integrate、网站 / demo、backend / frontend 产品壳等后续分层吸收轨道。
7. 多宿主经验中可迁移到 TriMC / TriHost / Tride / TriPilot 的边界材料。

## 显式非声明

- `vendor/super-dev` 不等于 TriDev 自研产品能力已完成。
- 当前不声明 TriDev 已具备完整自动开发、自动部署、自动测试、生产级任务编排或 TriMC 正式宿主能力。
- 上游 Web / backend / website / demo 资产不自动纳入 TriDev 第一阶段产品范围，但应作为后续产品壳、控制台、演示、onboarding 和 dashboard 的分层吸收候选。

## 来源

- `../../README.md`
- `business-state.md`
- `../workflow/tridev-final-development-flow.md`
- `../workflow/super-dev-absorption-record.md`
- `../../src/tridev/`
