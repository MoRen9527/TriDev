# super-dev 吸收记录

## 文档目的

本文记录 TriDev 对 `super-dev` 开源项目的吸收链，说明上游来源、reference 快照、vendor 基线、当前吸收范围、排除项和边界规则。

## 快照信息

| 字段 | 值 |
| --- | --- |
| 上游 | `https://github.com/shangyankeji/super-dev` |
| 许可证 | `MIT` |
| 上游版本 | `2.4.0` |
| 默认分支 | `main` |
| 快照 commit | `d06e640153bd83fc63ef716e1149cf2b2bbf02ed` |
| reference 路径 | `TriMetaverse/reference/super-dev` |
| vendor 路径 | `TriDev/vendor/super-dev` |
| reference 元数据 | `TriMetaverse/reference/super-dev/TMV-REFERENCE-METADATA.json` |
| vendor 元数据 | `TriDev/vendor/super-dev/TRIMETAVERSE-VENDOR-METADATA.json` |

## 吸收链

`TriMetaverse/reference/super-dev -> TriDev/vendor/super-dev -> TriDev 真实实现`

- `reference/` 是被根仓忽略的上游阅读、对照和版本锚点。
- `vendor/` 是冻结的上游基线，用于对比和渐进式吸收。
- TriDev 真实实现后续应单独新增，不能把 vendor 静默改成自研主干。

## 与 TriDev 相关的上游能力

- 宿主教练系统：宿主负责模型调用、搜索、终端执行和文件修改，`super-dev` 提供治理与交付纪律。
- 项目产物：PRD、架构、UI / UX、Spec、任务清单、质量清单和交付材料。
- 流程治理：可追踪、可恢复、可审计、可复盘的工作流阶段。
- 质量控制：策略治理、红队审查、质量门禁和发布演练。
- 多宿主表面：CLI / IDE / assistant 注入面与共享交付标准。TriDev 第一阶段把宿主特定接线交给 TriHost，但保留命令语法和 onboarding UX 作为后续分层吸收对象。
- 知识驱动治理：打包知识、审查规则和验证材料。

## 第一阶段 TriDev 吸收目标

1. 项目知识初始化、reference evidence 处理和上游快照可追踪性。
2. 确认门和人工审批检查点。
3. 质量门禁、红队 / QA 概念和发布 readiness 证据。
4. 命令化治理和阶段流转语义。
5. 可映射到 TriDev 十阶段流程的结构化 run 产物。
6. 为 slash / command grammar、integrate 概念、网站 / demo 资产、backend / frontend 产品壳保留后续分层吸收 backlog。

## 当前显式边界

- 不把上游产品宣传直接写成 TriDev 已完成功能。
- 第一阶段不把上游 backend、frontend、website、demo media 或部署资产写成 TriDev 生产表面；它们应先归类为后续产品壳吸收候选。
- 不把 vendor 代码转换成 TriMC 正式宿主语义。
- 第一阶段不把上游完整 multi-host onboarding、host adapter installation 或 cross-host parity 全量接入 TriDev engine；当前先落地 Copilot-first 宿主切片与 runtime probe，未来正式多宿主适配仍归 TriHost。
- 不丢弃 slash / skill / integrate、website / demo、backend 或 frontend shell 资产；它们作为后续吸收轨道，由 CPO / CTO / TriHost 分 owner 承接。
- 首个 Copilot-host 本地 workflow engine 可靠性切片已以 TriDev 自有 run / gate / evidence 执行层落地，并补齐 typed artifact、配置策略、engine policy、plan digest、step ledger、engine state、`workflow-state`、`SESSION_BRIEF`、`workflow-history/latest`、`review-state/*`、`machine-playbook.json`、`role-work-plan.json`、`role-adapters.json`、`executor-brief.json`、`knowledge-bundle.json`、`host-prompt-context.json`、`coding-task-plan.json`、`coding-task-ledger.json`、Copilot-first `.github/copilot-instructions.md` / `.github/skills/tridev-core/SKILL.md` / `.github/agents/tridev.agent.md`、host usage profile / runtime probe、CI 验证入口和运营闭环；仍不得把它扩大表述为完整自动化开发平台或 TriHost 已接管能力。

## Vendor 快照排除项

vendor 副本排除了 git 元数据、依赖缓存、虚拟环境、运行日志，以及 `dist`、`build`、`coverage`、`node_modules`、`__pycache__`、`.pytest_cache` 等常见构建产物。

## 下一步工程边界

TriDev 下一步应继续扩展当前 local engine / adapter，把 `super-dev` 概念映射到 TriDev 十阶段流程。当前切片已经覆盖 run metadata、reference evidence、phase result、顺序 gate、typed artifact binding、`tridev.config.json` 配置策略、engine policy、plan digest 防陈旧执行、step-id 幂等、step ledger、engine state、`workflow-state`、`SESSION_BRIEF`、`workflow-history/latest`、`review-state/*`、`machine-playbook.json`、`role-work-plan.json`、`role-adapters.json`、`executor-brief.json`、`knowledge-bundle.json`、`host-prompt-context.json`、`coding-task-plan.json`、`coding-task-ledger.json`、Copilot-first host instructions / skill / agent surface、host usage profile、host runtime probe、install / surface / runtime parity scorecard、task artifact scope guard、changed-file / diff evidence、显式 verify command hooks、failure-budget retry queue、digest 校验、run validate、审计事件流、delivery manifest、release bundle、resume 恢复点、failure / rollback / resolve 闭环、run index、schema version、基础运行锁、release 完整性校验、CLI `host-list` / `host-profile` / `host-probe` / `knowledge-bundle` / `prompt-context` / `status` / `review` / `playbook` / `role-plan` / `role-adapters` / `executor-brief` / `task-plan` / `task-step` 入口和 workflow summary；后续还需要补齐签发版本号、自动任务调度和跨 run 策略调度。

CPO / CTO 的结合方案记录在 `tridev-super-dev-integration-proposal.md`。
