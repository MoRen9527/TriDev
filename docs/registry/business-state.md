# TriDev 商业状态

## Registry 职责

- 本文件是 `TriDev` 的 business registry 工作层。
- 当 `TriDev` 后续补齐 `product-state.md` 与 `code-state.md` 时，它们默认应以本文件作为业务上游约束。

## 模块商业职责

- `TriDev` 是产品开发执行段自动化模块，服务于 CPO / CTO 明确产品和技术边界后的开发执行，并负责把“源码开发 -> shadow test -> 本地正式接管 -> 持续迭代”逐步沉淀为标准研发流程。

## 当前默认商业定位

- 当前默认定位已从纯结构预留进入 `super-dev` 开源吸收链启动阶段。
- 当前只确认 reference / vendor 冻结基线已经建立；TriDev 自研 workflow engine、岗位联动自动开发协议、签发机制和版本产物协议仍未落地。

## 边界说明

- `TriDev` 当前承接 TriCompany 集成产品开发流程（IPD 流程）分派后的产品开发执行段；IPD 市场雷达线、IPD 主动交付线、CEO / CEOChiefOfStaff -> CMO -> COO / CFO -> CPO -> CTO 的端到端公司流程归 TriCompany 和对应岗位 owner 承载，不归 TriDev 承载。
- TriDev 不得提前写成完整生产级自动化开发平台，也不得写成公司级经营 / 研发总流程引擎。
- 当前讨论的“本地正式接管”不等于 `TriMetaverse` 最小 MVP 的正式上线，这两个阶段必须分开表述。
- `vendor/` 只作为上游冻结基线和渐进式吸收层，不等于 TriDev 自研主干。

## 来源

- `../../AGENTS.md`
- `../../README.md`
- `../workflow/super-dev-absorption-record.md`