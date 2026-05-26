# TriDev 最终开发流程（10 阶段提取版）

版本：V0.1
日期：2026-04-17
状态：流程真源已提取，super-dev 吸收链已启动

## 1. 文档定位

本文件把 TriMetaverse 当前已经定义的 10 阶段研发主流程及其配套自动化约束提取出来，作为 TriDev 的最终流程真源。

它回答三件事：

1. TriDev 最终流程不是单独的“开发 -> shadow -> 正式接管”口号，而是 10 阶段主线 + PRD 分支 + gate + 结构化产物的完整流程。
2. 当前“源码开发 -> shadow test -> 本地正式接管”是 TriDev 启动前或启动初期的过渡执行路径。
3. 当 TriDev 开始承接开发流程时，流程应逐步从当前过渡路径切到本文件定义的 10 阶段流程，且关键产物需要签发版本号。

本文件中的“本地正式接管”指 Copilot 宿主上的正式替换，不等于 TriMetaverse 最小 MVP 的正式上线。

当前执行口径：本文件继续作为 TriDev 的流程保留真源；在 CEO 明确重启 TriDev 自动化开发链路后，TriDev 先通过 `TriMetaverse/reference/super-dev -> TriDev/vendor/super-dev -> TriDev 真实实现` 吸收链拆解上游能力，再逐步工程化为自身规则、schema、runbook 和宿主协议。

## 2. 来源

- `TriMetaverse/project.md`
- `TriMetaverse/docs/workflow/phase-io-matrix.md`
- `TriMetaverse/docs/workflow/review-release-chain.md`
- `TriMetaverse/docs/workflow/workflow-engine-spec.md`

若出现冲突，以上游文档最新真源为准；TriDev 只负责提取和承接，不自行改写上游定义。

## 3. 总体原则

- 全流程采用“主线阶段串行、PRD 分支并行或先后进行、分支内串行”的编排方式。
- 由 Development Main Controller 统一推进 10 个阶段。
- 每阶段都必须明确输入、输出、门禁、失败回流。
- 关键产物推进依赖人工审核后的签发版本号，而不是仅依赖文件存在。
- 自动化执行必须沉淀 machine-readable 产物，不能只留自然语言总结。

## 4. TriDev 的最终阶段链

TriDev 最终采用以下 10 阶段主线：

1. `DISCOVERY`
2. `INTELLIGENCE`
3. `DESIGNING`
4. `CODING`
5. `VERIFY-INTEGRATION`
6. `REDTEAM`
7. `QA`
8. `DEPLOYMENT`
9. `ASSURANCE`
10. `DELIVERY`

主线语义：

- `DISCOVERY` 与 `INTELLIGENCE` 属于主线项目级阶段。
- `INTELLIGENCE` 之后按已审核 PRD 创建分支。
- 每个 PRD 分支内部固定执行 `DESIGNING -> CODING -> VERIFY-INTEGRATION -> REDTEAM -> QA -> DEPLOYMENT -> ASSURANCE`。
- 全部分支通过 `ASSURANCE` 后，再统一进入 `DELIVERY` 聚合交付。

## 5. 十阶段定义

### Phase 1 - DISCOVERY

作用域：主线

目标：沉淀需求阶段所需的上游业务文档。

主要输入：

- 项目基线资料
- 项目目录上下文

主要输出：

- `tmv-whitepaper.md` 或等价白皮书
- discovery 结构化上下文
- 审核记录

通过条件：人工审核通过后签发 `WP-v*`；首次发布要求存在版本号，非首次要求版本号已变更，满足后才能进入 `INTELLIGENCE`。

失败回流：无。

### Phase 2 - INTELLIGENCE

作用域：主线

目标：完成需求分析与需求文档化，形成可分叉执行的 PRD 输入。

主要输入：

- DISCOVERY 输出
- 市场与用户补充资料（可选）
- 项目章程（可选）

主要输出：

- PRD（版本化）
- 线框图 / 原型图
- 用户故事地图
- 需求证据包
- `prdDelta`
- 审核记录

通过条件：人工审核通过后签发需求产物版本；在 TriDev 语境下，至少要满足“PRD 已审核且有版本号（首次存在、非首次变更）”才能分叉进入 `DESIGNING`。如存在黄皮书类中间审核对象，也应纳入签发记录。

失败回流：回流 `DISCOVERY`。

### Phase 3 - DESIGNING

作用域：PRD 分支

