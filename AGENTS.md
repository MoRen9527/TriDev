# TriDev Agent Rules

## Module Role

- TriDev 是自动化开发流程模块。
- 它负责把“源码开发 -> shadow test -> 本地正式接管 -> 继续迭代”逐步沉淀为标准研发流程。
- 当版本号签发、产物归档、阶段 gate 或开发流程自动化成为当前重点时，应考虑本模块。

## Current Status

- 当前仓库为待开发状态。
- 当前仅建立仓库骨架与流程真源提取稿，尚无正式实现。
- 在 CPO / CTO 正式上岗前，TriDev 默认不作为当前优先开发模块推进。
- 在真实流程、README 扩展文档或实现出现前，所有能力都应标记为 `待开发`、`待初始化` 或 `待定义`。

## Boundary Notes

- 当前讨论的“本地正式接管”是 Copilot 宿主上的正式替换，不等于 TriMetaverse 最小 MVP 的正式上线。
- TriMetaverse 最小 MVP 的正式上线属于更后续阶段；不要把这两个阶段混写。
- TriDev 不等于 Tride；不要把 runtime / CLI orchestration 底座和开发流程模块写成同一模块。

## Strategy Delegation

- 涉及总体商业模式、模块优先级、TriDev 何时进入主线、与 TriCompany / TriMC / Tride 的正式边界时，先咨询 `TriMetaverse/BusinessStrategy`。
- 不要在本仓库内自行定义 TriMetaverse 的最终正式宿主边界。

## Local Fact Sources

- 产品事实优先看：`README.md`、`docs/`
- 代码事实优先看：后续 `src/`、`scripts/`、`docs/workflow/`

## Current Registries

- `TriDevBusinessStrategyRegistry`
- `TriDevProductRegistry`
- `TriDevCodeRegistry`

当前 registry agent canonical discovery 位于 `TriDev/.github/agents/`。同名中央 discovery 文件不应在 `TriMetaverse/.github/agents/` 并行保留；中央只通过 manifest 和 registry closeout 工作流路由本模块 registry。

## Update Discipline

- 必须明确区分“本地正式接管”“shadow test”“TriMetaverse MVP 正式上线”。
- 禁止把尚未实现的 gate、签发、版本协议或自动化流程写成已落地能力。
