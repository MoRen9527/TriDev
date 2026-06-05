# TriDev Agent 规则

## Module Role

- TriDev 是产品开发执行段自动化模块。
- 它服务于 TriCompany 公司级流程分派后的产品开发执行段，并负责把“源码开发 -> shadow test -> 本地正式接管 -> 继续迭代”逐步沉淀为标准研发流程。
- 当版本号签发、产物归档、阶段 gate 或开发流程自动化成为当前重点时，应考虑本模块。

## Current Status

- 当前仓库已进入 `super-dev` 开源吸收链启动阶段。
- 当前已建立 `TriMetaverse/reference/super-dev -> TriDev/vendor/super-dev -> TriDev 真实实现` 的 reference / vendor 基线。
- 当前已落地 TriDev 自有最小 run / gate / evidence 执行层。
- 当前已落地 Copilot-host 本地 workflow engine 可靠性切片，并新增 Copilot-first `.github/copilot-instructions.md` / skill / agent surface、`knowledge-bundle.json` / `host-prompt-context.json`、changed-file / diff evidence、failure-budget retry queue 与 host runtime parity probe；但仍尚无完整岗位联动自动开发 adapter、公司级总流程编排、完整多宿主 parity、签发机制或版本产物协议。
- 在真实流程、README 扩展文档或实现出现前，除已完成的 reference / vendor 吸收基线与最小执行层外，其他能力都应标记为 `待开发`、`待初始化` 或 `待定义`。

## Boundary Notes

- 当前讨论的“本地正式接管”是 Copilot 宿主上的正式替换，不等于 TriMetaverse 最小 MVP 的正式上线。
- TriMetaverse 最小 MVP 的正式上线属于更后续阶段；不要把这两个阶段混写。
- TriDev 不等于 Tride；不要把 runtime / CLI orchestration 底座和开发流程模块写成同一模块。
- TriDev 不承接 CEO -> CMO -> COO / CFO -> CPO -> CTO -> 运营复盘的公司级端到端流程；该流程属于 TriCompany，公司级分诊完成后才把产品开发执行段交给 TriDev。
- `vendor/` 只保存上游冻结基线，不得把 vendor 内容直接写成 TriDev 自研主干或已完成产品能力。

## Strategy Delegation

- 涉及总体商业模式、模块优先级、TriDev 何时进入主线、与 TriCompany / TriMC / Tride 的正式边界时，先咨询 `TriMetaverse/BusinessStrategy`。
- 不要在本仓库内自行定义 TriMetaverse 的最终正式宿主边界。

## Local Fact Sources

- 产品事实优先看：`README.md`、`docs/`、`docs/registry/product-state.md`
- 代码事实优先看：`src/tridev/`、`tests/`、`docs/registry/code-state.md`、`vendor/`、后续 `scripts/`、`docs/workflow/`

## Current Registries

- `TriDevBusinessStrategyRegistry`
- `TriDevProductRegistry`
- `TriDevCodeRegistry`

当前 registry agent canonical discovery 位于 `TriDev/.github/agents/`。该目录只保留模块 registry 或代码 / 文档维护类智能体；`tridev.agent.md` 归这类模块内维护智能体。中央同名 discovery 文件不应为模块 registry 并行保留；中央只通过 manifest 和 registry closeout 工作流路由本模块 registry。

## Update Discipline

- 必须明确区分“本地正式接管”“shadow test”“TriMetaverse MVP 正式上线”。
- 禁止把尚未实现的完整岗位 adapter、签发、版本协议、公司级总流程编排或完整自动化开发平台写成已落地能力。
- 模块一旦进入真实开发启动，`ChiefTechnologyOfficer` 与 `TriDevCodeRegistry` 必须把本地 `CodeGraph` 初始化、忽略规则、索引摘要和后续刷新节律作为标配基线；当前 `TriDev` 已不再是例外。
- 对存在治理中 `vendor/` 冻结基线的模块，主 `CodeGraph` 默认排除 `vendor/`；只有在上游吸收、差异拆解、adapter 映射等专项任务下，才允许临时切到 vendor 视图。
