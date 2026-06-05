# TriDev 代码状态

## Registry 职责

- 本文件是 `TriDevCodeRegistry` 的代码事实工作层。
- 本文件只记录当前代码结构和实现状态，不把 vendor 冻结基线写成 TriDev 自研实现。

## 当前代码结构

- `.github/agents/`：TriDev 模块级 registry discovery agents；不再承接宿主激活的 `tridev` live agent。
- `.github/agents/tridev.agent.md`：TriDev 模块内代码 / 文档维护智能体入口。
- `.github/skills/`：Copilot-first host skill 面，当前包含 `tridev-core`。
- `.github/copilot-instructions.md`：TriDev 的 Copilot project-level host contract。
- `docs/`：模块说明、registry 工作层和流程真源。
- `tridev.config.json`：当前 source -> support 绑定配置，声明 TriDev support root。
- `src/tridev/`：TriDev 自有 Copilot-host 本地 workflow engine 可靠性切片，包含 typed artifact 协议、`tridev.config.json` 配置策略、engine policy、顺序 gate 校验、artifact digest 重算、run validate、审计事件流、delivery manifest、release bundle、resume 恢复点、failure / rollback / resolve 闭环、run index、engine plan / engine step、plan digest 防陈旧执行、step ledger、engine state、step-id 幂等、schema version、基础运行锁、release 完整性校验、host registry / usage profile / runtime probe、`knowledge-bundle.json`、`host-prompt-context.json`、task artifact scope guard、changed-file / diff evidence、failure-budget retry queue、显式 verify command hook 和 CLI。
- `tests/`：TriDev 自有实现的单元验证。
- `.github/workflows/tridev-validation.yml`：TriDev 自有 Python 单测与 compileall CI 入口。
- `vendor/super-dev/`：`super-dev` 上游冻结基线，来源于 `TriMetaverse/reference/super-dev`。
- `..\TriMetaverse\TriDev-copilot-host-assets\docs\runs\**` 与 `..\TriMetaverse\TriDev-copilot-host-assets\docs\host-onboard\**`：当前 support/runtime 资产发布面，不再作为源码真源长期维护。
- 当前尚无完整岗位联动 adapter、自动任务调度、签发协议、完整多宿主 parity 或对外版本发布协议。
- 当前代码只实现产品开发执行段 local engine，不实现 TriCompany 公司级经营 / 研发总流程，也不实现 COO / CFO 持续运营监控。

## Local CodeGraph Index

- 2026-05-26 已由 CTO 小狄技术线完成 `TriDev` 开发启动基线的本地 `CodeGraph` 初始化，并由 `TriDevCodeRegistry` 接管索引摘要维护。
- 模块一旦进入真实开发启动，`CodeGraph` 即为标配；`TriDev` 现已执行这条基线，不再作为例外。
- 主索引当前默认排除 `vendor/super-dev`，避免把上游冻结基线和 TriDev 自研主干混成一张图；如需做吸收链差异拆解或 adapter 映射，再由 CTO 临时切到 vendor 专项视图。
- 当前摘要：5 files，184 nodes，686 edges；language `python`、`yaml`。
- 当前 pending changes 为 `0/0/0`；`.codegraph/` 与 `.cursor/` 只作为本地索引 / IDE 集成缓存，不作为仓库真源提交。

## Vendor 基线

- 上游：`https://github.com/shangyankeji/super-dev`
- reference 路径：`TriMetaverse/reference/super-dev`
- vendor 路径：`TriDev/vendor/super-dev`
- 快照 commit：`d06e640153bd83fc63ef716e1149cf2b2bbf02ed`
- 上游版本：`2.4.0`
- 许可证：`MIT`
- 快照元数据：`vendor/super-dev/TRIMETAVERSE-VENDOR-METADATA.json`

## 已观察到的上游结构

- Python package：`super_dev/`
- CLI 入口：`super-dev = super_dev.cli:main`
- 后端参考实现：`backend/`
- 前端参考实现：`frontend/`
- 知识与治理材料：`knowledge/`、`.super-dev/`、`.claude/`、`.codex/`、`.openclaw/`、`.agents/`
- 部署与 CI 参考：`Dockerfile`、`docker-compose.yml`、`k8s/`、`charts/`、CI workflow 文件

## Vendor 快照排除项

- Git 元数据、依赖缓存和虚拟环境。
- 运行日志和常见构建输出，例如 `dist`、`build`、`coverage`、`node_modules`、`__pycache__`、`.pytest_cache`。

## 实现缺口

- TriDev 已落地 `src/tridev` Copilot-host local engine，用于创建 run metadata、reference evidence、phase result、gate ledger、failure records / resolutions、typed artifact binding、audit event log、validation report、delivery manifest、release bundle、resume report、run index、workflow summary、workflow engine plan、workflow engine state、workflow engine step ledger、`knowledge-bundle.json`、`host-prompt-context.json` 和 coding task ledger，并通过 validate 重算 artifact digest 与检查阶段顺序；重复 phase / gate / engine step 写入保持幂等，写入阶段使用 `.run.lock` 防止并发破坏状态；`task-step` 现在还会执行 allowed-path scope 校验、changed-file / diff evidence capture、failure-budget retry queue 和显式 verify command hook；release bundle 产出 `release-file-manifest.json` 与 `release.sha256`，并可用 `verify-bundle` 反查完整性。
- TriDev 当前已新增 `host_registry.py` / `host_runtime.py`，先覆盖 `copilot-cli` 与 `copilot-chat` 两个宿主定义，输出 `docs/host-onboard/*-usage-profile.{json,md}` 与 `*-runtime-probe.{json,md}`，并把 host maturity 拆成 install / surface / runtime 三层，用来验证 Copilot-first 入口、恢复 prompt 和 run 连续性证据是否就绪。
- TriDev 当前已把动态 run / host-onboard 产物的 canonical support root 抽象为 `tridev.config.json -> supportRoot`，默认绑定到 `..\TriMetaverse\TriDev-copilot-host-assets`；`workflow.py` 与 `host_runtime.py` 会把 `docs/runs` / `docs/host-onboard` 产物发布到该 support root，而不是继续把动态运行资产长期留在源码侧。
- TriDev 尚未决定哪些 `super-dev` 代码路径会继续成为 adapter、schema 或重写后的原生实现。
- TriDev 尚未引入完整 runtime、岗位联动执行 adapter、自动任务调度或签发版本协议。
- TriDev 不应新增公司级 CEO -> CMO -> COO / CFO -> CPO -> CTO 全流程编排逻辑；这类总流程应在 TriCompany source 侧维护，TriDev 仅提供开发执行段 run / gate / evidence 能力。
- 后续任何实现都必须保持 `reference -> vendor -> real implementation` 吸收链清晰可追溯。

## 来源

- `../../AGENTS.md`
- `../../README.md`
- `../workflow/super-dev-absorption-record.md`
- `vendor/super-dev/TRIMETAVERSE-VENDOR-METADATA.json`
- `../../src/tridev/`
- `../../tests/`
- `../../.github/workflows/tridev-validation.yml`
