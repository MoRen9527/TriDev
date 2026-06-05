# TriDev Host Publish Flow

版本：V0.1
日期：2026-05-27
状态：当前 Copilot-host 最小发布纪律

## 1. 文档定位

本文定义 TriDev 在当前 Copilot-host 阶段的最小 `source -> support -> binding -> live` 发布纪律。

它不复制 TriCompany 的员工五件套流程；TriDev 的发布单位是开发流程模块、运行产物和宿主入口，而不是员工档案。

## 2. 四层边界

1. `source`
   - 位置：`TriDev/`
   - 内容：代码、schema、workflow 真源、registry、文档、宿主入口源定义
2. `support`
   - 位置：`..\TriMetaverse\TriDev-copilot-host-assets\`
   - 内容：`docs/runs/**`、`docs/host-onboard/**` 等动态 run / host 运行产物
3. `binding`
   - 位置：`TriDev/tridev.config.json`、`TriDev/.github/manifests/tridev-host-publish-manifest.json`
   - 内容：source repo、support root、runtime artifact root、live surface 的绑定事实
4. `live`
   - 位置：`TriDev/AGENTS.md`、`TriDev/.github/copilot-instructions.md`、`TriDev/.github/skills/tridev-core/SKILL.md`、`TriDev/.github/agents/tridev.agent.md`
   - 内容：当前可发现、可触发、可恢复的 Copilot-host surface；其中模块内 `.github/agents/` 只承接 registry / 代码文档维护智能体

## 3. 当前纪律

- `docs/runs/**` 与 `docs/host-onboard/**` 属于动态 support/runtime 资产，不再作为源码真源长期沉淀。
- 当前 canonical support root 由 `tridev.config.json` 的 `supportRoot` 绑定到 `..\TriMetaverse\TriDev-copilot-host-assets`。
- `tridev.agent.md` 属于模块内代码 / 文档维护智能体，继续保留在 `TriDev/.github/agents/`；这不等于 TriMC 正式宿主切换。
- discoverable live surface 必须唯一；source 草稿、临时运行笔记和动态工件不得混入 live surface 目录。
- `TriDev/.github/agents/` 只保留模块 registry 或代码 / 文档维护类智能体；support/live-facing 的宿主激活 agent 才需要发布到宿主侧 live 入口。

## 4. 发布顺序

1. 先在 `TriDev/` 修改代码、文档、schema 或宿主合同。
2. 再通过 `tridev.config.json` 绑定 support root。
3. 动态 run / host 工件由 `workflow.py` 与 `host_runtime.py` 自动写入 support root。
4. 模块内 `.github/agents/` 只保留 registry / maintenance discovery；其中 `tridev.agent.md` 作为代码 / 文档维护智能体继续留在模块内。
5. 若 live surface、support root 或 binding 发生稳定变化，同步更新 source/support manifest。

## 5. 当前不做

- 不复制 TriCompany 的员工 source kit / 入职 / binding profile 流程。
- 不把 TriDev 做成员工系统或人事系统。
- 不把 support/live-facing 的宿主激活 agent 和动态运行数据混进 `TriDev/.github/agents/`。

## 6. 验证命令

在 `TriDev/` 仓库根目录执行：

```powershell
python -m unittest discover -s tests -v
python -m compileall -q src tests
```