目标：基于 PRD 产出“如何做”的设计文档。

主要输入：

- 对应 PRD
- 原型图

主要输出：

- 系统架构设计文档
- 技术方案选型报告
- 高层模块划分图
- 数据库概念模型
- 详细设计文档（Spec）
- 接口 API 文档

通过条件：设计文档与 PRD 一致，设计资产完整可供编码阶段直接使用。

失败回流：回流 `INTELLIGENCE`。

### Phase 4 - CODING

作用域：PRD 分支

目标：依据 Spec 与接口文档完成实现及单元级验证。

主要输入：

- 详细设计文档（Spec）
- 接口 API 文档
- UI 设计稿

主要输出：

- 可运行源代码
- 单元测试代码与执行结果
- 代码注释
- 模块集成文档
- 产品实施总结

门禁：存在阻断级编码或单元测试失败时立即阻断。

失败回流：回流该 PRD 分支的 `DESIGNING`。

### Phase 5 - VERIFY-INTEGRATION

作用域：PRD 分支

目标：依据 PRD 与 Spec 执行系统级测试验证。

主要输入：

- PRD
- Spec
- 测试计划
- 测试用例

主要输出：

- 测试报告
- 集成测试报告
- 缺陷清单
- 自动化测试脚本
- 质量评估报告

门禁：存在阻断级测试失败时立即阻断。

失败回流：回流该 PRD 分支的 `CODING`。

### Phase 6 - REDTEAM

作用域：PRD 分支

目标：执行对抗性审查，识别高风险问题。

主要输入：

- VERIFY-INTEGRATION 通过产物

主要输出：

- 红队扫描报告
- 红队报告
- 严重问题清单

门禁：存在 `critical` 问题时阻断。

失败回流：回流该 PRD 分支的 `CODING` 或 `VERIFY-INTEGRATION`。

### Phase 7 - QA

作用域：PRD 分支

目标：执行非对抗质量评估与统一评分门禁。

主要输入：

- REDTEAM 修复后的产物

主要输出：

- QA 报告
- 质量评分报告
- 综合得分与通过结论

门禁：默认阈值 80 分；可允许显式 skip，但只应保留给实验场景。

失败回流：回流该 PRD 分支的 `CODING`、`VERIFY-INTEGRATION` 或 `REDTEAM`。

### Phase 8 - DEPLOYMENT

作用域：PRD 分支

目标：依据测试结果完成发布与部署交付。

主要输入：

- 测试报告
- PRD
- 部署清单
- 运维手册

主要输出：

- 已上线可运行系统
- 发布说明
- 用户手册
- 生产环境部署文档（含部署手册）
- CI/CD 配置
- Docker 资产
- Kubernetes manifests

通过条件：发布资产可通过基础校验，部署结果可追溯。

失败回流：回流该 PRD 分支的 `CODING` 或 `QA`。

### Phase 9 - ASSURANCE

作用域：PRD 分支

目标：在发布后执行专项保障测试。

主要输入：

- 对应 PRD 分支的 DEPLOYMENT 产物与环境

主要输出：

- Assurance 报告
- 服务器漏洞测试报告
- 业务压力测试报告
- 安全测试报告
- 回归测试报告
- 放行 / 回退结论

门禁：任一高危或严重阻断项都应阻断并回流。

失败回流：回流该 PRD 分支的 `QA` 或 `DEPLOYMENT`。

### Phase 10 - DELIVERY

作用域：主线聚合

目标：聚合全部通过 `ASSURANCE` 的 PRD 分支产物，形成统一交付包。

主要输入：

- 全部 PRD 分支的通过产物

主要输出：

- 交付验收报告
- `delivery-manifest.json`
- `delivery-report.md`
- `release.zip`

通过条件：全部分支通过，且交付项齐全、可审计、可追溯。

失败回流：回流对应失败分支，而不是整体退回主线起点。

## 6. 分支与增量规则

- `DISCOVERY` 只负责上游内容沉淀，不直接决定是否新增 PRD。
- `INTELLIGENCE` 是唯一 PRD 产出与分支决策点。
- 新增 PRD 必须先完成审核并拿到 PRD 版本号，才允许创建分支。
- 分支之间允许并行或先后执行，但分支内部必须严格串行。
- 新增 PRD 只触发新增分支；已通过分支默认不重跑，除非被明确标记受影响。
- 全部分支 `ASSURANCE` 通过后，才允许进入统一 `DELIVERY`。

