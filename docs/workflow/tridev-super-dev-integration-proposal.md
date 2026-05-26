# TriDev × super-dev 结合方案

## 文档目的

本文记录 CPO / CTO 对 TriDev 当前十阶段开发流程如何结合 `super-dev` 的首轮判断。

当前决策是分层分期吸收：第一阶段先吸收流程治理、证据处理和质量门禁；宿主 onboarding、slash / integrate surfaces 和产品壳资产作为后续吸收轨道保留，并明确 owner。

## 当前边界

- 当前执行运行在 Copilot 宿主上。
- 未来正式宿主适配归 `TriHost`。
- `TriMetaverse/reference/` 可以作为自动化开发链中的上游证据与快照层。
- `TriDev/vendor/super-dev/` 是上游冻结基线，不是 TriDev 自研实现。

## CPO 产品方案

### 产品判断

先把 `super-dev` 当作商业级开发流程教练参考。它的 host command surface、网站、demo、backend 和 frontend 产品壳都很有价值，但应在第一阶段 workflow core 跑通后再分层吸收，避免一开始混淆 workflow engine、产品 UX 和宿主适配职责。

### 与 TriDev 十阶段映射

| TriDev 阶段 | 可吸收的 super-dev 概念 | 产品规则 |
| --- | --- | --- |
| `DISCOVERY` | `baseline`、reference 快照、项目上下文扫描 | 任何开源或外部参考在影响 PRD 范围前，都必须先成为可追踪证据。 |
| `INTELLIGENCE` | `research`、PRD / architecture / UIUX 文档组 | 市场、产品和 reference 证据进入 PRD 与用户故事决策。 |
| `INTELLIGENCE` gate | `docs_confirm` | PRD 与关键文档必须人工确认后才能创建分支。 |
| `DESIGNING` | `spec`、架构返工门 | 设计文档与任务规格必须确认后才能进入编码。 |
| `CODING` | 分阶段实现纪律 | 不机械复制 super-dev 的 frontend / backend 拆分，而是映射到目标模块实现。 |
| `VERIFY-INTEGRATION` | 运行验证证据 | 测试与集成输出必须绑定到当前 run state。 |
| `REDTEAM` / `QA` | `quality`、质量返工门 | 质量失败应阻断推进，并形成显式整改状态。 |
| `DEPLOYMENT` / `ASSURANCE` / `DELIVERY` | 交付证据与 release readiness | 交付必须有可审计证据，不能只有自然语言总结。 |

### reference 作为开发链输入

`TriMetaverse/reference/` 应作为 TriDev run 的上游证据层：

1. 记录上游 URL、许可证、版本和 commit。
2. 记录该 reference 为什么与目标模块相关。
3. 判断哪些内容进入模块 `vendor/`。
4. 将吸收能力映射到 TriDev 阶段契约。
5. 保留显式排除项，避免弱项、重复项或越界上游能力混入产品范围。

### 产品壳分层吸收轨道

以下上游资产对开发者产品有价值，后续应分层吸收：

| 资产 | 价值 | 首个 owner |
| --- | --- | --- |
| slash / command grammar | 给用户一个简单产品入口和可复用动作语言。 | CPO + CTO |
| `integrate` / onboarding 概念 | 定义一个项目如何进入“可自动化开发”状态。 | TriHost + CTO |
| website / demo | 解释价值、onboarding、样例和产品可信度。 | CPO；涉及 UI surface 时联动 TriPilot / TriAvatar |
| backend product shell | 参考未来 run dashboard、evidence API 或 workflow service。 | CTO |
| frontend product shell | 参考未来本地 / Web 控制面。 | CPO + CTO；后续联动 TriPilot / TriAvatar |

这些轨道不是被否决，而是后置到第一阶段 run state、gate 和 evidence 证明之后，避免产品 UX、宿主适配和 workflow engine 职责混在一起。

## CTO 技术方案

### 技术判断

先围绕状态、gate 和 evidence 设计 TriDev 薄 adapter。第一阶段不把 super-dev host adapter 或 installer 路径接进 TriDev engine。

### 首批技术对象

1. `TriDevRunState`
   - `runId`
   - `mode`
   - `currentStage`
   - `branchId`
   - `status`
   - `createdAt`
   - `updatedAt`
2. `TriDevGateLedger`
   - `gateId`
   - `stage`
   - `status`
   - `approvedBy`
   - `approvedAt`
   - `artifactDigest`
   - `comments`
3. `TriDevReferenceEvidence`
   - `upstream`
   - `referencePath`
   - `vendorPath`
   - `license`
   - `commit`
   - `capabilityMapping`
   - `exclusions`
4. `TriDevArtifactBinding`
   - `stage`
   - `artifactRefs`
   - `digest`
   - `artifactType`
   - `source`
   - `generatedAt`
5. `tridev.config.json`
   - `stageArtifactTypes`
   - `allowedArtifactTypes`
   - `gateOwnerDefaults`

### 值得复用的 super-dev 代码思路

- `workflow_stage_truth.py`：阶段归一化与别名映射。
- `workflow_guard.py`：gate enforcement 与 artifact binding。
- `review_state.py`：review-state 文件与事件日志。
- `workflow_state.py`：可恢复 workflow state 与 next-action 展示。
- `knowledge_tracker.py`：阶段级 knowledge / reference 使用追踪。
- `session_checkpoint.py`：崩溃恢复 checkpoint 形态。

### 后续分层吸收路径

- `host_adapters.py`
- `host_registry.py`
- `host_runtime_probe.py`
- host install / integrate / skill / slash command surfaces
- website、demo media、上游 backend / frontend product shell

这些路径不是被否决，而是按 owner 拆分：

- `host_adapters.py`、`host_registry.py`、`host_runtime_probe.py` 和 host readiness checks：后续由 TriHost 主导吸收，CTO 评审。
- slash / skill / command grammar：首个 run / gate 模型跑通后，进入 TriDev 产品 UX 吸收。
- `integrate` 概念：宿主边界稳定后，由 TriHost + TriDev 共建 readiness model。
- website / demo：CPO 定义首个 TriDev-facing 产品叙事后，进入产品 onboarding 和 showcase 吸收。
- backend / frontend shell：作为后续 dashboard、API 或控制面技术参考，不直接复制进第一阶段 engine。

## 首个可执行切片

首个 TriDev 可执行切片已开始落地，当前应证明一个最小 run：

1. 从一个真实开发任务开始。
2. 绑定一个 `TriMetaverse/reference/` 证据项。
3. 创建 PRD / docs 确认门。
4. 创建 spec / design gate。
5. 绑定一个 coding 或 verification artifact。
6. 执行一个 quality gate。
7. 产出 delivery evidence summary。

当前首版已覆盖 run metadata、reference evidence、phase result、顺序 gate、typed artifact binding、`tridev.config.json` 配置策略、engine policy、plan digest 防陈旧执行、step-id 幂等、step ledger、engine state、digest 校验、run validate、审计事件流、delivery manifest、release bundle、resume 恢复点、failure / rollback / resolve 闭环、run index、schema version、基础运行锁、release 完整性校验、CI 验证入口和 workflow summary。输出应继续保持先满足机器可读，再满足 CPO / CTO 可读。

## 非声明项

- 本方案不表示 TriDev 已成为完整自动化开发平台。
- 本方案不表示 TriHost 已实现。
- 本方案不表示 super-dev host onboarding 已吸收到第一阶段 engine slice。
- 本方案不把正式宿主职责从 TriHost 移到 TriDev。
