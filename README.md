# TriDev

版本：V0.1
日期：2026-04-17
状态：开发启动（super-dev 吸收链；Copilot-host 本地 engine 可靠性切片已落地）

## 1. 定位

TriDev 是三元宇宙体系中的产品开发执行段自动化模块。

它不承接从 CEO 需求到 COO / CFO 持续运营监控的公司级端到端流程；该流程由 TriCompany 承载。TriDev 只承接 CPO / CTO 明确产品和技术边界后的产品开发执行段，并负责把当前正在使用的研发循环逐步沉淀为可复用、可审计、可签发的开发流程：

1. 源码开发
2. shadow test
3. 本地正式接管
4. 继续开发与迭代

这里说的“本地正式接管”指的是在当前 Copilot 宿主上的正式替换与接管，不等于 TriMetaverse 最小 MVP 的正式上线。

TriMetaverse 最小 MVP 的正式上线是后续阶段；到那个阶段，赛博公司正式宿主边界再转入 TriMC。

## 2. 当前阶段

- 当前已从模块定义与骨架搭建进入 `super-dev` 开源吸收链启动阶段
- 当前已建立 `TriMetaverse/reference/super-dev -> TriDev/vendor/super-dev -> TriDev 真实实现` 的吸收基线
- 当前 CMO / CPO / COO / CFO / CTO 已进入 TriCompany 公司级协作流程，TriDev 承接其中产品开发执行段的自动化开发链路
- 当前已落地 TriDev 自有 Copilot-host 本地 workflow engine 可靠性切片：在 run core 之上生成 engine plan，按状态机安全执行下一步，并记录 engine state、plan digest、step ledger 和防陈旧执行检查
- 当前已由 CTO 技术线完成本地 `CodeGraph` 初始化，作为模块开发启动标配；主索引默认排除 `vendor/super-dev`，后续结构变化由 `TriDevCodeRegistry` 维护摘要并刷新索引
- 当前已开始把十阶段从“共用模板”拆成一比一 `stage contract`：每个阶段显式区分执行 owner、参与岗位、gate owner、必需输入、默认产物类型，以及与 `super-dev` 的参考映射
- 当前已补齐阶段结果落盘、typed artifact 协议、`tridev.config.json` 配置策略、engine policy、顺序 gate 校验、artifact digest 重算、run validate、审计事件流、delivery manifest、release bundle、resume 恢复点、failure / rollback / resolve 闭环、run index、engine plan / engine step、step-id 幂等、幂等写入、schema version、基础运行锁、release 完整性校验和 CI 验证入口
- 当前尚未落地完整岗位联动 adapter、自动任务调度、策略判断、签发机制或对外版本发布协议
- 当前已先提取最终流程真源，并开始从 `super-dev` 吸收宿主教练、流程治理、质量门禁、审计产物与多宿主接入经验

## 3. 当前目标

- 明确 TriDev 与 TriCompany、TriMetaverse、TriMC、Tride 的边界
- 把 CPO / CTO 明确后的产品开发执行段，以及“开发 -> shadow -> 本地正式接管”的过程沉淀为可执行流程
- 把 TriMetaverse 当前已定义的 10 阶段研发主流程提取并固化为 TriDev 的最终流程真源
- 为后续版本号签发、产物归档、阶段 gate 和自动化开发运行做准备

## 4. 边界说明

- TriDev 是源码仓，单独维护 git
- TriDev 不是 TriMetaverse 根工作区里的本地宿主配置目录
- TriDev 不直接代表 TriMC 正式宿主
- TriDev 也不等于 Tride；Tride 偏 runtime / CLI / orchestration 底座，TriDev 偏开发流程模块
- TriDev 不替代 TriCompany 的公司级经营 / 研发编排，不直接管理 CEO 需求入口、CMO 市场证据、CPO PRD、COO 运营计划、CFO 预算护栏或运营复盘；这些由 TriCompany 和对应岗位 owner 承载

## 5. 建议目录

- docs/: 模块说明、流程说明、签发与产物规则
- docs/workflow/: 开发流程、gate、签发节奏和运行说明
- src/tridev/: TriDev 自有最小执行层
- tests/: TriDev 自有实现验证
- vendor/: 上游开源项目冻结基线，只作为渐进式吸收层，不等同 TriDev 自研主干

当前流程真源入口：

- `docs/workflow/tridev-final-development-flow.md`
- `docs/workflow/super-dev-absorption-record.md`

当前最小 CLI：

```powershell
$env:PYTHONPATH='D:\OneDrive\Code\ai\TriDev\src'
python -m tridev.cli start --root . --run-id demo --task "示例任务" --upstream "https://github.com/shangyankeji/super-dev" --reference-path "TriMetaverse/reference/super-dev" --vendor-path "TriDev/vendor/super-dev" --license MIT --commit d06e640153bd83fc63ef716e1149cf2b2bbf02ed
python -m tridev.cli init-config --root .
python -m tridev.cli phase --root . --run-id demo --stage discovery --status completed --artifact docs\example.md --artifact-type reference-evidence --summary "DISCOVERY 完成"
python -m tridev.cli gate --root . --run-id demo --stage discovery --status approved --approved-by CEOChiefOfStaff
python -m tridev.cli engine-plan --root . --run-id demo
python -m tridev.cli engine-step --root . --run-id demo --artifact docs\example.md --summary "按 engine plan 执行当前阶段" --step-id demo-discovery-phase
python -m tridev.cli engine-step --root . --run-id demo --approved-by CEOChiefOfStaff --step-id demo-discovery-gate
python -m tridev.cli failure --root . --run-id demo --stage intelligence --reason "PRD 证据不足" --rollback-to discovery
python -m tridev.cli resolve-failure --root . --run-id demo --resolved-by CEOChiefOfStaff --resolution "已补齐 PRD 证据"
python -m tridev.cli resume --root . --run-id demo
python -m tridev.cli validate --root . --run-id demo
python -m tridev.cli manifest --root . --run-id demo --strict
python -m tridev.cli bundle --root . --run-id demo
python -m tridev.cli verify-bundle --root . --run-id demo
python -m tridev.cli index --root .
```

当前本地 `CodeGraph` 基线：

```powershell
codegraph status .
codegraph sync .
```

- 模块进入开发启动后，默认先完成 `codegraph init -i .`
- 主 `CodeGraph` 默认面向 `src/`、`tests/` 与当前自研运行面；`vendor/super-dev` 只在吸收链专项任务下单独查看
- `.codegraph/` 和 `.cursor/` 仅作为本地索引 / IDE 集成缓存，不作为仓库真源提交
- 当前索引摘要以 `docs/registry/code-state.md` 为准，并由 `TriDevCodeRegistry` 维护

## 6. 下一步

1. 以 `TriDev/vendor/super-dev/` 为冻结基线，先做差异拆解，不直接把 vendor 写成自研实现
2. 围绕 `src/tridev/` 继续把 ten-stage phase engine 做成非压缩实现：逐步补齐每个阶段自己的 contract、输入包、门禁资料、确认门和可追溯版本化 package，并在结构变更后同步刷新 `CodeGraph`
3. 继续保持 TriDev 与 TriCompany、TriMC、Tride、TriTest、TriDeployment 的边界，不提前声明完整自动化开发平台已完成