## 7. 顺序审核与签发链

TriDev 最终流程必须保留硬门禁版本治理，而不是退回“文件写完就推进”。

最小顺序链：

1. `DISCOVERY` 审核通过后签发 `WP-v*`
2. `INTELLIGENCE` 审核通过后确认需求审核结果与 PRD 版本
3. 仅已审核且已签发版本的 PRD 可创建分支进入 `DESIGNING`

最小审核字段：

- `review.status`
- `review.version`
- `review.reviewId`
- `review.approvedBy`
- `review.approvedAt`

阶段推进规则：

- 首次发布要求存在版本号
- 非首次发布要求版本号已变更
- 版本号不得预置，必须由人工审核通过后签发

## 8. 自动化运行约束

### 8.1 主控职责

Development Main Controller 至少负责：

- 维护阶段状态机
- 执行阶段顺序与门禁判定
- 管理中断、回滚、重试、恢复
- 汇总阶段结果并产出全局报告

### 8.2 状态机

最小状态集合：

- `pending`
- `running`
- `blocked`
- `failed`
- `completed`

### 8.3 关键异常

- `QualityGateError`
- `ArtifactMissingError`
- `DeploymentInvalidError`

### 8.4 执行模式

- 模式 A：主控 + 子 Agent 并行，阶段串行、阶段内并行
- 模式 B：10 Agent 自动接力，主控只负责状态和 gate 判定

TriDev 当前更适合先按模式 A 落地，再视自动化成熟度扩到模式 B。

## 9. 结构化产物与落盘要求

TriDev 最终流程必须沉淀结构化 run 产物。

最小自动输出：

1. `docs/runs/<run-id>/run-metadata.json`
2. 根阶段 `PhaseResult`
3. 分支阶段 `PhaseResult`
4. `workflow-summary.md`
5. `delivery-manifest.json`
6. `delivery-report.md`
7. `artifacts/release.zip`

建议落盘顺序：

1. run 开始时创建 `run-metadata.json`
2. `DISCOVERY` 完成后写根阶段结果
3. `INTELLIGENCE` 完成后写根阶段结果
4. `branchId` 首次出现时创建分支目录
5. 每个分支阶段完成后写对应阶段结果
6. `DELIVERY` 前生成 `delivery-manifest.json` 草稿
7. `DELIVERY` 完成后写最终交付结果与汇总

## 10. 宿主与恢复语义

TriDev 当前采用的现实验证路径仍是 Copilot 宿主本地测试，因此本流程不要求先等未来正式执行宿主就位后再启动。

当前最小宿主能力应包括：

1. 能识别当前 `runId`
2. 能识别当前 `phase`
3. 能识别是否处于确认门
4. 能把结构化输出稳定落盘

最小恢复动作应包括：

1. `start`
2. `resume`
3. `continue`
4. `next`

## 11. TriDev 启动时与当前过渡循环的关系

在 TriDev 启动前或启动初期，实际执行习惯仍可能表现为：

1. 源码开发
2. shadow test
3. 本地正式接管
4. 继续开发

但在 TriDev 最终口径里，这不再是最终流程名称，而只是落地方式。

TriDev 应逐步把当前过渡动作吸收进 10 阶段流程：

- “源码开发”被吸收进 `DESIGNING -> CODING -> VERIFY-INTEGRATION`
- “shadow test”被吸收进 `DEPLOYMENT -> ASSURANCE` 前后的本地验证路径
- “本地正式接管”被视为当前 Copilot 宿主上的放行与替换动作，而不是独立于阶段系统之外的主流程

也就是说，TriDev 的最终流程真源应以本文件为准，而不是继续以“开发 -> shadow -> 正式接管”作为最终流程名义。

## 12. 当前结论

- TriDev 的最终流程已经可以明确为 10 阶段主线 + PRD 分支 + gate + 结构化产物 + 版本签发链。
- 当前过渡流程仍可继续使用，但它应逐步让位给 TriDev 的正式流程定义。
- `super-dev` 已作为 MIT 上游进入 reference / vendor 吸收链，当前只代表冻结基线和能力拆解起点，不代表 TriDev workflow engine 已完成。
- 后续 TriDev 要做的不是再发明一套新阶段名，而是把本文件工程化为可执行规则、schema、runbook 和宿主协议，并按边界吸收 `super-dev` 的宿主教练、流程治理、确认门、质量门禁和审计产物能力。
