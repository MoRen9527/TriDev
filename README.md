# TriDev

版本：V0.1
日期：2026-04-17
状态：待开发

## 1. 定位

TriDev 是三元宇宙体系中的自动化开发流程模块。

它负责把当前正在使用的研发循环逐步沉淀为可复用、可审计、可签发的开发流程：

1. 源码开发
2. shadow test
3. 本地正式接管
4. 继续开发与迭代

这里说的“本地正式接管”指的是在当前 Copilot 宿主上的正式替换与接管，不等于 TriMetaverse 最小 MVP 的正式上线。

TriMetaverse 最小 MVP 的正式上线是后续阶段；到那个阶段，虚拟公司正式宿主边界再转入 TriMC。

## 2. 当前阶段

- 当前仓库刚完成 git 初始化
- 当前仍处于模块定义与骨架搭建阶段
- 当前优先级已下调为待开发，待 CPO / CTO 上岗后再继续推进
- 当前尚未落地具体 workflow engine、签发机制或版本产物协议
- 当前已先提取最终流程真源，但暂不继续推进工程化实现

## 3. 当前目标

- 明确 TriDev 与 TriCompany、TriMetaverse、TriMC、Tride 的边界
- 把“开发 -> shadow -> 本地正式接管”的过程沉淀为可执行流程
- 把 TriMetaverse 当前已定义的 10 阶段研发主流程提取并固化为 TriDev 的最终流程真源
- 为后续版本号签发、产物归档、阶段 gate 和自动化开发运行做准备

## 4. 边界说明

- TriDev 是源码仓，单独维护 git
- TriDev 不是 TriMetaverse 根工作区里的本地宿主配置目录
- TriDev 不直接代表 TriMC 正式宿主
- TriDev 也不等于 Tride；Tride 偏 runtime / CLI / orchestration 底座，TriDev 偏开发流程模块

## 5. 建议目录

- docs/: 模块说明、流程说明、签发与产物规则
- docs/workflow/: 开发流程、gate、签发节奏和运行说明

当前流程真源入口：

- `docs/workflow/tridev-final-development-flow.md`

## 6. 下一步

1. 暂停新增工程化实现，保留当前流程真源与仓库骨架
2. 待 CPO / CTO 上岗后，再继续推进 gate、schema、签发与运行协议
3. 当前优先级回到 TriCompany 总助 shadow 测试与本地正式接管
